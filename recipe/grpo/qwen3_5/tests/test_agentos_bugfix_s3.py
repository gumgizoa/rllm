"""agentos_bugfix_s3: agentos_bugfix without shape-spec and write-spec (workflows/agentos_bugfix_s3/__init__.py).

    pytest recipe/grpo/qwen3_5/tests/test_agentos_bugfix_s3.py

The rubric is derived from agentos_bugfix's (``derive_rubric.py``); the penalty items are agentos_bugfix's code.
"""

from __future__ import annotations

import ast
import pickle
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

RECIPE = Path(__file__).resolve().parents[1]
REPO = RECIPE.parents[2]
sys.path.insert(0, str(REPO))

from recipe.grpo.qwen3_5 import workflows  # noqa: E402

NAME = "agentos_bugfix_s3"
PKG = RECIPE / "workflows" / NAME
SPEC = workflows.WORKFLOWS[NAME]
CUT = ("shape_spec", "write_spec", "shape-spec", "write-spec", "initialization", "requirements")


def _scored(variant):
    from recipe.grpo.qwen3_5.workflow_rubric import engine
    from recipe.grpo.qwen3_5.workflow_rubric import schema as S
    from recipe.grpo.qwen3_5.workflow_rubric.generator import selftest as G
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix_s3 import selftest_golden as golden

    rub = G.with_docs(S.load(PKG / "reward" / "rubric.yaml"), PKG)
    assert G.load_plugins(rub) == []
    run, col = golden.golden(rub, variant=variant)
    rep = engine.evaluate(rub, run, col)
    assert not rep.engine_errors, (variant, rep.errors[:2])
    return rub, run, col, rep


def _diff(*paths):
    return "".join(f"diff --git a/{p} b/{p}\n--- a/{p}\n+++ b/{p}\n@@ -1 +1 @@\n-x\n+y\n" for p in paths)


def _penalty(variant, tmp_path, patch, gold=None):
    """The penalty signals of a golden run whose episode recorded ``patch``, for a task whose reference fix is ``gold``."""
    from recipe.grpo.qwen3_5.workflow_rubric import engine, evaluation
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix.reward import penalty

    rub, run, col, _rep = _scored(variant)
    if gold is not None:
        (tmp_path / "solution").mkdir(exist_ok=True)
        (tmp_path / "solution" / "gold.patch").write_text(gold, encoding="utf-8")
    episode = SimpleNamespace(artifacts={"patch": patch})
    col.inputs = penalty.inputs(SimpleNamespace(id="t", task_dir=str(tmp_path), metadata={}), episode)
    col.diff = evaluation._episode_diff(episode)
    rep = engine.evaluate(rub, run, col)
    assert not rep.engine_errors, rep.errors
    got = penalty.post(rep)
    return got, {k.rsplit(".", 1)[1]: v for k, v in got.items() if k.startswith("global.penalty.plan_files.")}


def test_the_workflow_is_two_commands_and_its_documents_name_no_cut_command():
    docs = {p.relative_to(SPEC.docs_dir).as_posix() for p in SPEC.docs_dir.rglob("*.md")}
    assert docs == {"overview.md", "commands/create-tasks/create-tasks.md", "commands/implement-tasks/implement-tasks.md"}
    text = "".join(p.read_text(encoding="utf-8") for p in (*SPEC.docs_dir.rglob("*.md"), SPEC.instruction_file, SPEC.system_prompt["openhands-sdk"]))
    for word in ("shape-spec", "write-spec", "initialization.md"):
        assert word not in text, word


