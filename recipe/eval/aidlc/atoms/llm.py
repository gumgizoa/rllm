"""Claude calls of the hidden-atom pipeline: one structured-output request per step, every call logged.

claude_json sends a system prompt (cached) and one user message to Claude Opus with a JSON schema output and the
server-side fallback, retries transport errors, max_tokens stops and unparseable answers, and appends the raw answer
and usage to the task's log (git-ignored; the outputs keep the results).
"""

from __future__ import annotations

import asyncio
import json
import time
from pathlib import Path

import anthropic

MODEL = "claude-opus-5-5"
FALLBACK_BETA = "server-side-fallback-2026-07-01"


class Logger:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")

    def log(self, **row) -> None:
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": round(time.time(), 1), **row}, ensure_ascii=False) + "\n")


async def claude_json(client, system: str, user: str, schema: dict, step: str, logger: Logger, effort: str = "high") -> dict:
    last = ""
    for attempt in range(1, 5):
        start = time.time()
        try:
            resp = await client.beta.messages.create(
                model=MODEL,
                max_tokens=32000,
                betas=[FALLBACK_BETA],
                fallbacks="default",
                system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
                messages=[{"role": "user", "content": user}],
                output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
            )
        except (anthropic.RateLimitError, anthropic.APIStatusError, anthropic.APIConnectionError) as e:
            last = f"{type(e).__name__}: {str(e)[:300]}"
            await asyncio.sleep(min(120, 10 * 2 ** (attempt - 1)))
            continue
        text = next((b.text for b in resp.content if b.type == "text"), "")
        logger.log(
            step=step,
            model=resp.model,
            attempt=attempt,
            stop_reason=resp.stop_reason,
            seconds=round(time.time() - start, 1),
            input_tokens=resp.usage.input_tokens,
            output_tokens=resp.usage.output_tokens,
            cache_read=resp.usage.cache_read_input_tokens,
            answer=text,
        )
        if resp.stop_reason in ("refusal", "max_tokens"):
            last = resp.stop_reason
            continue
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            last = f"unparseable: {text[:200]!r}"
    raise RuntimeError(f"{step}: {last}")


_judge_rr = 0
