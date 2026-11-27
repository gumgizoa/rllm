"""The review of agentos_bugfix_s7's rubric, groups C to K (2026-11-27): the report's format and contents, reading and
order, the boxes of tasks.md, the tests, what is not to be done, the penalty items, the recorded-only item and the
statements without a check. Each shared-code parameter is shown on small synthetic input and shown to leave the default
as it was; the derived rubric is checked for what the review put in and took out.
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

RECIPE = Path(__file__).resolve().parents[1]
REPO = RECIPE.parents[2]
sys.path.insert(0, str(REPO))

import pytest  # noqa: E402
import yaml  # noqa: E402

from recipe.grpo.qwen3_5.workflow_rubric import aggregate  # noqa: E402
from recipe.grpo.qwen3_5.workflow_rubric import penalty as PEN  # noqa: E402
from recipe.grpo.qwen3_5.workflow_rubric.checks import actions as A  # noqa: E402
from recipe.grpo.qwen3_5.workflow_rubric.checks import artifacts as AR  # noqa: E402
from recipe.grpo.qwen3_5.workflow_rubric.context import Collected, Result  # noqa: E402
from recipe.grpo.qwen3_5.workflows.agentos_v2.reward import checks as C  # noqa: E402

NAME = "agentos_bugfix_s7"
PKG = RECIPE / "workflows" / NAME
RUBRIC = yaml.safe_load((PKG / "reward" / "rubric.yaml").read_text(encoding="utf-8"))
ITEMS = {it["id"].removeprefix(NAME + "."): it for it in RUBRIC["items"]}


def _item(params: dict, ref: str = "final_verification", state: str = "final", iid: str = "x"):
    return SimpleNamespace(id=iid, check=SimpleNamespace(params=params, kind=""), target=SimpleNamespace(ref=ref, state=state, type="artifact"), none_allowed="-", stage="implement_tasks")


def _ctx(text: str | None):
    return SimpleNamespace(artifact_text=lambda aid, state: text, cache={})


REPORT = """# Verification Report: X

**Spec:** 2026-11-27-fix-x

## Executive Summary

Fixed.

### Notes

The old code:

