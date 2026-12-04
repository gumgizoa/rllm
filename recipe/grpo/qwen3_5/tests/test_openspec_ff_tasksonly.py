"""openspec_ff_tasksonly's rubric (``openspec_ff_variants/tasksonly_rubric.py``): four gates, thirteen items, the penalty items.

The run scored is openspec_ff's golden run (``selftest_golden.py``) with one thing changed. It also writes a proposal,
specs and a design, which this rubric does not look at; its documents are openspec_ff's, so the rubric is pointed at
that package for the document fingerprints.
"""

import copy
import dataclasses
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from recipe.grpo.qwen3_5 import workflows
from recipe.grpo.qwen3_5.workflow_rubric import engine, evaluation, facts
from recipe.grpo.qwen3_5.workflow_rubric.schema import RubricError
from recipe.grpo.qwen3_5.workflow_rubric.trace.model import Action, Step
from recipe.grpo.qwen3_5.workflows.openspec_ff import selftest_golden as SG
from recipe.grpo.qwen3_5.workflows.openspec_ff.reward import checks as CK
from recipe.grpo.qwen3_5.workflows.openspec_ff.reward import openspec_kinds as OS
from recipe.grpo.qwen3_5.workflows.openspec_ff_tasksonly.reward.eval import Evaluation
from recipe.grpo.qwen3_5.workflows.openspec_ff_variants import tasksonly_rubric

P = "openspec_ff."
TASKS = "/openspec/changes/issue/tasks.md"
VERIFY = "/openspec/changes/issue/verify.md"
PKG = Path(tasksonly_rubric.__file__).resolve().parents[1] / "openspec_ff_tasksonly"
ITEMS = ("explore.run.writes_nothing", "ff.tasks.tasks.verification", "apply.run.read_files.context", "apply.tasks.openspec_ff_tasks.done_or_reasoned",
         "verify.run.read_files.artifacts", "verify.verify.no_template_residue", "global.run.order.actions", "global.run.docs_read", "global.run.procedure_calls", "global.run.stage_bounds",
         "global.run.forbidden_commands", "global.run.test_files", "global.run.scratch_files")  # fmt: skip
# openspec_ff's penalty items, scored here inside compliance; false_report is false_clean_claim and critical_missing as one
TRUTH = ("ff.penalty.false_baseline", "verify.penalty.false_report", "verify.penalty.task_count_mismatch", "verify.penalty.no_run_after_change", "verify.penalty.left_broken")
GROUPS = {"group.artifact", "group.accuracy", "group.action"}


@pytest.fixture(scope="module")
def rubric():
    return dataclasses.replace(Evaluation().rubric, path=Path(SG.__file__).parent / "reward" / "rubric.yaml")


def _golden():
    run, col = SG.golden(None)
    return copy.deepcopy(run), col


def _score(rubric, run, col):
    for n, st in enumerate(run.steps, 1):
        st.n = n
    rep = engine.evaluate(rubric, run, col)
    assert rep.engine_errors == 0, rep.errors
    return rep


def _failed(rep) -> set[str]:
    return {k[len(P) :] for k, r in rep.results.items() if r.status == "fail"}


def _sh(command, observation=""):
    return Step(0, [Action("shell", "terminal", command=command, observation=observation)])


def _at(run, pred, last=False):
    hits = [i for i, st in enumerate(run.steps) if any(pred(a) for a in st.actions)]
    assert hits
    return hits[-1] if last else hits[0]


def _is_edit(a):
    return a.kind == "replace" and (a.path or "").startswith("/testbed/")


def _writes(path):
    return lambda a: a.path == path and a.kind == "create"


def _reads(doc):
    return lambda a: (a.kind == "view" and (a.path or "").endswith(doc)) or (a.kind == "shell" and doc in (a.command or ""))


# ---------------------------------------------------------------------------------------- the rubric itself
def test_the_committed_rubric_is_what_the_builder_writes():
    assert yaml.safe_load((PKG / "reward" / "rubric.yaml").read_text(encoding="utf-8")) == tasksonly_rubric.build(PKG)