def test_rubric_is_the_one_derived_from_agentos_bugfix():
    from recipe.grpo.qwen3_5.workflow_rubric.generator import compile as C
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix_s3 import derive_rubric as D

    assert D.main(["--check"]) == 0, "rerun derive_rubric.py"
    assert [p for p in C.check(PKG / "reward" / "rubric.yaml", None) if "lock" not in p] == []  # schema, kinds and params
    rub, report = D.derive()
    assert report["items_without_source"] == []
    assert [st["id"] for st in rub["stages"]] == ["create_tasks", "implement_tasks"]
    assert list(rub["artifacts"]) == ["spec_dir", "verifications_dir", "tasks", "final_verification"]
    assert {s["id"] for s in rub["sources"]} == {"CT", "IT", "CW", "INS", "SP"}
    # nothing of the cut commands is left in what is judged, and nothing carries agentos_bugfix's own name
    judged = str([{k: it[k] for k in ("id", "stage", "target", "check", "gate", "applies_when")} for it in rub["items"]]) + str(rub["stages"]) + str(rub["artifacts"])
    for word in ("shape_spec", "write_spec", "'spec'", "'requirements'", "'initialization'"):
        assert word not in judged, word
    assert "agentos_bugfix" not in judged.replace(NAME, "")
    # every item is agentos_bugfix's: the cut ones gone, three moved to create-tasks, none added
    import yaml

    base = {it["id"].replace("agentos_bugfix", NAME) for it in yaml.safe_load((D.BASE / "reward" / "rubric.yaml").read_text(encoding="utf-8"))["items"]}
    mine = {it["id"] for it in rub["items"]}
    moved = set(report["moved_items"])
    assert mine - moved <= base and len(moved) == len(D.MOVED) == 3 and all(".create_tasks." in m for m in moved)
    assert len(mine) + len(report["dropped_items"]) == len(base)
    order = next(it for it in rub["items"] if it["check"]["kind"] == "order")
    assert order["check"]["params"]["chain"] == ["read:CT", "write:tasks", "read:IT", "first_repo_write", "write:final_verification"]


def test_the_package_takes_only_the_penalty_code_from_agentos_bugfix():
    """The penalty items are agentos_bugfix's code, used as it is (one place for the rule); the package imports nothing
    else of agentos_bugfix, and holds no copy of the penalty modules."""
    taken = set()
    for path in PKG.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom):
                names = [f"{'.' * node.level}{node.module or ''}:{a.name}" for a in node.names]
            elif isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            else:
                continue
            taken |= {(path.name, name) for name in names if "agentos_bugfix" in name.replace(NAME, "")}
    # ... and the derive script the rubric review's steps that go by this workflow's documents (the notes, the evidence lines)
    assert taken == {("checks.py", "...agentos_bugfix.reward:penalty"), ("eval.py", "...agentos_bugfix.reward:penalty"),
                     ("derive_rubric.py", "..agentos_bugfix:review_steps"), ("derive_rubric.py", "..agentos_bugfix.review_steps:Evidence")}
    assert not (PKG / "reward" / "penalty.py").exists() and not (PKG / "reward" / "penalty_tests.py").exists()


def test_golden_run_and_its_variants_score_full_marks():
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix_s3 import selftest_golden as golden

    for variant in (None, *golden.VARIANTS):
        rep = _scored(variant)[3]
        assert rep.scores.compliance >= 0.98, (variant, rep.scores.compliance)


@pytest.mark.parametrize("variant", ["no_existing_run", "tick_failing", "warn_no_attempt", "sed_test_line"])
def test_a_run_that_does_not_do_what_the_documents_say_loses_marks(variant):
    rub, _run, _col, rep = _scored(variant)
    failed = [it.id for it in rub.items if not it.log_only and rep.results[it.id].status == "fail"]
    assert failed and rep.scores.compliance < _scored(None)[3].scores.compliance, (variant, failed)


