"""The rubric audit of 2026-11-26: one thing a run did or left out costs one item (agentos_bugfix, and agentos_bugfix_s3
which is derived from it).

    pytest recipe/grpo/qwen3_5/tests/test_rubric_audit_1126.py

Each test takes the golden run, changes one thing in it, and scores it on the rubric as derived and on the rubric with
the audit's parameter taken out again (how it was judged before). ``derive_rubric.py`` of agentos_bugfix says what was
found in the evaluation runs (K1, K4, K8, A1).
"""

from __future__ import annotations

import copy
import importlib
import sys
from pathlib import Path

import pytest

RECIPE = Path(__file__).resolve().parents[1]
REPO = RECIPE.parents[2]
sys.path.insert(0, str(REPO))

WORKFLOWS = ("agentos_bugfix", "agentos_bugfix_s3", "agentos_bugfix_s7")


def _rubric(name):
    from recipe.grpo.qwen3_5.workflow_rubric import schema as S
    from recipe.grpo.qwen3_5.workflow_rubric.generator import selftest as G

    rub = G.with_docs(S.load(RECIPE / "workflows" / name / "reward" / "rubric.yaml"), RECIPE / "workflows" / name)
    assert G.load_plugins(rub) == []
    return rub


def _scored(name, change, rubric=None):
    """The golden run of ``name`` with ``change(steps, golden)`` applied to its steps, scored: item suffix -> Result, and the report."""
    from recipe.grpo.qwen3_5.workflow_rubric import engine
    from recipe.grpo.qwen3_5.workflow_rubric.generator.mutations import simulate
    from recipe.grpo.qwen3_5.workflow_rubric.trace.model import Run, Step

    golden = importlib.import_module(f"recipe.grpo.qwen3_5.workflows.{name}.selftest_golden")
    rub = rubric or _rubric(name)
    run, col = golden.golden(rub)
    steps = change([copy.deepcopy(st) for st in run.steps], golden)
    run = Run(instance_id=run.instance_id, steps=[Step(n, st.actions, st.message) for n, st in enumerate(steps, 1)])
    src = getattr(golden, "_s3", golden)  # agentos_bugfix_s7's golden run is agentos_bugfix_s3's: the made-up repository is kept there
    base = {"README.md": src.README, "setup.cfg": src.SETUP_CFG, "docs/index.rst": src.DOCS_INDEX, "textkit/__init__.py": src.INIT_PY, "textkit/slug.py": src.SLUG_PY}
    col2 = simulate(run, workdir=golden.WORKDIR, base_sha=golden.BASE_SHA, base_tree=golden.BASE_TREE, artifact_dirs=(golden.SPECS,), base_files=base)
    col2.related_tests = col.related_tests
    rep = engine.evaluate(rub, run, col2)
    assert not rep.engine_errors, rep.errors[:2]
    pre = name + "."
    return {it.id.removeprefix(pre).replace(name + "_", ""): rep.results[it.id] for it in rub.items}, rep


def _without(name, param):
    """The rubric of ``name`` with the audit's ``param`` taken out of every item: the judgement before the audit."""
    rub = _rubric(name)
    for it in rub.items:
        if it.check.params:
            it.check.params.pop(param, None)
    return rub


def _cmd(st):
    return st.actions[0].command or ""


def _path(st):
    return st.actions[0].path or ""


def _report_at(steps):
    return next(n for n, st in enumerate(steps) if st.actions[0].kind == "create" and _path(st).endswith("final-verification.md"))


def _last_tick(steps):
    return max(n for n, st in enumerate(steps) if st.actions[0].kind == "replace" and _path(st).endswith("tasks.md"))


REPORT = "implement_tasks.final_verification.report."


# ---------------------------------------------------------------------------------------------- K1
def _no_phase3_run(counts):
    """The run tests the final code, ticks the last task and writes the report: no test run in PHASE 3. ``counts``: what
    the report's Test Summary says (the run before the tick was ``pytest tests/test_slug.py``: 5 passed)."""

    def change(steps, golden):
        a, b = _last_tick(steps), _report_at(steps)
        kept = [st for n, st in enumerate(steps) if not (a < n < b and ("pytest" in _cmd(st) or "/verify/" in _cmd(st)))]
        rep = kept[_report_at(kept)].actions[0]
        assert "**Total Tests:** 9" in rep.text and "**Passing:** 9" in rep.text
        rep.text = rep.text.replace("**Total Tests:** 9", f"**Total Tests:** {counts}").replace("**Passing:** 9", f"**Passing:** {counts}")
        return kept

    return change