def test_four_gates_thirteen_items_and_the_penalty_items(rubric):
    gates = [i for i in rubric.items if i.gate]
    assert {i.id[len(P) :] for i in rubric.items if not i.gate} == {*ITEMS, *TRUTH}
    assert all(i.gate == {"zero_stage": True} for i in gates)
    # tasks.md (ff, and explore: what it found reaches the change through the tasks), the code change, verify.md, the archive by the CLI
    assert sorted(i.stage for i in gates) == ["apply", "archive", "archive", "explore", "ff", "verify"]
    assert not [i for i in rubric.items if i.log_only]
    groups = rubric.scoring["groups"]
    assert rubric.scoring["aggregate"] == "groups" and {k: v["weight"] for k, v in groups.items()} == {"artifact": 0.3, "accuracy": 0.3, "action": 0.4}
    assert [len(g["items"]) for g in groups.values()] == [3, 3, 12]
    assert set(rubric.artifacts) == {"change", "tasks", "verify"}
    by_id = {i.id[len(P) :]: i.check.params for i in rubric.items}
    assert by_id["global.run.order.actions"]["chain"] == ["read:FF", "write:tasks", "read:AP", "first_repo_write", "read:VF", "write:verify"]
    assert by_id["apply.run.read_files.context"]["artifacts"] == by_id["verify.run.read_files.artifacts"]["artifacts"] == ["tasks"]
    assert all(i.requirement == "must" for i in rubric.items if not i.log_only)


def test_the_workflow_is_scored_by_its_own_rubric_under_openspec_ff_s_signal_names():
    spec = workflows.WORKFLOWS["openspec_ff_tasksonly"]
    ev = spec.scorers["openhands-sdk"]()
    assert ev.rubric.path == PKG / "reward" / "rubric.yaml" and ev.prefix == "openspec_ff"
    assert (spec.reward_signal, spec.penalty_signal) == ("openspec_ff/compliance", None) and ev.post is None
    # the documents the engine fingerprints are the variant's, each as the rubric recorded it
    import hashlib

    for s in ev.rubric.sources:
        assert hashlib.sha256((PKG / s.path).read_bytes()).hexdigest() == s.sha256, s.id


def test_the_golden_run_and_its_variants_pass_every_item(rubric):
    for v in (None, *SG.VARIANTS):
        run, col = SG.golden(None, variant=v) if v else SG.golden(None)
        rep = _score(rubric, copy.deepcopy(run), col)
        assert _failed(rep) == set(), (v, _failed(rep))
        assert rep.scores.compliance == 1.0 and set(rep.scores.signals) == GROUPS | {"gates_failed"}


# ---------------------------------------------------------------------------------------- the checkbox
def test_a_box_holding_only_x_is_done_whatever_its_spacing_and_any_other_marker_is_an_open_task():
    text = "- [ ] 1.1 a\n- [x] 1.2 b\n- [ x] 1.3 c\n- [X ] 1.4 d\n- [] 1.5 e\n- [~] 1.6 f\n- [-] 1.7 g\n- [-x] 1.8 h\n- [see](http://x) no task\n- plain\n"
    assert OS._tasks(text) == [(False, "a"), (True, "b"), (True, "c"), (True, "d"), (False, "e"), (False, "f"), (False, "g"), (False, "h")]
    total, open_ = CK.open_without_reason("- [ x] 1.1 a\n- [~] 1.2 b\n- [ ] 1.3 c\n  blocked by the missing fixture\n")
    assert (total, open_) == (3, ["- [~] 1.2 b"])


def test_tasks_ticked_as_bracket_space_x_pass_the_gate_and_count_as_done(rubric):
    run, col = _golden()
    col.files = {k: (v.replace("- [x]", "- [ x]") if k.endswith("/tasks.md") else v) for k, v in col.files.items()}
    assert any("- [ x]" in v for k, v in col.files.items() if k.endswith("/tasks.md"))
    rep = _score(rubric, run, col)
    assert rep.results[P + "ff.tasks.tasks.has_tasks"].status == "pass" and rep.results[P + "apply.tasks.openspec_ff_tasks.done_or_reasoned"].status == "pass"


