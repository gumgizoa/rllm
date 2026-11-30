"""Anthropic Messages calls of the user-simulator served by an OpenAI-compatible model server (vLLM).

``OpenAIMessages(base_url).messages.create(...)`` takes the arguments ``simulator.py`` gives the Anthropic
client and returns an ``anthropic.types.Message``, so the simulator's tool loop and logs stay the same:

- system, tools (``input_schema``) and the message history (text, tool_use, tool_result blocks) are
  translated to chat-completions messages and function tools; thinking blocks of earlier turns are not
  sent back (the chat template drops past reasoning anyway)
- ``output_config.format`` (JSON schema) becomes ``response_format``; ``output_config.effort`` low/medium
  becomes ``reasoning_effort``, higher Claude efforts keep the model's default (Qwen3.8 accepts only
  low, medium and xhigh, the default); ``thinking`` and ``cache_control`` are Claude options and are dropped
- the reply's reasoning is kept as a thinking block (logged, not resent), its text and tool calls become
  text and tool_use blocks; tool-call arguments that are not a JSON object are passed on as
  ``{"_invalid_arguments": raw}`` so the tool reports an error to the model

Sampling follows the Qwen3.8 recommendation of ``config/qwen3_8-flash-next-nopreserve.yaml``.
"""

from __future__ import annotations

import json
import uuid

import openai
from anthropic.types import Message
from openai import OpenAI

SAMPLING = {"temperature": 1.0, "top_p": 0.95, "extra_body": {"top_k": 20, "min_p": 0.0, "chat_template_kwargs": {"enable_thinking": True, "preserve_thinking": False}}}
# Claude effort -> Qwen3.8 reasoning_effort; high, xhigh and max keep the server default (xhigh)
EFFORTS = {"low": "low", "medium": "medium"}
STOP_REASONS = {"tool_calls": "tool_use", "stop": "end_turn", "length": "max_tokens"}


def _text(content) -> str:
    if isinstance(content, str):
        return content
    return "".join(b.get("text", "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text")


def to_chat(system, messages: list[dict]) -> list[dict]:
    """Anthropic system and messages -> chat-completions messages."""
    out = [{"role": "system", "content": system if isinstance(system, str) else _text(system)}]
    for m in messages:
        content = m["content"]
        if isinstance(content, str):
            out.append({"role": m["role"], "content": content})
            continue
        if m["role"] == "assistant":
            text = "".join(b.get("text", "") for b in content if b.get("type") == "text")
            calls = [
                {"id": b["id"], "type": "function", "function": {"name": b["name"], "arguments": json.dumps(b.get("input") or {}, ensure_ascii=False)}} for b in content if b.get("type") == "tool_use"
            ]
            msg = {"role": "assistant", "content": text or None}
            if calls:
                msg["tool_calls"] = calls
            out.append(msg)
            continue
        texts = []
        for b in content:
            if b.get("type") == "tool_result":
                body = b.get("content")
                out.append({"role": "tool", "tool_call_id": b["tool_use_id"], "content": body if isinstance(body, str) else _text(body)})
            elif b.get("type") == "text":
                texts.append(b["text"])
        if texts:
            out.append({"role": "user", "content": "\n\n".join(texts)})
    return out


def to_tools(tools: list[dict] | None) -> list[dict] | None:
    if not tools:
        return None
    return [{"type": "function", "function": {"name": t["name"], "description": t.get("description", ""), "parameters": t["input_schema"]}} for t in tools]


def to_message(resp, model: str) -> Message:
    """A chat completion -> an Anthropic Message with thinking, text and tool_use blocks."""
    choice = resp.choices[0]
    msg = choice.message
    blocks: list[dict] = []
    reasoning = getattr(msg, "reasoning_content", None) or getattr(msg, "reasoning", None)
    if reasoning:
        blocks.append({"type": "thinking", "thinking": reasoning, "signature": ""})
    if msg.content:
        blocks.append({"type": "text", "text": msg.content})
    for tc in msg.tool_calls or []:
        try:
            args = json.loads(tc.function.arguments or "{}")
        except json.JSONDecodeError:
            args = None
        if not isinstance(args, dict):
            args = {"_invalid_arguments": tc.function.arguments}
        blocks.append({"type": "tool_use", "id": tc.id or f"toolu_{uuid.uuid4().hex[:24]}", "name": tc.function.name, "input": args})
    usage = resp.usage
    stop = "tool_use" if msg.tool_calls else STOP_REASONS.get(choice.finish_reason, "end_turn")
    return Message.model_validate(
        {
            "id": resp.id or f"msg_{uuid.uuid4().hex[:24]}",
            "type": "message",
            "role": "assistant",
            "model": model,
            "content": blocks,
            "stop_reason": stop,
            "stop_sequence": None,
            "usage": {"input_tokens": getattr(usage, "prompt_tokens", 0) or 0, "output_tokens": getattr(usage, "completion_tokens", 0) or 0},
        }
    )


class _Messages:
    def __init__(self, client: OpenAI):
        self.client = client

    def create(self, *, model: str, max_tokens: int, messages: list[dict], system=None, tools=None, output_config: dict | None = None, **_claude_only) -> Message:
        kwargs = dict(SAMPLING)
        kwargs["extra_body"] = dict(SAMPLING["extra_body"])
        cfg = output_config or {}
        if cfg.get("effort") in EFFORTS:
            kwargs["reasoning_effort"] = EFFORTS[cfg["effort"]]
        fmt = cfg.get("format")
        if fmt and fmt.get("type") == "json_schema":
            kwargs["response_format"] = {"type": "json_schema", "json_schema": {"name": "output", "schema": fmt["schema"]}}
        oa_tools = to_tools(tools)
        if oa_tools:
            kwargs["tools"] = oa_tools
        resp = self.client.chat.completions.create(model=model, max_tokens=max_tokens, messages=to_chat(system or "", messages), **kwargs)
        return to_message(resp, model)


# transport errors the simulator retries like the Anthropic ones
RETRYABLE = (openai.APIConnectionError, openai.InternalServerError, openai.RateLimitError)


class OpenAIMessages:
    """Drop-in for ``anthropic.Anthropic`` as far as ``simulator.py`` uses it (``messages.create``)."""

    def __init__(self, base_url: str, api_key: str = "EMPTY", timeout: float = 900.0):
        self.messages = _Messages(OpenAI(base_url=base_url, api_key=api_key, timeout=timeout, max_retries=2))
