"""recipe/eval/patches/litellm-1.83.0-claude-5.patch: the request bodies litellm sends to Anthropic.

A local HTTP server stands in for the Anthropic API (no network): Claude 5.x gets adaptive thinking with
output_config.effort/format, extra_body is merged into the body, interleaved thinking blocks are replayed in
their original order, and an older model's request is what unpatched 1.83.0 sends.
"""

import http.server
import json
import threading

import litellm
import pytest

SCHEMA = {"type": "object", "properties": {"a": {"type": "string"}}, "required": ["a"], "additionalProperties": False}


@pytest.fixture
def anthropic_server():
    state = {"requests": [], "response": None}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            state["requests"].append({"beta": self.headers.get("anthropic-beta"), "body": json.loads(self.rfile.read(int(self.headers["Content-Length"])))})
            out = json.dumps(state["response"]).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

        def log_message(self, *args):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    state["base"] = f"http://127.0.0.1:{server.server_address[1]}"
    yield state
    server.shutdown()


def reply(state, content, stop="end_turn"):
    state["response"] = {
        "id": "m",
        "type": "message",
        "role": "assistant",
        "model": "x",
        "content": content,
        "stop_reason": stop,
        "stop_sequence": None,
        "usage": {"input_tokens": 1, "output_tokens": 1, "cache_read_input_tokens": 900, "cache_creation_input_tokens": 50},
    }


def call(state, model="claude-sonnet-5-5", **kwargs):
    state["requests"].clear()
    kwargs.setdefault("max_tokens", 1000)
    response = litellm.completion(model=f"anthropic/{model}", api_base=state["base"], api_key="x", messages=kwargs.pop("messages", [{"role": "user", "content": "hi"}]), **kwargs)
    return response, state["requests"][0]


def test_effort_and_structured_output_on_claude_5(anthropic_server):
    reply(anthropic_server, [{"type": "text", "text": '{"a": "x"}'}])
    _, req = call(anthropic_server, reasoning_effort="high", response_format={"type": "json_schema", "json_schema": {"name": "o", "schema": SCHEMA}})
    body = req["body"]
    assert body["thinking"] == {"type": "adaptive"}
    assert body["output_config"] == {"effort": "high", "format": {"type": "json_schema", "schema": SCHEMA}}
    assert "tool_choice" not in body and "output_format" not in body and req["beta"] is None


def test_extra_body_is_merged_into_the_request(anthropic_server):
    reply(anthropic_server, [{"type": "text", "text": "x"}])
    _, req = call(anthropic_server, extra_body={"fallbacks": "default"}, extra_headers={"anthropic-beta": "server-side-fallback-2026-07-01"})
    assert req["body"]["fallbacks"] == "default" and "extra_body" not in req["body"]
    assert req["beta"] == "server-side-fallback-2026-07-01"


def test_interleaved_thinking_is_replayed_in_order(anthropic_server):
    tools = [{"type": "function", "function": {"name": "t", "description": "d", "parameters": {"type": "object", "properties": {}}}}]
    blocks = [
        {"type": "thinking", "thinking": "", "signature": "s1"},
        {"type": "tool_use", "id": "a", "name": "t", "input": {}},
        {"type": "thinking", "thinking": "", "signature": "s2"},
        {"type": "tool_use", "id": "b", "name": "t", "input": {}},
    ]
    reply(anthropic_server, blocks, stop="tool_use")
    response, _ = call(anthropic_server, tools=tools, thinking={"type": "adaptive"})
    message = response.choices[0].message
    assert message.provider_specific_fields["anthropic_content_blocks"] == blocks
    reply(anthropic_server, [{"type": "text", "text": "ok"}])
    history = [
        {"role": "user", "content": "hi"},
        message.model_dump(exclude_none=True),
        {"role": "tool", "tool_call_id": "a", "content": "r1"},
        {"role": "tool", "tool_call_id": "b", "content": "r2"},
    ]
    _, req = call(anthropic_server, tools=tools, thinking={"type": "adaptive"}, messages=history)
    assistant = [m for m in req["body"]["messages"] if m["role"] == "assistant"][0]
    assert assistant["content"] == blocks


def test_thinking_first_responses_keep_the_upstream_path(anthropic_server):
    reply(anthropic_server, [{"type": "thinking", "thinking": "", "signature": "s1"}, {"type": "text", "text": "x"}])
    response, _ = call(anthropic_server, thinking={"type": "adaptive"})
    assert "anthropic_content_blocks" not in (response.choices[0].message.provider_specific_fields or {})


def test_older_models_are_unchanged(anthropic_server):
    reply(anthropic_server, [{"type": "text", "text": "x"}])
    _, req = call(anthropic_server, model="claude-sonnet-4-5", response_format={"type": "json_schema", "json_schema": {"name": "o", "schema": SCHEMA}})
    assert "output_format" in req["body"] and "output_config" not in req["body"]
    _, req = call(anthropic_server, model="claude-opus-4-5", reasoning_effort="high", max_tokens=8000)
    assert req["body"]["thinking"]["type"] == "enabled"
