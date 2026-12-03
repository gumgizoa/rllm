"""Harness pieces the GRPO recipe relies on: per-task condition, termination mapping, rollout metrics."""

import json

import pytest
from aidlc_exp import harness, workflow

from rllm.workflows.workflow import TerminationReason


def write_atoms(root, task_id, condition):
    d = root / task_id
    d.mkdir(parents=True)
    hidden = ["A1"] if condition == "c6" else []
    atoms = [{"id": "A1", "stage": "functional_design", "visibility": "hidden" if hidden else "visible", "text": "x"}]
    (d / "atoms.json").write_text(json.dumps({"summary": {"task": task_id, "condition": condition, "hidden": hidden}, "atoms": atoms}))


def test_task_condition(tmp_path):
    write_atoms(tmp_path, "t6", "c6")
    write_atoms(tmp_path, "t2", "c2")
    assert harness.task_condition(str(tmp_path), "t6") == "c6"
    assert harness.task_condition(str(tmp_path), "t2") == "c2"
    write_atoms(tmp_path, "bad", "c1")
    with pytest.raises(ValueError, match="names condition"):
        harness.task_condition(str(tmp_path), "bad")


def test_auto_condition_and_context_overflow_options():
    h = harness.AidlcOpenHandsHarness()
    h.configure({"agent_kwargs": {"config": "config/aidlc-c6.yaml", "condition": "auto", "uat": "off", "context_overflow": "grade"}})
    assert h.condition == "auto" and h.context_overflow == "grade"
    assert harness.AidlcOpenHandsHarness().context_overflow == "fail"
    with pytest.raises(ValueError, match="context_overflow"):
        harness.AidlcOpenHandsHarness().configure({"agent_kwargs": {"condition": "c2", "context_overflow": "other"}})


def test_terminations_feed_the_recipe():
    """Budget ends are the ones the GRPO recipe scales; errors are the ones compact_filtering drops."""
    t = harness.TERMINATIONS
    assert t["agent_timeout"] == TerminationReason.AGENT_TIMEOUT
    assert t["step_limit"] == TerminationReason.MAX_TURNS_EXCEEDED
    assert t["context_exceeded"] == TerminationReason.MAX_PROMPT_LENGTH_EXCEEDED
    assert t["orchestrator_error"] == t["error"] == TerminationReason.ERROR
    assert "completed" not in t and "stalled" not in t


def test_rollout_metrics(tmp_path):
    atoms = tmp_path / "atoms"
    write_atoms(atoms, "t6", "c6")
    log = tmp_path / "roll"
    (log / "records").mkdir(parents=True)
    (log / "records" / "turn-1.json").write_text(json.dumps({"actual_stage": "RA", "compliance": {"turn_end_at_gate": "pass", "answers_prefilled": "fail"}}))
    (log / "ledger.jsonl").write_text(json.dumps({"disclosure_path": "question", "hidden_atom_ids": ["A1"], "gate": "G6"}) + "\n")
    wf = workflow.Tracker(condition="c6", intervention=False, uat=False).summary()
    m = harness.rollout_metrics(log, {"instance_id": "t6", "condition": "c6", "workflow": wf}, str(atoms))
    assert m["aidlc/c6"] == 1.0 and m["aidlc/questions"] == 1.0 and m["aidlc/recovery"] == 1.0
    assert 0.0 <= m["aidlc/compliance"] <= 1.0 and m["aidlc/all_clean"] == 0.0 and m["aidlc/deviations"] == 0.0
    # nothing was reached in a fresh workflow; the process measures are there under aidlc/
    assert m["aidlc/stages_reached"] == 0.0 and m["aidlc/clean_share"] == 0.0 and m["aidlc/premature_finish"] == 0.0
    assert "aidlc/clean_share_reached" not in m
    assert all(isinstance(v, float) for v in m.values())
    assert harness.rollout_metrics(log, {"instance_id": "t", "condition": "c1", "workflow": None}, str(atoms)) == {"aidlc/c6": 0.0}


def test_verified_metrics_combine_verdict_and_process():
    """The engine calls verified_metrics after the verifier: the clean/resolve measures come from the episode alone."""
    from rllm.types import Episode

    flow = harness.AidlcOpenHandsHarness()
    ep = Episode(is_correct=True, metrics={"aidlc/all_clean": 1.0, "aidlc/clean_share": 1.0})
    assert flow.verified_metrics(ep) == {"aidlc/clean_and_resolved": 1.0, "aidlc/resolved_if_all_clean": 1.0, "aidlc/clean_share_if_resolved": 1.0}
    ep = Episode(is_correct=False, metrics={"aidlc/all_clean": 0.0, "aidlc/clean_share": 0.5})
    assert flow.verified_metrics(ep) == {"aidlc/clean_and_resolved": 0.0, "aidlc/resolved_if_not_all_clean": 0.0, "aidlc/clean_share_if_unresolved": 0.5}
    assert flow.verified_metrics(Episode(is_correct=True, metrics={"aidlc/c6": 0.0})) == {}