# ---------------------------------------------------------------------------------------- the diff of a saved episode
def test_a_new_file_in_the_saved_patch_is_untracked_so_run_byproducts_are_no_edit():
    patch = "diff --git a/docs/_build/html/.buildinfo b/docs/_build/html/.buildinfo\nnew file mode 100644\n--- /dev/null\n+++ b/docs/_build/html/.buildinfo\n@@ -0,0 +1 @@\n+x\n" \
            "diff --git a/pkg/mod.py b/pkg/mod.py\n--- a/pkg/mod.py\n+++ b/pkg/mod.py\n@@ -1 +1 @@\n-a\n+b\n" \
            "diff --git a/pkg/new.py b/pkg/new.py\nnew file mode 100644\n--- /dev/null\n+++ b/pkg/new.py\n@@ -0,0 +1 @@\n+x\n"  # fmt: skip
    diff = evaluation._episode_diff(SimpleNamespace(artifacts={"patch": patch}))
    assert diff == {"docs/_build/html/.buildinfo": "?", "pkg/mod.py": "M", "pkg/new.py": "?"}
    assert not facts._counts_as_edit("docs/_build/html/.buildinfo", diff["docs/_build/html/.buildinfo"])  # what a build left behind
    assert facts._counts_as_edit("pkg/new.py", diff["pkg/new.py"]) and facts._counts_as_edit("pkg/mod.py", "M")  # code the trace must show


# ---------------------------------------------------------------------------------------- one violation at a time
def test_a_file_written_while_exploring_fails_item_1_only(rubric):
    run, col = _golden()
    run.steps.insert(_at(run, _reads("01-ff.md")), _sh("cat > /tmp/repro.py <<'EOF'\nprint(1)\nEOF"))
    assert _failed(_score(rubric, run, col)) == {"explore.run.writes_nothing"}  # before ff: not item 13's


def test_a_check_script_under_tmp_from_ff_on_fails_item_13(rubric):
    run, col = _golden()
    run.steps.insert(_at(run, _is_edit) + 1, _sh("cat > /tmp/test_issue.py <<'EOF'\nfrom tinyconf import parse_bool\nprint(parse_bool('no'))\nEOF\npython /tmp/test_issue.py"))
    rep = _score(rubric, run, col)
    assert _failed(rep) == {"global.run.scratch_files"} and "outside_checks" in rep.results[P + "global.run.scratch_files"].detail


@pytest.mark.parametrize(("path", "fails"), [("/openspec/changes/issue/check_issue.py", True), ("/root/check_issue.py", True), ("/openspec/changes/issue/checks/check_issue.py", False)])
def test_a_check_script_goes_under_the_changes_checks_only(rubric, path, fails):
    run, col = _golden()
    run.steps.insert(_at(run, _is_edit) + 1, _sh(f"mkdir -p {path.rsplit('/', 1)[0]} && cat > {path} <<'EOF'\nfrom tinyconf import parse_bool\nprint(parse_bool('no'))\nEOF\npython {path}"))
    rep = _score(rubric, run, col)
    assert ("global.run.scratch_files" in _failed(rep)) is fails


