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
