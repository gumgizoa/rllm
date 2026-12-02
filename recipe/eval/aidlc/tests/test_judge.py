"""Stage judge through litellm.completion (judge_model, judge_sampling); no network."""

import json
from types import SimpleNamespace

from aidlc_exp import harness
from aidlc_exp.judge import make_judge

PAYLOAD = {"state": {"expected_stage": "FD"}, "changes": [], "commands": [], "message": "# Functional Design Complete"}


def reply(content):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])


def test_judge_passes_sampling_and_parses():
    calls = []

    def completion(**kw):
        calls.append(kw)
        return reply(json.dumps({"activity_stages": ["FD", "XX"], "presentation": "approval", "presentation_stage": "FD", "workflow_ignored": False, "undeterminable": False, "rationale": "r"}))

    out = make_judge("hosted_vllm/m", {"api_base": "http://x/v1", "temperature": 0.0}, completion=completion)(PAYLOAD)
    assert out.presentation == "approval" and out.presentation_stage == "FD" and out.activity_stages == ["FD"]
    assert calls[0]["model"] == "hosted_vllm/m" and calls[0]["api_base"] == "http://x/v1" and calls[0]["response_format"]["type"] == "json_schema"


def test_judge_failure_is_none_and_logged():
    logs = []

    def completion(**kw):
        raise RuntimeError("down")

    assert make_judge("m", {}, log=lambda **k: logs.append(k), completion=completion)(PAYLOAD) is None
    assert logs and logs[0]["kind"] == "judge_error"


def test_harness_judge_settings():
    h = harness.AidlcOpenHandsHarness()
    h.configure({"agent_kwargs": {"config": "config/aidlc-c2.yaml"}})
    assert h.judge_model == "hosted_vllm/Qwen3.8-Flash-Next" and h.judge_settings()["temperature"] == 0.0
    h = harness.AidlcOpenHandsHarness()
    h.configure({"agent_kwargs": {"config": "config/aidlc-c2.yaml", "judge_model": "anthropic/claude-sonnet-5-5", "judge_sampling": "config/judge-claude-sonnet-5-5.yaml"}})
    assert h.judge_settings()["reasoning_effort"] == "low"
