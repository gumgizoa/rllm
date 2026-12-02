"""analyze.clean_stages: process compliance of one rollout (no document format items)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analyze import clean_stages  # noqa: E402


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