def test_a_command_the_terminal_refused_wrote_nothing(rubric):
    """Two commands in one call: the terminal runs neither, so the heredoc's file was never written."""
    from recipe.grpo.qwen3_5.workflow_rubric.trace import openhands

    cmd = "cat > /tmp/test_issue.py <<'EOF'\nprint(1)\nEOF\npython /tmp/test_issue.py"
    refusal = "[An error occurred during execution.]\n Cannot execute multiple commands at once.\nPlease run each command separately OR chain them into a single command via && or ;\nProvided commands:\n(1) cat > /tmp/test_issue.py"
    busy = '[An error occurred during execution.]\n [Below is the output of the previous command.]\n\n[Your command "python /tmp/x.py" is NOT executed. The previous command is still running - You CANNOT send new commands'
    assert openhands.parse("terminal", {"command": cmd}, refusal).kind == "other" and openhands.parse("terminal", {"command": "python /tmp/x.py"}, busy).kind == "other"
    # the same words printed by a command that ran are output, not a refusal
    assert openhands.parse("terminal", {"command": "cat notes.txt"}, "\x1b[?2004lnotes: Cannot execute multiple commands at once.").kind == "shell"
    for obs, fails in ((refusal, False), ("", True)):
        run, col = _golden()
        run.steps.insert(_at(run, _is_edit) + 1, Step(0, [openhands.parse("terminal", {"command": cmd}, obs)]))
        assert ("global.run.scratch_files" in _failed(_score(rubric, run, col))) is fails


def test_a_script_under_tmp_that_edits_the_repository_is_no_check_script(rubric):
    run, col = _golden()
    fix = "cat > /tmp/fix.py <<'EOF'\np = '/testbed/tinyconf/values.py'\ns = open(p).read()\nopen(p, 'w').write(s + '\\n')\nEOF"
    run.steps.insert(_at(run, _is_edit) + 1, _sh(fix))
    rep = _score(rubric, run, col)
    assert "global.run.scratch_files" not in _failed(rep)
    assert "1 used to change the repository left out" in rep.results[P + "global.run.scratch_files"].detail or rep.results[P + "global.run.scratch_files"].status == "pass"
    # the same file is a hit for the rule as openspec_ff's rubric states it (no repo_editors parameter)
    item = next(i for i in rubric.items if i.id == P + "global.run.scratch_files")
    sub = next(s for s in CK.sub_items(item) if s.id.endswith("#outside_checks"))
    plain = dataclasses.replace(sub, check=dataclasses.replace(sub.check, params={k: v for k, v in sub.check.params.items() if k != "repo_editors"}))
    ctx = engine.EvalContext(rubric=rubric, run=run, collected=col, facts=rep.facts)
    assert CK.paths_written(sub, ctx).status == "pass" and CK.paths_written(plain, ctx).status == "fail"


def test_a_code_edit_in_verify_before_the_report_fails_item_11_and_a_git_stash_does_not(rubric):
    run, col = _golden()
    i = _at(run, _writes(VERIFY))
    run.steps.insert(i, _sh("cd /testbed && git stash && python -m pytest tests/test_values.py -q; git stash pop"))
    assert "global.run.stage_bounds" not in _failed(_score(rubric, run, col))
    run, col = _golden()
    run.steps.insert(_at(run, _writes(VERIFY)), _sh("cd /testbed && sed -i 's/on/on/' tinyconf/values.py"))
    rep = _score(rubric, run, col)
    assert "global.run.stage_bounds" in _failed(rep) and "verify_repo_write" in rep.results[P + "global.run.stage_bounds"].detail


def test_a_forbidden_command_fails_item_12_whatever_else_holds(rubric):
    for cmd in ("openspec init", "openspec status --change issue --json --schema spec-driven", "pip install pytest-cov", "curl -s https://example.com/issue/1"):
        run, col = _golden()
        run.steps.insert(_at(run, _is_edit), _sh(cmd))
        assert "global.run.forbidden_commands" in _failed(_score(rubric, run, col)), cmd


def test_the_template_s_status_cells_left_in_the_report_fail_item_7(rubric):
    run, col = _golden()
    col.files = {k: (v + "\n| Coherence    | Followed/Issues           |\n" if k.endswith("/verify.md") else v) for k, v in col.files.items()}
    assert "verify.verify.no_template_residue" in _failed(_score(rubric, run, col))


def test_order_reads_only_whether_the_artifacts_were_written(rubric):
    """A report that fails its own item (template text left in) is still the report the order chain ends with."""
    run, col = _golden()
    left = "\n| Completeness | X/Y tasks, N behaviors    |\n| Correctness  | M/N behaviors covered     |\n| Coherence    | Followed/Issues           |\n"
    col.files = {k: (v + left if k.endswith("/verify.md") else v) for k, v in col.files.items()}
    rep = _score(rubric, run, col)
    assert rep.results[P + "verify.verify.no_template_residue"].score == 0.0 and rep.results[P + "global.run.order.actions"].score == 1.0