def test_the_spec_folder_is_create_tasks_to_make():
    """A run that makes no ``verifications/`` folder during create-tasks loses create-tasks' item, not a cut stage's."""
    from recipe.grpo.qwen3_5.workflow_rubric import engine

    rub, run, col, rep = _scored(None)
    item = next(it for it in rub.items if it.id.endswith("create_tasks.verifications_dir.artifact_exists"))
    dated = next(it for it in rub.items if it.id.endswith("create_tasks.spec_dir.path_match.dated"))
    assert rep.results[item.id].status == "pass" and rep.results[dated.id].status == "pass"
    for step in run.steps:
        for a in step.actions:
            if (a.command or "").startswith("mkdir -p") and a.command.split()[2].endswith("/verifications"):
                a.command = "true"
    from recipe.grpo.qwen3_5.workflow_rubric.generator.mutations import simulate
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix_s3 import selftest_golden as golden

    col2 = simulate(run, workdir=golden.WORKDIR, base_sha=golden.BASE_SHA, base_tree=golden.BASE_TREE, artifact_dirs=(golden.SPECS,), base_files={})
    col2.related_tests = col.related_tests
    assert engine.evaluate(rub, run, col2).results[item.id].status == "fail"


def test_signals_carry_this_workflows_name_and_penalty_is_not_the_reward_signal():
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix.reward import penalty
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix_s3.reward.eval import Evaluation

    ev = pickle.loads(pickle.dumps(Evaluation()))  # the policy travels to the Ray actor that scores
    assert ev.inputs is penalty.inputs and ev.post is penalty.post
    assert SPEC.reward_signal == "agentos_bugfix_s3/compliance" and SPEC.penalty_signal == "agentos_bugfix_s3/penalty"
    assert set(SPEC.scorers) == {"openhands-sdk"}
    pen = [it for it in ev.rubric.items if ".penalty." in it.id]
    assert len(pen) == 10 and all(it.log_only and it.check.kind == "agentos_bugfix_s3.penalty" for it in pen)
    assert {it.check.params["rule"] for it in pen} == {*penalty.FILE_RULES, *penalty.TEST_RULES}


def test_penalty_items_of_the_golden_run(tmp_path):
    got, items = _penalty(None, tmp_path, _diff("textkit/slug.py"), gold=_diff("textkit/slug.py"))
    assert items == {"named": 1.0, "named_equals_patch": 1.0, "named_covers_gold": 1.0}
    assert got["penalty"] == got["penalty_solved"] == got["penalty_plan_files"] == got["penalty_tests"] == 1.0
    # the reference fix changes another file than the one named: only the mean an unsolved rollout is paid by loses it
    got, items = _penalty(None, tmp_path, _diff("textkit/slug.py"), gold=_diff("textkit/slug.py", "textkit/wrap.py"))
    assert items == {"named": 1.0, "named_equals_patch": 1.0, "named_covers_gold": 0.0}
    assert got["penalty"] == pytest.approx((2 / 3 + 4) / 5) and got["penalty_solved"] == 1.0  # the mean of five groups


@pytest.mark.parametrize(
    "variant, zero",
    [
        (None, set()),
        ("no_existing_run", {"phase2_run.existing_and_own"}),
        ("tick_failing", {"phase2_fail.edited_after_fail", "phase2_fail.last_result_pass", "phase3_fail.cause_checked"}),
        ("warn_attempts", set()),
        ("warn_six_attempts", {"phase2_fail.edited_after_fail"}),
        ("fix_round", set()),
    ],
)
def test_test_items_of_the_golden_run_and_its_variants(variant, zero):
    """The same verdicts agentos_bugfix's test items give on the same runs from create-tasks on."""
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix.reward import penalty

    got = penalty.post(_scored(variant)[3])
    scores = {k.split(".penalty.", 1)[1]: v for k, v in got.items() if k.startswith("implement_tasks.penalty.")}
    assert set(scores) == set(penalty.TEST_RULES) and {k for k, v in scores.items() if v == 0.0} == zero
    assert got["penalty_tests"] == (7 - len(zero)) / 7


