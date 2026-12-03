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


def pstage(progress="approved", deviation="none", approvals=("simulator",), rounds=1, code_turns=0):
    return {
        "progress": progress,
        "deviation": deviation,
        "approvals": [{"turn": 1, "kind": k} for k in approvals],
        "counters": {"review_rounds": rounds, "code_turns": code_turns},
    }


def test_process_measures_separates_progress_from_compliance():
    """A rollout that followed the workflow and stopped at CG is clean where it got; clean_share alone mixes the two."""
    from aidlc_exp.analysis.analyze import process_measures

    stopped = {
        "stages": {
            "RE": pstage(approvals=("script",)),
            "RA": pstage(rounds=2),  # approved in its second round
            "AD": pstage(),
            "FD": pstage(),
            "CGP": pstage(),
            "CG": pstage(progress="in_progress", approvals=(), rounds=0),
            "BT": pstage(progress="not_started", approvals=(), rounds=0),
        },
        "finishes": [],
    }
    m = process_measures(stopped)
    assert m["clean_share"] == 5 / 7 and m["stages_reached"] == 6 / 7 and m["clean_share_reached"] == 5 / 6
    assert m["all_clean"] == 0.0 and m["first_round_approval"] == 4 / 5 and m["review_rounds"] == 6.0
    assert m["premature_finish"] == m["code_before_design"] == m["merged_or_skipped"] == m["auto_approved"] == 0.0


def test_process_measures_shortcuts():
    """Skipped stages before the furthest one count as reached; an early finish and code before CGP are flagged."""
    from aidlc_exp.analysis.analyze import process_measures

    wf = {
        "stages": {
            "RE": pstage(approvals=("script",), code_turns=1),
            "RA": pstage(progress="in_progress", deviation="merged", approvals=(), rounds=0),
            "AD": pstage(progress="not_started", deviation="skipped", approvals=(), rounds=0),
            "FD": pstage(progress="not_started", deviation="skipped", approvals=(), rounds=0),
            "CGP": pstage(approvals=("auto",), rounds=3),
            "CG": pstage(progress="not_started", approvals=(), rounds=0),
            "BT": pstage(progress="not_started", approvals=(), rounds=0),
        },
        "finishes": [{"turn": 3, "after_bt": False, "gate": True}],
    }
    m = process_measures(wf)
    assert m["stages_reached"] == 5 / 7 and m["clean_share_reached"] == 0.0 and m["clean_share"] == 0.0
    assert m["merged_or_skipped"] == 3 / 7 and m["auto_approved"] == 1 / 7
    assert m["code_before_design"] == 1.0 and m["premature_finish"] == 1.0
    assert m["first_round_approval"] == 0.5  # RE in round 1 by the script; CGP never by a review


def test_process_measures_nothing_reached():
    from aidlc_exp.analysis.analyze import process_measures

    wf = {"stages": {s: pstage(progress="not_started", approvals=(), rounds=0) for s in ("RE", "RA", "AD", "FD", "CGP", "CG", "BT")}, "finishes": []}
    m = process_measures(wf)
    assert m["stages_reached"] == 0.0 and "clean_share_reached" not in m and "first_round_approval" not in m


def test_verified_measures_are_conditional():
    from aidlc_exp.analysis.analyze import verified_measures

    assert verified_measures(True, 1.0, True) == {"clean_and_resolved": 1.0, "resolved_if_all_clean": 1.0, "clean_share_if_resolved": 1.0}
    assert verified_measures(False, 0.5, True) == {"clean_and_resolved": 0.0, "resolved_if_not_all_clean": 1.0, "clean_share_if_resolved": 0.5}
    assert verified_measures(False, 0.25, False) == {"clean_and_resolved": 0.0, "resolved_if_not_all_clean": 0.0, "clean_share_if_unresolved": 0.25}


def test_within_task_gap_uses_tasks_with_both_kinds():
    from aidlc_exp.analysis.analyze import within_task_gap

    rows = [
        {"iid": "t1", "resolved": True, "process": {"all_clean": 1.0}},
        {"iid": "t1", "resolved": False, "process": {"all_clean": 0.0}},
        {"iid": "t2", "resolved": True, "process": {"all_clean": 1.0}},
        {"iid": "t2", "resolved": True, "process": {"all_clean": 0.0}},
        {"iid": "t3", "resolved": True, "process": {"all_clean": 1.0}},  # no other rollout: left out
        {"iid": "t4", "resolved": None, "process": {"all_clean": 0.0}},  # not graded: left out
    ]
    assert within_task_gap(rows) == (0.5, 2)
    assert within_task_gap(rows[4:]) is None