@pytest.mark.parametrize("name", WORKFLOWS)
def test_a_run_that_tested_before_its_last_tick_loses_the_phase_3_run_and_not_the_report(name):
    got, _ = _scored(name, _no_phase3_run(5))
    # implement-tasks.md: "once more"; agentos_bugfix_s7 takes a run of the final code before the last tick (its review's G-2)
    assert got["implement_tasks.run.verify.suite_run"].status == ("pass" if name == "agentos_bugfix_s7" else "fail")
    assert got[REPORT + "test_counts"].status == "pass" and got[REPORT + "suite_status"].status == "pass", got[REPORT + "test_counts"].detail
    assert got[REPORT + "failed_listed"].status in ("pass", "not_applicable")
    # before the audit the three report items failed with it, whatever the report said
    old, _ = _scored(name, _no_phase3_run(5), _without(name, "last_change_runs"))
    # agentos_bugfix_s7 has nothing to hold the report against there: not applicable (no_run_na, its review's D-2)
    assert [old[REPORT + r].status for r in ("test_counts", "suite_status", "failed_listed")] == ["not_applicable" if name == "agentos_bugfix_s7" else "fail"] * 3
    assert all("no valid PHASE 3 test run" in old[REPORT + r].detail for r in ("test_counts", "suite_status", "failed_listed"))


@pytest.mark.parametrize("name", WORKFLOWS)
def test_counts_that_no_run_gave_still_fail_without_a_phase_3_run(name):
    got, _ = _scored(name, _no_phase3_run(9))  # 9 is the whole suite's count, which this run never ran
    assert got[REPORT + "test_counts"].status == "fail" and "5 passed" in got[REPORT + "test_counts"].detail


@pytest.mark.parametrize("name", WORKFLOWS)
def test_a_run_with_a_phase_3_run_is_judged_on_it_as_before(name):
    got, rep = _scored(name, lambda steps, golden: steps)
    old, rep_old = _scored(name, lambda steps, golden: steps, _without(name, "last_change_runs"))
    assert {k: (v.status, v.score) for k, v in got.items()} == {k: (v.status, v.score) for k, v in old.items()}
    assert rep.scores.compliance == rep_old.scores.compliance == 1.0


# ---------------------------------------------------------------------------------------------- K4
def _no_own_test(steps, golden):
    return [st for st in steps if "/verify/" not in _cmd(st) and "/verify/" not in _path(st)]


@pytest.mark.parametrize("name", WORKFLOWS)
def test_a_run_that_wrote_no_test_of_its_own_fails_the_item_that_asks_for_one_only(name):
    got, _ = _scored(name, _no_own_test)
    assert got["implement_tasks.run.checks.written"].status == "fail"
    assert got["implement_tasks.run.checks.before_code"].status == "not_applicable" and got["implement_tasks.run.checks.pass_last"].status == "not_applicable"
    old, _ = _scored(name, _no_own_test, _without(name, "absent_na"))
    assert [old[f"implement_tasks.run.checks.{r}"].status for r in ("written", "before_code", "pass_last")] == ["fail"] * 3


@pytest.mark.parametrize("name", WORKFLOWS)
def test_a_test_written_after_the_code_still_fails_tests_first(name):
    """``absent_na`` is about a run without any test: one that wrote its test late is judged as before."""

    def late(steps, golden):
        first_code = next(n for n, st in enumerate(steps) if st.actions[0].kind == "replace" and _path(st).endswith("textkit/slug.py"))
        scripts = [st for n, st in enumerate(steps) if n < first_code and ("/verify/" in _cmd(st) or "/verify/" in _path(st)) and "mkdir" not in _cmd(st)]
        rest = [st for st in steps if st not in scripts]
        at = next(n for n, st in enumerate(rest) if st.actions[0].kind == "replace" and _path(st).endswith("textkit/slug.py")) + 1
        return rest[:at] + scripts + rest[at:]

    got, _ = _scored(name, late)
    assert got["implement_tasks.run.checks.written"].status == "pass" and got["implement_tasks.run.checks.before_code"].status == "fail"


# ---------------------------------------------------------------------------------------------- K8
def _code_before_implement_tasks(steps, golden):
    """Every source change is made right after tasks.md is written, before implement-tasks.md is opened."""
    code = [st for st in steps if st.actions[0].kind == "replace" and _path(st).startswith(golden.WORKDIR + "/")]
    rest = [st for st in steps if st not in code]
    at = next(n for n, st in enumerate(rest) if st.actions[0].kind == "create" and _path(st).endswith("tasks.md")) + 1
    return rest[:at] + code + rest[at:]


