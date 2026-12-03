"""openspec_ff_tasksonly's rubric (``openspec_ff_variants/tasksonly_rubric.py``): four gates, fourteen items, the penalty items.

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
ITEMS = ("explore.run.writes_nothing", "ff.tasks.tasks.verification", "apply.run.read_files.context", "apply.tasks.tasks.verified", "apply.tasks.openspec_ff_tasks.done_or_reasoned",
         "verify.run.read_files.artifacts", "verify.verify.no_template_residue", "global.run.order.actions", "global.run.docs_read", "global.run.procedure_calls", "global.run.stage_bounds",
         "global.run.forbidden_commands", "global.run.test_files", "global.run.scratch_files")  # fmt: skip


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


def test_four_gates_fourteen_items_and_the_penalty_items(rubric):
    gates = [i for i in rubric.items if i.gate]
    assert {i.id[len(P) :] for i in rubric.items if not i.gate and not i.log_only} == set(ITEMS)
    assert all(i.gate == {"zero_stage": True} for i in gates)
    # tasks.md (ff, and explore: what it found reaches the change through the tasks), the code change, verify.md, the archive by the CLI
    assert sorted(i.stage for i in gates) == ["apply", "archive", "archive", "explore", "ff", "verify"]
    assert len([i for i in rubric.items if i.log_only]) == 6
    assert set(rubric.artifacts) == {"change", "tasks", "verify"}
    by_id = {i.id[len(P) :]: i.check.params for i in rubric.items}
    assert by_id["global.run.order.actions"]["chain"] == ["read:FF", "write:tasks", "read:AP", "first_repo_write", "read:VF", "write:verify"]
    assert by_id["apply.run.read_files.context"]["artifacts"] == by_id["verify.run.read_files.artifacts"]["artifacts"] == ["tasks"]
    assert all(i.requirement == "must" for i in rubric.items if not i.log_only)


def test_the_workflow_is_scored_by_its_own_rubric_under_openspec_ff_s_signal_names():
    spec = workflows.WORKFLOWS["openspec_ff_tasksonly"]
    ev = spec.scorers["openhands-sdk"]()
    assert ev.rubric.path == PKG / "reward" / "rubric.yaml" and ev.prefix == "openspec_ff"
    assert (spec.reward_signal, spec.penalty_signal) == ("openspec_ff/compliance", "openspec_ff/penalty")
    # the documents the engine fingerprints are the variant's, each as the rubric recorded it
    import hashlib

    for s in ev.rubric.sources:
        assert hashlib.sha256((PKG / s.path).read_bytes()).hexdigest() == s.sha256, s.id


def test_the_golden_run_and_its_variants_pass_every_item(rubric):
    for v in (None, *SG.VARIANTS):
        run, col = SG.golden(None, variant=v) if v else SG.golden(None)
        rep = _score(rubric, copy.deepcopy(run), col)
        assert _failed(rep) == set(), (v, _failed(rep))
        assert rep.scores.compliance == 1.0 and set(rep.scores.signals) == {"order", "process", "stage.explore", "stage.ff", "stage.apply", "stage.verify", "stage.archive"}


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
    assert _failed(_score(rubric, run, col)) == {"explore.run.writes_nothing"}  # before ff: not item 14's


def test_a_check_script_under_tmp_from_ff_on_fails_item_14(rubric):
    run, col = _golden()
    run.steps.insert(_at(run, _is_edit) + 1, _sh("cat > /tmp/test_issue.py <<'EOF'\nfrom tinyconf import parse_bool\nprint(parse_bool('no'))\nEOF\npython /tmp/test_issue.py"))
    rep = _score(rubric, run, col)
    assert _failed(rep) == {"global.run.scratch_files"} and "outside_checks" in rep.results[P + "global.run.scratch_files"].detail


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


def test_no_archive_zeroes_the_archive_stage_and_nothing_else(rubric):
    run, col = _golden()
    run.steps = [st for st in run.steps if not any(a.kind == "shell" and "openspec archive" in (a.command or "") for a in st.actions)]
    rep = _score(rubric, run, col)
    others = {k: v for k, v in rep.scores.signals.items() if k.startswith("stage.") and k != "stage.archive"}
    assert rep.scores.signals["stage.archive"] == 0.0 and others == dict.fromkeys(("stage.explore", "stage.ff", "stage.apply", "stage.verify"), 1.0)


def test_a_run_that_does_nothing_scores_nothing(rubric):
    run, col = _golden()
    run.steps = run.steps[:1]
    col.files = {}
    col.diff = {}
    rep = _score(rubric, run, col)
    assert rep.scores.compliance == 0.0, rep.scores.signals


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