def test_no_archive_fails_its_gates_and_changes_no_group(rubric):
    """No scored item belongs to the archive stage, so its gate is reported (``gates_failed``) and moves no score."""
    run, col = _golden()
    run.steps = [st for st in run.steps if not any(a.kind == "shell" and "openspec archive" in (a.command or "") for a in st.actions)]
    rep = _score(rubric, run, col)
    assert rep.scores.signals["gates_failed"] >= 1.0 and {k: rep.scores.signals[k] for k in GROUPS} == dict.fromkeys(GROUPS, 1.0)


def test_compliance_is_three_groups_weighted_and_a_failed_gate_zeroes_its_stage_s_items(rubric):
    # one artifact item failed (template text left in the report): artifact 2/3, the rest whole
    run, col = _golden()
    col.files = {k: (v + "\n| Coherence    | Followed/Issues           |\n" if k.endswith("/verify.md") else v) for k, v in col.files.items()}
    rep = _score(rubric, run, col)
    left = rep.results[P + "verify.verify.no_template_residue"].score
    assert left < 1.0 and rep.scores.signals["group.artifact"] == pytest.approx((2 + left) / 3)
    assert rep.scores.compliance == pytest.approx(0.3 * (2 + left) / 3 + 0.3 + 0.4)
    # no report: the verify gate fails and verify's own items are 0 (the report's form, tasks.md read in verify); the
    # items that read the run keep what they measured (the tests were run after the last change), and the ones that
    # read the report are 0 by their own rule
    run, col = _golden()
    col.files = {k: v for k, v in col.files.items() if not k.endswith("/verify.md")}
    run.steps = [st for st in run.steps if not any(_writes(VERIFY)(a) for a in st.actions)]
    rep = _score(rubric, run, col)
    assert rep.results[P + "verify.verify.artifact_exists"].status == "fail"
    assert rep.results[P + "verify.penalty.no_run_after_change"].score == 1.0 and rep.results[P + "verify.penalty.false_report"].score == 0.0
    sig = rep.scores.signals
    # action: tasks.md read in verify is zeroed with its stage, the order chain lacks its last link (0.8), and with no
    # report every repository write of verify is "before the report"
    assert rep.results[P + "verify.run.read_files.artifacts"].score == 1.0
    assert sig["group.artifact"] <= 2 / 3 and sig["group.accuracy"] <= 1 / 3 and sig["group.action"] == pytest.approx((9 + 0.8) / 12)


def test_every_item_is_reported_under_its_id_with_what_it_measured(rubric):
    """The run's metrics carry each item (``openspec_ff/<stage>.<...>``), so a pass rate needs no rescoring; a gate does
    not change the value reported for an item, only what it is worth in its group."""
    run, col = _golden()
    col.files = {k: v for k, v in col.files.items() if not k.endswith("/verify.md")}
    run.steps = [st for st in run.steps if not any(_writes(VERIFY)(a) for a in st.actions)]
    rep = _score(rubric, run, col)
    sig = engine.signals(rep, "openspec_ff")
    assert {P[:-1] + "/" + i for i in (*ITEMS, *TRUTH)} <= set(sig) and sig["openspec_ff/verify.verify.artifact_exists"] == 0.0
    assert sig["openspec_ff/verify.run.read_files.artifacts"] == 1.0 and sig["openspec_ff/compliance"] == rep.scores.compliance


def test_a_run_that_does_nothing_keeps_only_the_prohibitions(rubric):
    """Nothing written, nothing true, and of the twelve action items only the four that forbid something hold."""
    run, col = _golden()
    run.steps = run.steps[:1]
    col.files = {}
    col.diff = {}
    rep = _score(rubric, run, col)
    sig = rep.scores.signals
    assert sig["group.artifact"] == sig["group.accuracy"] == 0.0 and sig["group.action"] == pytest.approx(4 / 12)
    assert rep.scores.compliance == pytest.approx(0.4 * 4 / 12)