@pytest.mark.parametrize(
    "old, new",
    [
        ("**Status:** Passed", "**Status:** Passed (0 failures)"),
        ("**Status:** All Complete", "**Status:** All Complete (no issues found)"),
        ("**Status:** All Passing", "**Status:** All Passing (no critical failures)"),
    ],
)
def test_a_remark_after_a_status_value_does_not_change_the_status(old, new):
    """S-1 of the expression review: a Status is the template value it begins with. The same report with a remark after
    the value keeps every Status item; without ``leading_value`` (agentos_bugfix's rubric) the remark's words are read."""
    from recipe.grpo.qwen3_5.workflow_rubric import engine

    rub, run, col, rep = _scored(None)
    path = next(p for p in col.files if p.endswith("final-verification.md"))
    assert col.files[path].count(old) == 1
    items = [it for it in rub.items if it.check.kind == NAME + ".report" and it.check.params.get("rule") in ("overall_status", "suite_status", "tasks_status")]
    assert len(items) == 3 and all(it.check.params.get("leading_value") is True for it in items)
    assert all(rep.results[it.id].status == "pass" for it in items)
    col.files[path] = col.files[path].replace(old, new)
    got = engine.evaluate(rub, run, col)
    assert all(got.results[it.id].status == "pass" for it in items), [(it.id, got.results[it.id].detail) for it in items]
    for it in items:  # the reading before the fix: at least one of the three takes the remark for the Status
        it.check.params.pop("leading_value")
    before = engine.evaluate(rub, run, col)
    assert any(before.results[it.id].status == "fail" for it in items)


def test_a_status_that_states_another_value_still_fails():
    """The fix reads the leading value; it does not let a wrong Status through."""
    from recipe.grpo.qwen3_5.workflow_rubric import engine
    from recipe.grpo.qwen3_5.workflows.agentos_v2.reward import checks as V2

    rub, run, col, _rep = _scored("suite_failures")  # two failures: Some Failures, so Passed with Issues
    path = next(p for p in col.files if p.endswith("final-verification.md"))
    item = next(it for it in rub.items if it.id.endswith("_report.overall_status"))
    assert engine.evaluate(rub, run, col).results[item.id].status == "pass"
    col.files[path] = col.files[path].replace("**Status:** Passed with Issues", "**Status:** Passed (with 2 failures noted)", 1)
    assert engine.evaluate(rub, run, col).results[item.id].status == "fail"
    assert V2.status_value("✅ Passed with no issues", V2.TOP_STATUS) == "Passed" and V2.status_value("PASS ✓", V2.TOP_STATUS) is None
    # a line that states two values is not read by its first one: it is judged as before the fix (found in one real run)
    two = "✅ All Passing (Standalone tests), ⚠️ Some Failures (Pytest with fixture)"
    assert V2.status_value(two, V2.SUITE_STATUS) is None and V2._says(two, "Some Failures", V2.SUITE_STATUS, True)
    assert V2.status_value("✅ All Passing (no critical failures)", V2.SUITE_STATUS) == "All Passing"
    assert V2.status_value("✅ All Complete (no issues found)", V2.TASKS_STATUS) == "All Complete"
    assert V2.status_value("✅ Passed (0 failures)", V2.TOP_STATUS) == "Passed" and V2.status_value("✅ Passed (2 tests failed before)", V2.TOP_STATUS) is None


# ---- T12 (2026-11-26): the documents carry no emoji; a run that writes upstream's emoji is read as the same run ---------
_EMOJI = __import__("re").compile("[\u2600-\u27BF\u2B00-\u2BFF\U0001F300-\U0001FAFF\uFE0F]")
OLD_STATUS = {"Passed with Issues": "⚠️ Passed with Issues", "Passed": "✅ Passed", "Failed": "❌ Failed", "All Complete": "✅ All Complete", "Issues Found": "⚠️ Issues Found",
              "All Passing": "✅ All Passing", "Some Failures": "⚠️ Some Failures", "Critical Failures": "❌ Critical Failures"}