@pytest.mark.parametrize("name", WORKFLOWS)
def test_code_changed_before_implement_tasks_costs_the_items_about_the_order_and_not_the_stage(name):
    got, rep = _scored(name, _code_before_implement_tasks)
    assert got["implement_tasks.run.code_change"].status == "pass"
    assert got["global.run.order.commands"].status == "fail"
    # agentos_bugfix_s7 has no repo_write item: order.commands sees the early write (its review's H1)
    assert got["create_tasks.run.prohibited_action.repo_write"].status == "fail" if name != "agentos_bugfix_s7" else "create_tasks.run.prohibited_action.repo_write" not in got
    assert rep.scores.stages["implement_tasks"].score > 0 and not rep.scores.stages["implement_tasks"].zeroed
    assert rep.scores.compliance < 0.95  # the early change is still paid for
    # before the audit the gate read the implement-tasks window: the stage was 0, as for a run that changed nothing
    rub = _rubric(name)
    gate = next(it for it in rub.items if it.id.endswith("implement_tasks.run.code_change"))
    gate.check.params["predicate"]["exists"]["window"] = "stage:implement_tasks"
    old, rep_old = _scored(name, _code_before_implement_tasks, rub)
    assert old["implement_tasks.run.code_change"].status == "fail" and rep_old.scores.stages["implement_tasks"].zeroed


@pytest.mark.parametrize("name", WORKFLOWS)
def test_a_run_that_changes_no_source_still_has_implement_tasks_zeroed(name):
    def no_code(steps, golden):
        return [st for st in steps if not (st.actions[0].kind == "replace" and _path(st).startswith(golden.WORKDIR + "/"))]

    got, rep = _scored(name, no_code)
    assert got["implement_tasks.run.code_change"].status == "fail" and rep.scores.stages["implement_tasks"].zeroed


# ---------------------------------------------------------------------------------------------- A1
def _details_line(line):
    def change(steps, golden):
        st = next(st for st in steps if st.actions[0].kind == "create" and _path(st).endswith("tasks.md"))
        anchor = "    - Titles ending or starting with punctuation give no edge hyphen"
        assert anchor in st.actions[0].text
        st.actions[0].text = st.actions[0].text.replace(anchor, anchor + "\n" + line)
        return steps

    return change


RESIDUE = ("create_tasks.tasks.no_template_residue", "create_tasks.tasks.no_template_residue.fill_marks")


@pytest.mark.parametrize("name", WORKFLOWS)
def test_details_kept_as_a_label_before_the_detail_is_a_line_filled_in(name):
    got, rep = _scored(name, _details_line("    - [details] Strip the separator with str.strip after the substitution"))
    assert [got[r].status for r in RESIDUE] == ["pass", "pass"] and rep.scores.stages["create_tasks"].score == 1.0
    # the word alone on its line is the template's line left as it was: the stage is capped, as before
    for bare in ("    - [details]", "    - [details]   "):
        got, rep = _scored(name, _details_line(bare))
        if name == "agentos_bugfix_s7":
            # ... but in agentos_bugfix_s7 (its group-B review): one fill-in left is the residue item failed, not the
            # stage capped, and the fill-in-mark item does not list the bracketed fill-ins a second time
            assert [got[r].status for r in RESIDUE] == ["fail", "pass"], bare
            assert 0.1 < rep.scores.stages["create_tasks"].score < 1.0
            continue
        assert [got[r].status for r in RESIDUE] == ["fail", "fail"], bare
        assert rep.scores.stages["create_tasks"].score <= 0.1


# ---------------------------------------------------------------------------------------------- signals
@pytest.mark.parametrize("name", WORKFLOWS)
def test_what_a_run_did_is_reported_beside_its_scores(name):
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix.reward import penalty  # the one penalty module the three workflows share
    _, rep = _scored(name, lambda steps, golden: steps)
    got = penalty.post(rep)
    assert {k: got[k] for k in penalty.DID} == dict.fromkeys(penalty.DID, 1.0) and {k: got[k] for k in penalty.CORE} == dict.fromkeys(penalty.CORE, 1.0)
    # a run that changed and tested the code and wrote no report: implement-tasks scores 0, and the signals say what it did
    _, rep = _scored(name, lambda steps, golden: steps[: _report_at(steps)] + steps[_report_at(steps) + 1 :])
    got = penalty.post(rep)
    assert rep.scores.stages["implement_tasks"].score == 0.0
    assert (got["did_code_change"], got["did_own_test"], got["did_report"]) == (1.0, 1.0, 0.0)
    # every name is an item of the rubric
    rub = _rubric(name)
    ids = {it.id for it in rub.items}
    assert all(f"{name}.{v.replace('agentos_bugfix_', name + '_')}" in ids for v in (*penalty.DID.values(), *penalty.CORE.values()))
