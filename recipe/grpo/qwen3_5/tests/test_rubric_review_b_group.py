"""The shared-code parameters of the group-B review of agentos_bugfix_s7's rubric (tasks.md's format items, 2026-11-27):
a gate that fires only on a file that is mostly wrong, one label per ``group_parts`` item, sub-tasks written as list
items under the task line, and ``Total Tasks`` read as a line. Each is shown on small synthetic text, and each is shown
to leave the default behaviour as it was.
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

RECIPE = Path(__file__).resolve().parents[1]
REPO = RECIPE.parents[2]
sys.path.insert(0, str(REPO))

import pytest  # noqa: E402

from recipe.grpo.qwen3_5.workflow_rubric import aggregate, schema  # noqa: E402
from recipe.grpo.qwen3_5.workflow_rubric.context import Result  # noqa: E402
from recipe.grpo.qwen3_5.workflows.agentos_v2.reward import checks as C  # noqa: E402

S7 = RECIPE / "workflows" / "agentos_bugfix_s7" / "reward" / "rubric.yaml"
SCORING = {"item_weight": {"must": 1.0, "should": 0.25}, "stage": {"formula": "sigma_kappa"}}


# ---- a gate with ``below`` ------------------------------------------------------------------------------------------


def _it(iid: str, cls: str = "content", gate: dict | None = None, requirement: str = "must"):
    return SimpleNamespace(id=iid, cls=cls, gate=gate, requirement=requirement, weight=1.0, log_only=False)


def _stage(gate: dict, residue: Result):
    items = [_it("residue", gate=gate), _it("a"), _it("b"), _it("c"), _it("s", cls="structure")]
    results = {"residue": residue, **{k: Result(k, "pass", 1.0) for k in ("a", "b", "c", "s")}}
    return aggregate.group_score(items, results, SCORING)


def test_a_gate_without_below_fires_on_every_fail_as_before():
    one_left = Result("residue", "fail", 14 / 15, "residue: one fill-in")
    assert _stage({"cap_stage": 0.1}, one_left).score == 0.1
    assert _stage({"zero_stage": True}, one_left).score == 0.0
    assert _stage({"cap_stage": 0.1}, Result("residue", "pass", 1.0)).score == 1.0


def test_a_gate_with_below_leaves_a_nearly_clean_file_to_its_item():
    gate = {"cap_stage": 0.1, "below": 0.5}
    one_left = _stage(gate, Result("residue", "fail", 14 / 15, "residue: one fill-in"))
    # no cap: the item is one failed content item among four (a, b, c pass)
    assert one_left.cap == 1.0 and one_left.kappa == pytest.approx(3 / 4) and one_left.score == pytest.approx(3 / 4)
    copied = _stage(gate, Result("residue", "fail", 1 / 15, "residue: the example"))
    assert copied.cap == 0.1 and copied.score == 0.1  # the file the gate is for
    at_the_line = _stage(gate, Result("residue", "fail", 0.5))
    assert at_the_line.cap == 1.0  # "under", not "at or under"
    passed = _stage(gate, Result("residue", "pass", 1.0))
    assert passed.score == 1.0 and passed.kappa == 1.0  # a gate item that passes still counts nowhere


def test_a_structure_gate_with_below_counts_in_sigma():
    items = [_it("g", cls="structure", gate={"zero_stage": True, "below": 0.5}), _it("s", cls="structure"), _it("a")]
    results = {"g": Result("g", "fail", 0.8), "s": Result("s", "pass", 1.0), "a": Result("a", "pass", 1.0)}
    st = aggregate.group_score(items, results, SCORING)
    assert not st.zeroed and st.sigma == pytest.approx(0.5) and st.score == pytest.approx(0.5)


def test_the_schema_takes_below_next_to_a_gate_only():
    rub = schema.load(S7)
    it = next(i for i in rub.items if i.gate and "cap_stage" in i.gate)
    it.gate = {**it.gate, "below": 0.5}
    schema.validate(rub)  # raises on a rubric it does not take
    for bad in ({"below": 0.5}, {"cap_stage": 0.1, "below": 0}, {"cap_stage": 0.1, "below": 1.5}, {"cap_stage": 0.1, "below": True}, {"cap_stage": 0.1, "under": 0.5}):
        it.gate = bad
        with pytest.raises(schema.RubricError, match="gate"):
            schema.validate(rub)


# ---- tasks.md rules ---------------------------------------------------------------------------------------------------


def _rule(text: str, params: dict):
    item = SimpleNamespace(id="x", stage="create_tasks", check=SimpleNamespace(params=params), target=SimpleNamespace(ref="tasks", state="stage_end", type="artifact"))
    return C.tasks(item, SimpleNamespace(artifact_text=lambda aid, state="final": text))


GROUP1 = """#### Task Group 1: Fix the parser
**Dependencies:** None

- [ ] 1.0 Complete the parser fix
  - [ ] 1.1 Write 2-8 focused tests for the empty input
  - [ ] 1.2 Change the code so that the empty input parses
  - [ ] 1.3 Ensure the tests of this group pass

**Acceptance Criteria:**
- The tests written in 1.1 pass
"""
REVIEW_BULLETS = """
#### Task Group 2: Test Review & Gap Analysis
**Dependencies:** Task Group 1

- [ ] 2.0 Run all parser tests
  - Run the tests from Task Group 1 and the existing parser tests
    - with -x
  - Verify no regressions