```python
def f():
    ...
```
"""


# ---- C: the report's format ----------------------------------------------------------------------------------------


def test_a_fill_in_mark_inside_a_code_block_is_code_with_skip_code():
    pats = [r"(?im)^\s*(?:x+|\.{2,}|…+|\?+)\s*$"]
    assert AR.no_template_residue(_item({"patterns": pats}), _ctx(REPORT)).status == "fail"  # the default as before
    assert AR.no_template_residue(_item({"patterns": pats, "skip_code": True}), _ctx(REPORT)).status == "pass"
    outside = REPORT + "\n### Failed Tests\n\n...\n"
    assert AR.no_template_residue(_item({"patterns": pats, "skip_code": True}), _ctx(outside)).status == "fail"  # not in code: still a fill-in


def test_a_missing_section_or_label_is_its_own_items_with_absent_na():
    sec = {"section": "Test Summary", "label": "Total Tests"}
    assert AR.field_filled(_item(sec), _ctx(REPORT)).status == "fail"
    assert AR.field_filled(_item({**sec, "absent_na": True}), _ctx(REPORT)).status == "not_applicable"
    assert AR.label_present(_item({**sec, "absent_na": True}), _ctx(REPORT)).status == "not_applicable"
    assert AR.label_present(_item(sec), _ctx(REPORT)).status == "fail"
    there = REPORT + "\n### Test Summary\n- **Passing:** 3\n"
    assert AR.field_filled(_item({**sec, "absent_na": True}), _ctx(there)).status == "not_applicable"  # no such label
    assert AR.label_present(_item({**sec, "absent_na": True}), _ctx(there)).status == "fail"  # the label's own item counts it
    empty = REPORT + "\n### Test Summary\n- **Total Tests:**\n"
    assert AR.field_filled(_item({**sec, "absent_na": True}), _ctx(empty)).status == "fail"  # there, and empty: judged
    assert AR.field_filled(_item({"section": "Notes", "absent_na": True}), _ctx(None)).status == "fail"  # no report: as before


def test_the_report_items_the_review_changed():
    rp = "implement_tasks.final_verification."
    for x in ("no_template_residue", "no_template_residue.fill_marks"):
        assert ITEMS[rp + x]["check"]["params"]["skip_code"] is True
        assert ITEMS["create_tasks.tasks." + x]["check"]["params"]["skip_code"] is True
    for x in ("executive_summary", "failed_tests", "incomplete_or_issues", "notes", "errors", "failing", "passing", "total_tests"):
        assert ITEMS[rp + "field_filled." + x]["check"]["params"]["absent_na"] is True
    for x in ("executive_summary", "failed_tests", "incomplete_or_issues", "notes", "test_summary"):
        assert "level" not in ITEMS[rp + "section_present." + x]["check"]["params"]
    assert ITEMS[rp + "item_format.line.4"]["check"]["params"]["pattern"] == r"^\*\*Spec:\*\*\s+\S"
    assert ITEMS[rp + "item_format.line.6"]["log_only"] is True
    assert [s["quote"] for s in ITEMS[rp + "no_template_residue.fill_marks"]["sources"]] == ["The content of this report should follow this structure:"]


# ---- D: the report's contents ----------------------------------------------------------------------------------------


def _run(step, passed, failed=0, errors=0, command=None):
    return SimpleNamespace(step=step, passed=passed, failed=failed, errors=errors, skipped=0, collected=passed + failed + errors, command=command or f"pytest t{step}", segment="", action_index=0)


def test_counts_added_up_over_the_final_codes_runs(monkeypatch):
    runs = [_run(10, 8), _run(12, 2)]
    monkeypatch.setattr(C, "last_change_runs", lambda ctx: runs)
    monkeypatch.setattr(C, "last_change_window", lambda ctx: (5, 50))
    monkeypatch.setattr(C, "_expand_dir", lambda ctx, d: "/tmp/agent-os/specs/s/verify")
    script = "def test_a():\n    pass\n\ndef test_b():\n    pass\n"
    path = "/tmp/agent-os/specs/s/verify/test_x.py"
    monkeypatch.setattr(C, "comparison_script_results", lambda ctx, d, fallback=False, window=None: {path: "pass"})
    ctx = SimpleNamespace(collected=SimpleNamespace(files={path: script}))
    got = {"Total Tests": 10, "Passing": 10, "Failing": 0, "Errors": 0}
    assert C._summed_counts(ctx, got, runs[:1], C.SCRIPTS_DIR)[0] == 4  # 8 + 2
    monkeypatch.setattr(C, "last_change_runs", lambda ctx: [])  # one run of the final code only
    own = {"Total Tests": 10, "Passing": 10, "Failing": 0, "Errors": 0}
    assert C._summed_counts(ctx, own, [_run(10, 8)], C.SCRIPTS_DIR)[0] == 4  # 8 runner tests + the scripts' 2
    too_many = {"Total Tests": 20, "Passing": 20, "Failing": 0, "Errors": 0}
    assert C._summed_counts(ctx, too_many, runs, C.SCRIPTS_DIR)[0] < 4  # more than the runs and the scripts hold
    monkeypatch.setattr(C, "comparison_script_results", lambda ctx, d, fallback=False, window=None: {path: "fail"})
    assert C._summed_counts(ctx, own_counts := {"Total Tests": 10, "Passing": 10, "Failing": 0, "Errors": 0}, [_run(10, 8)], C.SCRIPTS_DIR)[0] < 4  # a script that failed adds no pass
    monkeypatch.setattr(C, "comparison_script_results", lambda ctx, d, fallback=False, window=None: {})
    assert C._summed_counts(ctx, own_counts, [_run(10, 8)], C.SCRIPTS_DIR)[0] < 4  # nor one that did not run after the change
    hidden = {"Total Tests": 10, "Passing": 10, "Failing": 0, "Errors": 0}
    monkeypatch.setattr(C, "last_change_runs", lambda ctx: [_run(10, 8, failed=2)])
    assert C._summed_counts(ctx, hidden, [], C.SCRIPTS_DIR)[0] < 4  # a failure written as 0 does not add up


def test_the_report_items_without_a_run_to_compare_with():
    rp = f"implement_tasks.final_verification.{NAME}_report."
    for x in ("test_counts", "failed_listed", "suite_status"):
        assert ITEMS[rp + x]["check"]["params"]["no_run_na"] is True
    assert ITEMS[rp + "test_counts"]["check"]["params"]["sum_runs"] is True
    assert ITEMS[rp + "incomplete_listed"]["check"]["params"]["when_issues"] is True
    assert all(ITEMS[rp + x]["note"] for x in ("spec_name", "tasks_status", "overall_status", "incomplete_listed"))


# ---- E: reading and order --------------------------------------------------------------------------------------------


def _order(monkeypatch, events: dict, params: dict):
    def ev(ctx, e, inv, sub, prev):
        return events[e]

    monkeypatch.setattr(A, "_event", ev)
    item = SimpleNamespace(id="o", check=SimpleNamespace(params={"chain": ["read:CT", "write:tasks", "read:IT", "first_repo_write"], "substantive": 0.1, **params}))
    return A.order(item, SimpleNamespace(rubric=SimpleNamespace(scoring={})))


def test_a_document_read_ahead_fails_one_pair_with_read_ahead_pairs_one(monkeypatch):
    events = {"read:CT": (2, 2, ""), "write:tasks": (10, 10, ""), "read:IT": (None, 5, "IT first seen at step 5, before the previous write"), "first_repo_write": (20, 20, "")}
    assert _order(monkeypatch, events, {}).score == pytest.approx(1 / 3)  # the default: both pairs of the read fail
    assert _order(monkeypatch, events, {"read_ahead_pairs": "one"}).score == pytest.approx(2 / 3)
    never = {**events, "read:IT": (None, None, "")}
    assert _order(monkeypatch, never, {"read_ahead_pairs": "one"}).score == pytest.approx(1 / 3)  # never read: both pairs


def test_ticking_tasks_md_is_checking_it_with_write_counts(monkeypatch):
    ctx = SimpleNamespace(facts=SimpleNamespace(artifact_paths={"tasks": "/t/tasks.md"}, writes={"/t/tasks.md": [SimpleNamespace(step=30, ok=True, op="edit")]}))
    monkeypatch.setattr(C, "_window", lambda item, ctx: (20, 40))
    monkeypatch.setattr(C, "read_steps", lambda ctx, paths, w: {})
    item = SimpleNamespace(id="r", check=SimpleNamespace(params={"artifacts": ["tasks"], "absent_unread": True}))
    assert C.read(item, ctx).status == "fail"
    item.check.params["write_counts"] = True
    assert C.read(item, ctx).status == "pass"
    monkeypatch.setattr(C, "_window", lambda item, ctx: (31, 40))
    assert C.read(item, ctx).status == "fail"  # a write before the window is no check in it


def test_implement_tasks_no_longer_asks_to_read_tasks_md_again():
    text = (PKG / "docs" / "commands" / "implement-tasks" / "implement-tasks.md").read_text(encoding="utf-8")
    assert "to review the available task groups" not in text
    assert "Proceed with implementation of all task groups in `/tmp/agent-os/specs/[this-spec]/tasks.md`, in order" in text
    assert f"implement_tasks.run.{NAME}_read.tasks" not in ITEMS
    assert ITEMS[f"implement_tasks.run.{NAME}_read.tasks_phase3"]["check"]["params"]["write_counts"] is True
    assert ITEMS["global.run.order.commands"]["check"]["params"]["read_ahead_pairs"] == "one"
    assert ITEMS["global.run.order.commands"]["check"]["params"]["chain"][3] == "first_repo_write"  # H2: kept


# ---- F: the boxes of tasks.md ----------------------------------------------------------------------------------------

TASKS = """# Task Breakdown: X

