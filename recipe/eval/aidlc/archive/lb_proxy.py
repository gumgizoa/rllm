"""Least-outstanding-requests HTTP proxy over several OpenAI-compatible endpoints.

The agent model is served on two ports of the same host. Every condition of the experiment sends its
requests through this proxy, so the conditions run side by side share the same two servers under the
same load (the agent's budget is wall-clock time, so load must not differ between conditions).

    .venv/bin/python recipe/eval/aidlc/archive/lb_proxy.py --listen 127.0.0.1:18000 \
        --upstream http://127.0.0.1:8100=5.0 --upstream http://27.122.129.133:8007=0.77

Requests of one conversation stick to one upstream (session affinity): an agent step re-sends the whole
conversation, and only the upstream that served the previous step holds its prefix in the KV / prefix
cache. Without affinity consecutive steps alternated between the servers and each switch re-prefilled
100-250K tokens (2026-11-16: prefix-cache hit rate 5% on one server, about 4x slower agent steps). The
conversation key is a hash of the request's first two messages (system prompt and first user message,
which never change within a conversation). A new conversation goes to the upstream whose recently active
conversations (last request within ``CACHE_ACTIVE_S``) are smallest in total (request body bytes, a proxy
for the prefix-cache tokens they need): each server's KV cache holds only about 770K tokens, so balancing
by conversation count left one server with the long late-stage conversations evicting each other's
prefixes (2026-11-16: hit rate 20% there against 98% on the other). Pins are made when a conversation
starts, so with few conversations they can drift apart (2026-11-16: 7 requests running on one server, KV
80%, prefix-cache hit 5%, while the other was idle). A pinned conversation therefore moves to the other
upstream when its own has at least ``REBALANCE_GAP`` more requests in flight; the move costs one
re-prefill, far less than steps queueing behind an overloaded server. An upstream may carry a capacity
weight (``URL=W``, default 1; e.g. its KV-cache size): every load above is divided by it, so a server
with a cache 6x smaller gets about a sixth of the conversations (2026-11-24: the local TP4 server holds
5.0M tokens, 8007 770K). Requests without messages (``/tokenize``,
``/v1/models``) and a retry after a connection error use the least-loaded upstream. Responses are
streamed back unchanged. ``GET /lb/stats`` reports in-flight, total, error and active-conversation counts.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import time

import aiohttp
from aiohttp import web

SESSION_IDLE_S = 3600.0  # a conversation idle this long (simulator turn, UAT, finished) is forgotten
CACHE_ACTIVE_S = 900.0  # a conversation that sent a request this recently still occupies the prefix cache
REBALANCE_GAP = 3  # move a pinned conversation when its upstream has this many more requests in flight
HOP = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailers", "transfer-encoding", "upgrade", "host", "content-length"}


class Proxy:
    def __init__(self, upstreams: list[str], weights: list[float] | None = None):
        self.upstreams = [u.rstrip("/") for u in upstreams]
        w = weights or [1.0] * len(self.upstreams)
        if len(w) != len(self.upstreams) or min(w) <= 0:
            raise ValueError("one positive weight per upstream")
        self.weight = {u: x / max(w) for u, x in zip(self.upstreams, w, strict=True)}  # the largest upstream has weight 1
        self.inflight = dict.fromkeys(self.upstreams, 0)
        self.total = dict.fromkeys(self.upstreams, 0)
        self.errors = dict.fromkeys(self.upstreams, 0)
        self.moves = 0
        self.affinity: dict[str, tuple[str, float, int]] = {}  # conversation key -> (upstream, last use, body bytes)
        self.session: aiohttp.ClientSession | None = None

    async def start(self, app: web.Application) -> None:
        self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=None, sock_connect=30, sock_read=1800), connector=aiohttp.TCPConnector(limit=0))

    async def stop(self, app: web.Application) -> None:
        if self.session:
            await self.session.close()

    def busy(self, u: str) -> tuple[float, float]:
        """In-flight and total requests per unit of capacity."""
        return self.inflight[u] / self.weight[u], self.total[u] / self.weight[u]

    def pick(self) -> str:
        return min(self.upstreams, key=self.busy)

    def active_sessions(self) -> dict[str, int]:
        now = time.time()
        for key in [k for k, (_, t, _) in self.affinity.items() if now - t > SESSION_IDLE_S]:
            del self.affinity[key]
        counts = dict.fromkeys(self.upstreams, 0)
        for up, _, _ in self.affinity.values():
            counts[up] += 1
        return counts

    def cache_load(self) -> dict[str, int]:
        """Body bytes of the conversations that recently used each upstream (their prefixes are cached)."""
        now = time.time()
        load = dict.fromkeys(self.upstreams, 0)
        for up, t, size in self.affinity.values():
            if now - t <= CACHE_ACTIVE_S:
                load[up] += size
        return load

    def pick_for(self, key: str | None, size: int = 0) -> str:
        if key is None:
            return self.pick()
        hit = self.affinity.get(key)
        if hit is not None:
            up = hit[0]
            # Move only if the target, with this request added, is still no busier than the source: with
            # equal weights that follows from the gap (a move lowers it by 2, so it never flips back),
            # but one request on a small upstream counts many times, and without the check conversations
            # bounced between a large idle-ish server and a small one (2026-11-24: 8 moves in 5 minutes).
            least = self.pick()
            after = (self.inflight[least] + 1) / self.weight[least]
            if self.busy(up)[0] - self.busy(least)[0] >= REBALANCE_GAP and after <= self.busy(up)[0]:
                up = least
                self.moves += 1
        else:
            self.active_sessions()  # drop idle conversations
            load = self.cache_load()
            up = min(self.upstreams, key=lambda u: (load[u] / self.weight[u], *self.busy(u)))
        self.affinity[key] = (up, time.time(), size)
        return up

    async def stats(self, request: web.Request) -> web.Response:
        mb = {u: round(v / 1e6, 1) for u, v in self.cache_load().items()}
        stats = {"weight": self.weight, "inflight": self.inflight, "total": self.total, "errors": self.errors, "moves": self.moves}
        return web.json_response({**stats, "sessions": self.active_sessions(), "cache_mb": mb, "ts": time.time()})

    async def handle(self, request: web.Request) -> web.StreamResponse:
        body = await request.read()
        headers = {k: v for k, v in request.headers.items() if k.lower() not in HOP}
        last_error = None
        # A pooled keep-alive connection the server already closed fails before any byte comes back
        # (ServerDisconnected, broken pipe); such a request never reached the model, so it is retried
        # on a fresh connection. Once the response has started, errors pass through unchanged.
        key = conversation_key(body)
        for attempt in range(3):
            if attempt and key is not None:
                self.affinity.pop(key, None)  # re-pin to the least-loaded upstream after a connection error
            up = self.pick_for(key, len(body))
            self.inflight[up] += 1
            self.total[up] += 1
            out = None
            try:
                async with self.session.request(request.method, up + request.path_qs, data=body, headers=headers) as resp:
                    out = web.StreamResponse(status=resp.status, headers={k: v for k, v in resp.headers.items() if k.lower() not in HOP and k.lower() != "content-encoding"})
                    await out.prepare(request)
                    async for chunk in resp.content.iter_any():
                        await out.write(chunk)
                    await out.write_eof()
                    if resp.status >= 500:
                        self.errors[up] += 1
                    return out
            except (aiohttp.ServerDisconnectedError, aiohttp.ClientOSError, aiohttp.ClientConnectorError) as e:
                self.errors[up] += 1
                last_error = e
                if out is not None:
                    raise
                await asyncio.sleep(1 + attempt)
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                self.errors[up] += 1
                if out is not None:
                    raise
                return web.json_response({"error": {"message": f"lb_proxy upstream error: {type(e).__name__}: {e}"}}, status=502)
            finally:
                self.inflight[up] -= 1
        return web.json_response({"error": {"message": f"lb_proxy upstream error: {type(last_error).__name__}: {last_error}"}}, status=502)


def parse_upstreams(specs: list[str]) -> tuple[list[str], list[float]]:
    """``URL`` or ``URL=W`` per upstream; the weight defaults to 1."""
    urls, weights = [], []
    for spec in specs:
        url, _, w = spec.rpartition("=") if "=" in spec.rsplit("/", 1)[-1] else (spec, "", "1")
        urls.append(url)
        weights.append(float(w))
    return urls, weights


def conversation_key(body: bytes) -> str | None:
    """Stable id of the conversation a chat request belongs to: hash of its first two messages."""
    try:
        messages = json.loads(body).get("messages")
    except (ValueError, AttributeError):
        return None
    if not isinstance(messages, list) or not messages:
        return None
    return hashlib.sha256(json.dumps(messages[:2], sort_keys=True).encode()).hexdigest()


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--listen", default="127.0.0.1:18000")
    p.add_argument("--upstream", action="append", required=True, help="URL or URL=capacity-weight")
    a = p.parse_args()
    proxy = Proxy(*parse_upstreams(a.upstream))
    app = web.Application(client_max_size=256 * 1024 * 1024)
    app.on_startup.append(proxy.start)
    app.on_cleanup.append(proxy.stop)
    app.router.add_get("/lb/stats", proxy.stats)
    app.router.add_route("*", "/{tail:.*}", proxy.handle)
    host, port = a.listen.rsplit(":", 1)
    # handler_cancellation: when the client gives up, the upstream request is closed too, so the model
    # server aborts it instead of generating for nobody (abandoned requests otherwise pile up)
    web.run_app(app, host=host, port=int(port), access_log=None, handler_cancellation=True)


if __name__ == "__main__":
    main()