**Acceptance Criteria:**
- All parser tests pass
"""
REVIEW_BARE = "\n#### Task Group 2: Test Review & Gap Analysis\n**Dependencies:** Task Group 1\n\n- [ ] 2.0 Run all parser tests\n\n**Acceptance Criteria:**\n- All pass\n"


def test_nested_subtasks_are_the_list_items_directly_under_the_task_line():
    (_, body), (_, review) = C.groups(GROUP1 + REVIEW_BULLETS)
    assert C.nested_subtasks(review) == [("Run the tests from Task Group 1 and the existing parser tests", ["    - with -x"]), ("Verify no regressions", [])]
    # the items end where the indentation does: the Acceptance Criteria bullets are no sub-tasks
    assert all("pass" not in t for t, _ in C.nested_subtasks(review))
    assert C.nested_subtasks(C.groups(REVIEW_BARE)[0][1]) == []
    assert C.nested_subtasks(["- Write tests", "- Fix"]) == []  # no task line to sit under


def test_group_subtasks_reads_list_items_only_when_asked():
    text = GROUP1 + REVIEW_BULLETS
    old = _rule(text, {"rule": "group_subtasks"})
    assert old.status == "fail" and old.score == 0.5 and "[2]" in old.detail
    assert _rule(text, {"rule": "group_subtasks", "nested_subtasks": True}).status == "pass"
    bare = _rule(GROUP1 + REVIEW_BARE, {"rule": "group_subtasks", "nested_subtasks": True})
    assert bare.status == "fail" and bare.score == 0.5  # a task line with nothing under it has no sub-task


IMPL_BULLETS = """#### Task Group 1: Fix the parser
- [ ] 1.0 Complete the parser fix
  - Write 2-8 focused tests for the empty input
  - Change the code so that the empty input parses
  - Run the tests of this group
"""
IMPL_BULLETS_CODE_FIRST = IMPL_BULLETS.replace("  - Write 2-8 focused tests for the empty input\n", "").replace("  - Run the tests of this group\n", "  - Update the docs\n")
IMPL_BARE = "#### Task Group 1: Fix the parser\n- [ ] 1.0 Complete the parser fix\n"


def test_test_first_reads_the_same_sub_tasks_and_leaves_an_empty_group_to_group_subtasks():
    on = {"rule": "test_first", "wide_words": True, "nested_subtasks": True}
    off = {"rule": "test_first", "wide_words": True}
    assert _rule(GROUP1, on).status == _rule(GROUP1, off).status == "pass"
    # unnumbered sub-tasks: read in order
    assert _rule(IMPL_BULLETS, off).status == "fail" and _rule(IMPL_BULLETS, off).score == 0.0
    assert _rule(IMPL_BULLETS, on).status == "pass"
    r = _rule(IMPL_BULLETS_CODE_FIRST, on)
    assert r.status == "fail" and r.score == 0.0 and "first sub-task writes no tests" in r.detail
    # no sub-task at all: group_subtasks' finding, not this item's too
    assert _rule(IMPL_BARE, off).status == "fail"
    assert _rule(IMPL_BARE, on).status == "not_applicable"
    assert _rule(IMPL_BARE, {"rule": "group_subtasks", "nested_subtasks": True}).status == "fail"
    both = _rule(GROUP1 + IMPL_BARE.replace("Group 1", "Group 2").replace("1.0", "2.0"), on)
    assert both.status == "pass" and "1 groups" in both.detail  # the empty group is not counted
    assert _rule("#### Task Group 1: Test Review & Gap Analysis\n- [ ] 1.0 Review\n", on).status == "fail"  # as before: no implementation group


def test_group_parts_asks_for_the_labels_it_is_given():
    no_criteria = GROUP1 + REVIEW_BULLETS.split("**Acceptance Criteria:**")[0]
    both = _rule(no_criteria, {"rule": "group_parts"})
    assert both.status == "fail" and both.score == 0.75 and "2:Acceptance Criteria" in both.detail
    crit = _rule(no_criteria, {"rule": "group_parts", "labels": ["Acceptance Criteria"]})
    assert crit.status == "fail" and crit.score == 0.5
    assert _rule(no_criteria, {"rule": "group_parts", "labels": ["Dependencies"]}).status == "pass"
    assert _rule(GROUP1 + REVIEW_BULLETS, {"rule": "group_parts", "labels": ["Acceptance Criteria"]}).status == "pass"
    assert _rule(GROUP1, {"rule": "group_parts", "labels": ["Notes"]}).status == "fail"  # not a label the rule knows


def test_total_as_a_line():
    text = "## Overview\nTotal Tasks: 9\n\n" + GROUP1  # 4 task lines, 3 sub-tasks, 1 group
    assert _rule(text, {"rule": "total", "impl_counts": True, "wide_words": True}).status == "fail"
    assert _rule(text, {"rule": "total", "impl_counts": True, "wide_words": True, "line_only": True}).status == "pass"
    assert _rule(text.replace("Total Tasks: 9", "Total Tasks: 0"), {"rule": "total", "line_only": True}).status == "fail"
    assert _rule(GROUP1, {"rule": "total", "line_only": True}).status == "fail"  # no line
    assert _rule(text.replace("Total Tasks: 9", "Total Tasks: 4"), {"rule": "total"}).status == "pass"  # the count still passes without it