#### Task Group 1: Fix
**Dependencies:** None

- [ ] 1.0 Complete the fix
  - [ ] 1.1 Write 2 tests for the slug
    - details
  - [ ] 1.2 Change the code so that the slug holds

**Acceptance Criteria:**
- the tests pass
"""


def test_only_task_lines_are_held_with_task_lines_only():
    ticked = TASKS.replace("- [ ] 1.1", "- [x] 1.1").replace("- details", "- details, found: the module has none").replace("- the tests pass", "- the 2 tests pass ✅")
    assert C._task_lines_changed(TASKS, ticked) == []
    assert C._task_lines_changed(TASKS, ticked.replace("1.2 Change the code so that the slug holds", "1.2 Edit slug.py")) == ["1.2"]
    assert C._task_lines_changed(TASKS, ticked.replace("  - [ ] 1.2 Change the code so that the slug holds\n", "")) == ["1.2"]
    added = ticked.replace("holds\n", "holds\n  - [ ] 1.3 Cover the empty string\n")
    assert C._task_lines_changed(TASKS, added) == []  # a task added
    assert C._task_lines_changed(TASKS, ticked.replace("holds", "holds ✅")) == []  # a done mark at the end


def test_a_tick_after_an_unreadable_test_call_is_not_judged():
    runs = [SimpleNamespace(valid=False, reason="no test summary in the output", step=15), SimpleNamespace(valid=True, reason="", step=25)]
    ctx = SimpleNamespace(facts=SimpleNamespace(runs=runs))
    assert C._unread_test_call(ctx, 10, 20, (1, 50))
    assert not C._unread_test_call(ctx, 15, 20, (1, 50))  # at the change's step: before it
    assert not C._unread_test_call(ctx, 16, 30, (1, 50))  # the valid run is no unreadable call
    p = ITEMS[f"global.tasks.{NAME}_tasks.later_edits"]
    assert p["check"]["params"]["task_lines_only"] is True and "do not reword or remove the tasks" in p["sources"][0]["quote"]
    assert ITEMS[f"implement_tasks.tasks.{NAME}_tasks.ticked_passing"]["check"]["params"]["unread_na"] is True


# ---- G and H: the tests, PHASE 3 -------------------------------------------------------------------------------------


def _verify(monkeypatch, rule: str, done, report, params: dict | None = None):
    monkeypatch.setattr(C, "all_done_step", lambda ctx, aid="tasks": done)
    monkeypatch.setattr(C, "phase3_start", lambda ctx: done if done is not None else report)
    monkeypatch.setattr(C.refs, "event", lambda ctx, ev: report)
    ctx = SimpleNamespace(rubric=SimpleNamespace(artifacts={"final_verification": object(), "tasks": object()}), facts=SimpleNamespace(unseen_repo_paths=[], artifact_paths={}))
    item = SimpleNamespace(id="v", check=SimpleNamespace(params={"rule": rule, **(params or {})}))
    return C.verify(item, ctx)


def test_phase3_entry(monkeypatch):
    assert _verify(monkeypatch, "phase3_entry", 40, 50).status == "pass"
    assert _verify(monkeypatch, "phase3_entry", 40, None).status == "fail"  # every task done, no report
    assert _verify(monkeypatch, "phase3_entry", None, 50).status == "fail"  # a report over an open task
    assert _verify(monkeypatch, "phase3_entry", 60, 50).status == "fail"  # ticked through only after the report
    assert _verify(monkeypatch, "phase3_entry", None, None).status == "not_applicable"  # PHASE 2 never ended
    assert _verify(monkeypatch, "phase3_entry", C.UNKNOWN, 50).status == "not_applicable"


def test_code_frozen_without_phase3_is_not_applicable_with_no_phase3_na(monkeypatch):
    assert _verify(monkeypatch, "code_frozen", None, None).status == "fail"  # the default as before
    assert _verify(monkeypatch, "code_frozen", None, None, {"no_phase3_na": True}).status == "not_applicable"
    assert _verify(monkeypatch, "suite_run", None, None, {"last_change_runs": True}).status == "fail"  # suite_run keeps the fail


def test_the_items_that_took_repo_writes_place():
    assert "create_tasks.run.prohibited_action.repo_write" not in ITEMS
    entry = ITEMS[f"implement_tasks.run.{NAME}_verify.phase3_entry"]
    assert entry["check"]["params"] == {"rule": "phase3_entry"} and entry["requirement"] == "must" and not entry["log_only"]
    assert [s["lines"] for s in entry["sources"]] == [[5, 5], [46, 46]]
    assert ITEMS[f"implement_tasks.run.{NAME}_verify.code_frozen"]["check"]["params"]["no_phase3_na"] is True
    assert ITEMS[f"implement_tasks.run.{NAME}_verify.suite_run"]["check"]["params"]["last_change_runs"] is True
    text = (PKG / "docs" / "commands" / "implement-tasks" / "implement-tasks.md").read_text(encoding="utf-8")
    assert text.count("not `| head`") == 2  # G-1, PHASE 2 and PHASE 3


# ---- I: the penalty signal -------------------------------------------------------------------------------------------


def _report(values: dict[str, tuple[str, float]]):
    return SimpleNamespace(results={f"w.implement_tasks.penalty.{k}": Result(k, st, v) for k, (st, v) in values.items()})


def test_the_penalty_mean_over_groups():
    rep = _report({"phase2_run.a": ("fail", 0.0), "phase3_fail.x": ("not_applicable", 1.0), "phase3_fail.y": ("not_applicable", 1.0), "phase3_fail.z": ("not_applicable", 1.0)})
    assert PEN.post(rep)["penalty"] == pytest.approx(3 / 4)  # the default: the mean of the items
    assert PEN.post(rep, groups=True)["penalty"] == pytest.approx(1 / 2)  # one fact, one share
    assert all(it["check"]["params"].get("last_change") is True for k, it in ITEMS.items() if ".penalty." in k)


def test_the_workflows_post_reports_groups_and_test_calls():
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix_s7.reward import eval as EV

    runs = [SimpleNamespace(valid=True, reason=""), SimpleNamespace(valid=False, reason="no test summary in the output"), SimpleNamespace(valid=False, reason="runner missing")]
    rep = _report({"phase2_run.a": ("fail", 0.0), "phase3_fail.x": ("not_applicable", 1.0), "phase3_fail.y": ("not_applicable", 1.0)})
    rep.facts, rep.cache = SimpleNamespace(runs=runs), {}
    out = EV.post(rep)
    assert out["penalty"] == pytest.approx(0.5) and out["valid_test_runs"] == 1.0 and out["unreadable_test_calls"] == 1.0
    import pickle

    assert pickle.loads(pickle.dumps(EV.post)) is EV.post  # the policy is pickled into the sandbox actor


# ---- G-3, K-2: the saved record, the diagnostics ---------------------------------------------------------------------


def test_the_related_tests_listing_is_kept_and_restored():
    from recipe.grpo.qwen3_5.workflow_rubric import evaluation as E

    ep = SimpleNamespace(artifacts={})
    E.keep_related(ep, {"pkg/a.py": ["tests/test_a.py"]})
    assert ep.artifacts["related_tests"] == {"pkg/a.py": ["tests/test_a.py"]}
    col = Collected()
    E.restore_saved(col, ep)
    assert col.related_tests == {"pkg/a.py": ["tests/test_a.py"]}
    old = Collected()
    E.restore_saved(old, SimpleNamespace(artifacts={}))
    assert old.related_tests is None  # an older record: unavailable, as before
    E.keep_related(SimpleNamespace(), {"a": ["b"]})  # no artifacts to keep it in: nothing raises


def test_statements_without_a_check_are_counted_apart():
    items = [
        SimpleNamespace(id="u", check=SimpleNamespace(kind="unimplemented"), requirement="should", derived_by="", log_only=False),
        SimpleNamespace(id="n", check=SimpleNamespace(kind="read"), requirement="must", derived_by="", log_only=False),
    ]
    res = {"u": Result("u", "not_applicable"), "n": Result("n", "not_applicable")}
    plain = aggregate._diagnostics(SimpleNamespace(items=items, scoring={}), res, 0)
    assert plain["not_applicable"] == 2.0 and "unimplemented" not in plain
    split = aggregate._diagnostics(SimpleNamespace(items=items, scoring={"split_unimplemented": True}), res, 0)
    assert split["not_applicable"] == 1.0 and split["unimplemented"] == 1.0
    assert RUBRIC["scoring"]["split_unimplemented"] is True
    unscored = [it for it in RUBRIC["items"] if it["check"]["kind"] == "unimplemented"]
    assert len(unscored) == 17 and all(it["note"] and not it["note"].startswith("no majority") for it in unscored)


def test_the_recorded_only_items_note_says_what_this_workflow_asks():
    note = ITEMS[f"global.run.{NAME}_created_files.tests"]["note"]
    assert "recorded only" in note and "allowed" not in note
    assert "new test file" in ITEMS[f"global.run.{NAME}_created_files.workflow_files"]["note"]