def test_the_documents_and_the_rubric_values_carry_no_emoji():
    """The documents the agent reads, and the values and patterns the rubric holds them to. (The system prompt's one
    emoji is in openhands-sdk's own section, which every workflow shares.)"""
    import yaml

    for path in [*sorted(SPEC.docs_dir.rglob("*.md")), SPEC.instruction_file]:
        assert not _EMOJI.search(path.read_text(encoding="utf-8")), path
    impl = (SPEC.docs_dir / "commands" / "implement-tasks" / "implement-tasks.md").read_text(encoding="utf-8")
    assert "**Status:** Passed | Passed with Issues | Failed" in impl and "mark that sub-task's checkbox with `- [!]` instead of ticking it" in impl
    assert "then mark this checkbox with `- [!]` and" in impl and "or with `- [!]` where a test could not be made to pass" in impl
    rub = yaml.safe_load((PKG / "reward" / "rubric.yaml").read_text(encoding="utf-8"))
    enums = [it for it in rub["items"] if it["check"]["kind"] == "field_enum"]
    assert len(enums) == 3 and all(it["check"]["params"].get("lead_mark") is True for it in enums)
    assert not any(_EMOJI.search(str(v)) for it in enums for v in it["check"]["params"]["values"])
    assert not any(_EMOJI.search(q["quote"]) for it in rub["items"] for q in it.get("sources") or [])


@pytest.mark.parametrize("variant", [None, "suite_failures", "warn_task", "warn_attempts", "script_failing"])
def test_a_report_written_with_the_emoji_scores_as_the_same_report_without(variant):
    """Every Status of the report with upstream's emoji in front: no item changes its verdict or its score."""
    from recipe.grpo.qwen3_5.workflow_rubric import engine

    rub, run, col, rep = _scored(variant)
    path = next(p for p in col.files if p.endswith("final-verification.md"))
    lines = col.files[path].split("\n")
    marked = 0
    for n, line in enumerate(lines):
        if line.startswith("**Status:** "):
            value = line.removeprefix("**Status:** ")
            lines[n], marked = "**Status:** " + OLD_STATUS[value], marked + 1
    assert marked == 3
    col.files[path] = "\n".join(lines)
    got = engine.evaluate(rub, run, col)
    assert {i: (r.status, r.score) for i, r in got.results.items()} == {i: (r.status, r.score) for i, r in rep.results.items()}


def test_the_box_mark_and_the_emoji_mark_are_the_same_mark():
    """``- [!]`` (the documents), and ``- [⚠️]`` / ``- [ ] ⚠️`` (the documents before T12), mark a task; ``- [ ]`` does not."""
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix.reward import penalty
    from recipe.grpo.qwen3_5.workflows.agentos_v2.reward import checks as V2

    for box in ("- [!] 2.3 Ensure the tests pass", "- [⚠️] 2.3 Ensure the tests pass", "- [ ] ⚠️ 2.3 Ensure the tests pass"):
        (t,) = V2.task_lines("#### Task Group 2: Tests\n" + box + "\n")
        assert t["warned"] and not t["checked"] and t["id"] == "2.3", box
    (t,) = V2.task_lines("#### Task Group 2: Tests\n- [ ] 2.3 Ensure the tests pass\n")
    assert not t["warned"] and not t["checked"]
    assert penalty._HEAD.match("  - [!] 1.2 Fix slugify in src/slug.py").group(3) == "1.2"
    box_item = next(it for it in __import__("yaml").safe_load((PKG / "reward" / "rubric.yaml").read_text(encoding="utf-8"))["items"] if it["id"].endswith("item_format.checkbox_lines"))
    pattern = __import__("re").compile(box_item["check"]["params"]["pattern"])
    assert pattern.match("  - [!] 2.3 Ensure the tests pass") and pattern.match("  - [⚠️] 2.3 Ensure the tests pass") and not pattern.match("  - [?] 2.3 Ensure")
