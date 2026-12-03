"""analyze.clean_stages: process compliance of one rollout (no document format items)."""

from __future__ import annotations

import json

from aidlc_exp.analysis.analyze import clean_stages  # noqa: E402


def stage(deviation="none", approvals=("simulator",), code_turns=0):
    return {"deviation": deviation, "approvals": [{"turn": 1, "kind": k} for k in approvals], "counters": {"code_turns": code_turns}}


def test_clean_stages_reasons():
    wf = {
        "stages": {
            "WD": stage(approvals=()),  # not a workflow stage of the metric
            "RE": stage(approvals=("script",)),
            "RA": stage(deviation="merged", approvals=("simulator",)),
            "AD": stage(approvals=("auto",)),
            "FD": stage(deviation="abandoned", approvals=("auto", "simulator")),
            "CGP": stage(code_turns=2),
            "CG": stage(code_turns=3),  # code is expected in Code Generation
            "BT": stage(deviation="skipped", approvals=()),
        }
    }
    assert clean_stages(wf) == {
        "RE": [],
        "RA": ["merged"],
        "AD": ["auto"],
        "FD": ["abandoned"],
        "CGP": ["code"],
        "CG": [],
        "BT": ["skipped", "not_approved"],
    }


def test_clean_stages_unreached_stage_is_not_clean():
    wf = {"stages": {"RE": stage(), "BT": stage(approvals=())}}
    assert clean_stages(wf) == {"RE": [], "BT": ["not_approved"]}


def test_condition_verdicts_from_episodes(tmp_path):
    """Official verdicts come from rLLM's episodes in the condition directory, per (task id, attempt)."""
    from aidlc_exp.common import condition_verdicts

    ep = tmp_path / "c6" / "episodes"
    ep.mkdir(parents=True)
    (ep / "episode_000000_a_0.json").write_text(json.dumps({"id": "swe_feat/task-1:0", "is_correct": True}))
    (ep / "episode_000001_a_1.json").write_text(json.dumps({"id": "swe_feat/task-1:1", "is_correct": False}))
    (ep / "episode_000002_b_0.json").write_text(json.dumps({"id": "instance_x:0", "is_correct": False}))
    assert condition_verdicts(tmp_path / "c6") == {("task-1", 0): True, ("task-1", 1): False, ("instance_x", 0): False}


def test_paired_sign_test_is_mcnemar_with_one_attempt():
    from aidlc_exp.analysis.analyze import paired_sign_test

    a = {("t1", 0): True, ("t2", 0): True, ("t3", 0): False, ("t4", 0): True}
    b = {("t1", 0): False, ("t2", 0): False, ("t3", 0): False, ("t4", 0): True, ("t5", 0): True}
    n, a_hi, b_hi, p = paired_sign_test(a, b)
    assert (n, a_hi, b_hi) == (4, 2, 0) and p == 0.5


def test_paired_sign_test_uses_rates_over_attempts():
    from aidlc_exp.analysis.analyze import paired_sign_test

    # t1: A 2/2 vs B 1/2 -> A higher; t2: A 1/2 vs B 1/2 -> tie; attempts are not paired one to one
    a = {("t1", 0): True, ("t1", 1): True, ("t2", 0): True, ("t2", 1): False}
    b = {("t1", 0): False, ("t1", 1): True, ("t2", 0): False, ("t2", 1): True}
    assert paired_sign_test(a, b)[:3] == (2, 1, 0)


def test_report_counts_every_attempt(tmp_path):
    """Two attempts of one task are two rollouts in the resolve rate, one task in the comparison."""
    from aidlc_exp.analysis.analyze import report

    for cond, verdicts in (("c1", [True, False]), ("c2", [False, False])):
        d = tmp_path / cond
        (d / "episodes").mkdir(parents=True)
        for k, ok in enumerate(verdicts):
            (d / "episodes" / f"episode_{k}.json").write_text(json.dumps({"id": f"instance_t:{k}", "is_correct": ok}))
            roll = d / "rollouts" / "instance_t" / f"attempt{k}-1203000000"
            roll.mkdir(parents=True)
            summary = {"instance_id": "instance_t", "condition": "c1", "termination": "finish", "agent_seconds": 1.0, "wall_seconds": 2.0}
            (roll / "summary.json").write_text(json.dumps(summary))
    text = report(str(tmp_path))
    assert "| c1 | 1 | 2 | 2 | 1 | 50.0% |" in text and "| c2 | 1 | 2 | 2 | 0 | 0.0% |" in text
    assert "| c1 vs c2 | 1 | 1 | 0 | 1 |" in text
