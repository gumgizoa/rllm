"""sim_openai: the user-simulator's Anthropic Messages calls on an OpenAI-compatible server."""

from __future__ import annotations

import json
from types import SimpleNamespace as NS

from aidlc_exp.sim_openai import OpenAIMessages, to_chat, to_message, to_tools
from aidlc_exp.simulator import TOOLS


def completion(content=None, tool_calls=None, reasoning=None, finish="stop"):
    msg = NS(content=content, tool_calls=tool_calls, reasoning_content=reasoning)
    return NS(id="chatcmpl-1", choices=[NS(message=msg, finish_reason=finish)], usage=NS(prompt_tokens=11, completion_tokens=7))


def test_history_translation():
    history = [
        {"role": "user", "content": [{"type": "text", "text": "brief\n\n[GATE APPROVAL]"}]},
        {
            "role": "assistant",
            "content": [
                {"type": "thinking", "thinking": "hidden", "signature": ""},
                {"type": "text", "text": "Reading."},
                {"type": "tool_use", "id": "t1", "name": "read_file", "input": {"path": "a.py"}},
            ],
        },
        {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1", "content": "1\tx = 1"}]},
    ]
    out = to_chat([{"type": "text", "text": "SYSTEM"}], history)
    assert out[0] == {"role": "system", "content": "SYSTEM"}
    assert out[1] == {"role": "user", "content": "brief\n\n[GATE APPROVAL]"}
    assert out[2]["role"] == "assistant" and out[2]["content"] == "Reading."  # thinking not resent
    assert json.loads(out[2]["tool_calls"][0]["function"]["arguments"]) == {"path": "a.py"}
    assert out[3] == {"role": "tool", "tool_call_id": "t1", "content": "1\tx = 1"}
    tools = to_tools(TOOLS)
    assert [t["function"]["name"] for t in tools] == [t["name"] for t in TOOLS]
    assert tools[0]["function"]["parameters"] == TOOLS[0]["input_schema"]


def test_reply_translation():
    tc = NS(id="c1", function=NS(name="submit_review", arguments='{"decision": "approve"}'))
    bad = NS(id="c2", function=NS(name="read_file", arguments='{"path": '))
    m = to_message(completion(content=None, tool_calls=[tc, bad], reasoning="think", finish="tool_calls"), "Qwen3.8-Flash-Next")
    assert [b.type for b in m.content] == ["thinking", "tool_use", "tool_use"]
    assert m.content[1].input == {"decision": "approve"}
    assert m.content[2].input == {"_invalid_arguments": '{"path": '}
    assert m.stop_reason == "tool_use" and m.usage.input_tokens == 11 and m.usage.output_tokens == 7
    m = to_message(completion(content="Done."), "Qwen3.8-Flash-Next")
    assert [b.type for b in m.content] == ["text"] and m.stop_reason == "end_turn"
    assert m.content[0].model_dump(exclude_none=True) == {"type": "text", "text": "Done."}


def test_create_maps_claude_options():
    seen = {}

    def create(**kw):
        seen.update(kw)
        return completion(content='{"atom_ids": []}')

    client = OpenAIMessages("http://127.0.0.1:1/v1")
    client.messages.client = NS(chat=NS(completions=NS(create=create)))
    schema = {"type": "object", "properties": {"atom_ids": {"type": "array"}}}
    m = client.messages.create(
        model="Qwen3.8-Flash-Next",
        max_tokens=100,
        system="S",
        messages=[{"role": "user", "content": "q"}],
        thinking={"type": "adaptive"},
        cache_control={"type": "ephemeral"},
        output_config={"effort": "high", "format": {"type": "json_schema", "schema": schema}},
    )
    assert "reasoning_effort" not in seen  # Qwen3.8 has no "high"; its default (xhigh) is kept
    assert seen["response_format"]["json_schema"]["schema"] == schema
    assert "thinking" not in seen and "cache_control" not in seen and "tools" not in seen
    assert seen["extra_body"]["top_k"] == 20
    assert m.content[0].text == '{"atom_ids": []}'
    client.messages.create(model="m", max_tokens=1, messages=[{"role": "user", "content": "q"}], output_config={"effort": "medium"})
    assert seen["reasoning_effort"] == "medium"


def test_simulator_reports_invalid_tool_arguments(tmp_path):
    """A tool call whose arguments were not a JSON object comes back to the model as a tool error."""
    from aidlc_exp.simulator import UserSimulator

    replies = iter(
        [
            completion(tool_calls=[NS(id="c1", function=NS(name="read_file", arguments="not json"))], finish="tool_calls"),
            completion(content="ok"),
        ]
    )
    client = OpenAIMessages("http://127.0.0.1:1/v1")
    client.messages.client = NS(chat=NS(completions=NS(create=lambda **kw: next(replies))))
    sim = UserSimulator(model="m", atoms=[], task_brief="brief", exec_fn=lambda c: "", repo_root="/app", readable_roots=("/app",), log_dir=tmp_path, client=client)
    sim._gate = {"kind": "approval", "gate": "G1", "stage": "RE", "result": __import__("aidlc_exp.simulator", fromlist=["GateResult"]).GateResult()}
    sim._turn("[GATE APPROVAL]")
    result = sim.messages[2]["content"][0]
    assert result["is_error"] and "invalid arguments for read_file" in result["content"]
    assert sim._gate["result"].closing_text == "ok"