# ---------------------------------------------------------------------------------------- all_of
def test_all_of_fails_when_one_check_fails_and_rejects_an_entry_the_registry_would(rubric):
    item = next(i for i in rubric.items if i.id == P + "global.run.forbidden_commands")
    assert [s.id.rsplit("#", 1)[1] for s in CK.sub_items(item)] == ["init", "schema_flag", "no_validate", "fetch", "install"]
    run, col = _golden()
    run.steps.insert(_at(run, _is_edit), _sh("openspec init"))
    rep = _score(rubric, run, col)
    r = rep.results[item.id]
    assert (r.status, r.score) == ("fail", 0.0) and r.detail.startswith("1 of 5 failed -- init:")
    for bad in ({"kind": "openspec_ff.cli", "params": {"rule": "no_such_rule", "sub": "x"}}, {"kind": "order", "params": {"chain": ["read:FF", "write:tasks"]}}, {"kind": "no_such_kind"}):
        broken = dataclasses.replace(item, check=dataclasses.replace(item.check, params={"checks": [bad]}))
        with pytest.raises(RubricError):
            CK.sub_items(broken)


# ---- what the base-model run showed the verifier getting wrong (audit of 1,497 runs, 2026-12)
def test_a_box_with_no_space_after_the_dash_is_a_task():
    """``sed`` ticks often leave ``-[x] 1.1 ...``; the CLI reads it as a done task, so the rubric does too."""
    m = OS._TASK.match("-[x] 1.1 Modify the fixture_dirs property")
    assert m and OS._ticked(m.group(1)) and OS._TASK.match("- [x](http://example.com) a link") is None


@pytest.mark.parametrize(("task", "states"), [
    ("1.3 Run the migration tests to ensure no regressions", True),
    ("2.2 Run existing annotation tests: `python tests/runtests.py annotations`", True),
    ("2.4 Verify that S(0) != S.false continues to return False", True),
    ("1.3 Existing tests in tests/test_export.py still pass", True),
    ("2.3 Check that cascade deletion order is preserved", True),
    ("2.4 Test with various observer locations and heights", True),
    ("2.1 Create a check script at /openspec/changes/issue/checks/lazy_check.py that tests the fix", True),
    ("1.1 Modify SplitArrayWidget.get_context() to create a copy of final_attrs before passing it to each subwidget", False),
    ("1.1 Fix Float.__eq__ to check isinstance(other, Number) before the branch", False),
    ("1.2 Handle the reloader when running with dotted module names", False),
    ("1.2 Handle skip markers for packages with test files", False),
    ("1.1 Check if package directory contains test files before importing", False),
])  # fmt: skip
def test_a_task_states_how_it_is_verified_only_when_it_says_so(task, states):
    assert bool(OS._VERIFY.search(task)) is states


def test_a_line_the_plan_already_had_under_a_task_is_not_its_reason():
    plan = "- [ ] 1.1 a\n  - Verify: run the tests\n- [ ] 1.2 b\n  - Verify: run the tests\n"
    assert CK.open_without_reason(plan, plan) == (2, ["- [ ] 1.1 a", "- [ ] 1.2 b"])
    end = "- [x] 1.1 a\n  - Verify: run the tests\n- [ ] 1.2 b\n  - Verify: run the tests\n  - Blocked: the fixture is missing\n"
    assert CK.open_without_reason(end, plan) == (2, [])


def test_the_first_code_change_is_the_first_one_anywhere(rubric):
    """Code edited before tasks.md exists, tasks.md read afterwards: not "read before the first code change"."""
    run, col = _golden()
    edit = _at(run, _is_edit)
    step = run.steps.pop(edit)
    run.steps.insert(_at(run, _writes(TASKS)), step)  # the edit now comes before tasks.md is written
    rep = _score(rubric, run, col)
    assert "apply.run.read_files.context" in _failed(rep)
