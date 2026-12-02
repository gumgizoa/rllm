"""The user-simulator on litellm.completion: history format, tool loop, usage, refusals, the not_specified check."""

import json

import litellm
import pytest
from aidlc_exp import simulator
from aidlc_exp.simulator import GateResult, UserSimulator, check_not_specified, require_litellm_patch, usage_counts


def response(content=None, tool_calls=None, finish="stop", thinking_blocks=None, provider_specific_fields=None, usage=None):
    message = {"role": "assistant", "content": content}
    if tool_calls:
        message["tool_calls"] = [{"id": i, "type": "function", "function": {"name": n, "arguments": a}} for i, n, a in tool_calls]
    if thinking_blocks:
        message["thinking_blocks"] = thinking_blocks
    if provider_specific_fields:
        message["provider_specific_fields"] = provider_specific_fields
    return litellm.ModelResponse(choices=[{"index": 0, "message": message, "finish_reason": finish}], usage=usage or {"prompt_tokens": 10, "completion_tokens": 2})


class Stub:
    """Records every call and returns the given responses in order."""

    def __init__(self, *responses):
        self.responses, self.calls = list(responses), []

    def __call__(self, **kwargs):
        self.calls.append(json.loads(json.dumps(kwargs, default=str)))
        return self.responses.pop(0)


def make_sim(tmp_path, stub, model="hosted_vllm/m", sampling=None):
    sim = UserSimulator(model=model, atoms=[], task_brief="brief", exec_fn=lambda c: "", repo_root="/app", readable_roots=("/app",), log_dir=tmp_path, sampling=sampling, completion=stub)
    sim._gate = {"kind": "approval", "gate": "G1", "stage": "RE", "result": GateResult()}
    return sim


def test_history_tools_and_sampling_go_to_litellm(tmp_path):
    blocks = [{"type": "thinking", "thinking": "", "signature": "s1"}]
    psf = {"anthropic_content_blocks": [{"type": "thinking", "thinking": "", "signature": "s1"}, {"type": "text", "text": "ok"}]}
    stub = Stub(response(content="ok", thinking_blocks=blocks, provider_specific_fields=psf), response(content="again"))
    sim = make_sim(tmp_path, stub, sampling={"reasoning_effort": "high", "cache_control": {"type": "ephemeral"}})
    sim._turn("[GATE APPROVAL] first")
    sim._turn("[GATE APPROVAL] second")
    first, second = stub.calls
    assert first["reasoning_effort"] == "high" and first["cache_control"] == {"type": "ephemeral"}
    assert [t["function"]["name"] for t in first["tools"]] == [t["name"] for t in simulator.TOOLS]
    assert first["messages"][0] == {"role": "system", "content": simulator.SYSTEM_PROMPT}
    assert first["messages"][1]["content"].startswith("brief\n\n[GATE APPROVAL] first")
    # the assistant turn goes back with its thinking blocks and original block order; later turns carry no brief
    replayed = second["messages"][2]
    assert replayed["thinking_blocks"] == blocks and replayed["provider_specific_fields"]["anthropic_content_blocks"] == psf["anthropic_content_blocks"]
    assert second["messages"][3] == {"role": "user", "content": "[GATE APPROVAL] second"}
    assert sim._gate["result"].closing_text == "again"


def test_invalid_tool_arguments_come_back_as_a_tool_error(tmp_path):
    stub = Stub(response(tool_calls=[("c1", "read_file", "not json")], finish="tool_calls"), response(content="ok"))
    sim = make_sim(tmp_path, stub)
    sim._turn("[GATE APPROVAL]")
    tool_msg = sim.messages[3]
    assert tool_msg["role"] == "tool" and tool_msg["tool_call_id"] == "c1" and "invalid arguments for read_file" in tool_msg["content"]
    assert sim._gate["result"].closing_text == "ok"
    events = [json.loads(line) for line in (tmp_path / "simulator.jsonl").read_text().splitlines()]
    assert any(e.get("event") == "tool" and e["error"] for e in events)


def test_usage_counts_split_cached_tokens():
    assert usage_counts({"prompt_tokens": 951, "completion_tokens": 5, "cache_read_input_tokens": 900, "cache_creation_input_tokens": 50}) == {
        "input_tokens": 1,
        "output_tokens": 5,
        "cache_read_input_tokens": 900,
        "cache_creation_input_tokens": 50,
    }
    assert usage_counts(None)["input_tokens"] == 0


def test_refusal_is_logged(tmp_path):
    sim = make_sim(tmp_path, Stub(response(content="", finish="content_filter")))
    sim._turn("[GATE APPROVAL]")
    assert '"event": "refusal"' in (tmp_path / "simulator.jsonl").read_text()


def test_not_specified_check_uses_structured_output():
    stub = Stub(response(content=json.dumps({"atom_ids": ["A1", "ZZ"], "reason": "r"})))
    out = check_not_specified("hosted_vllm/m", {"max_tokens": 32000, "reasoning_effort": "high"}, {"A1": {"id": "A1", "visibility": "hidden", "text": "t"}}, "q?", stub)
    call = stub.calls[0]
    assert call["response_format"]["type"] == "json_schema" and call["max_tokens"] == 16000 and call["reasoning_effort"] == "high"
    assert out["atom_ids"] == ["A1"]


def test_claude_requires_the_litellm_patch(monkeypatch):
    from litellm.llms.anthropic.common_utils import AnthropicModelInfo

    require_litellm_patch("hosted_vllm/m")  # not Claude: nothing to check
    require_litellm_patch("anthropic/claude-sonnet-5-5")  # the patch is applied in this environment
    monkeypatch.delattr(AnthropicModelInfo, "_is_claude_5_model")
    with pytest.raises(RuntimeError, match="apply_litellm_patches"):
        require_litellm_patch("anthropic/claude-sonnet-5-5")


def test_harness_rejects_retired_simulator_keys():
    from aidlc_exp.harness import AidlcOpenHandsHarness

    with pytest.raises(ValueError, match="sim_sampling"):
        AidlcOpenHandsHarness().configure({"agent_kwargs": {"condition": "c2", "sim_effort": "high"}})
    h = AidlcOpenHandsHarness()
    h.configure({"agent_kwargs": {"condition": "c2"}})
    assert h.sim_model == "anthropic/claude-sonnet-5-5" and h.sim_settings()["reasoning_effort"] == "high"
