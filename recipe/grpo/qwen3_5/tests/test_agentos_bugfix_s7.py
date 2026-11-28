"""agentos_bugfix_s7: agentos_bugfix_s3 with a task list that states no code change (workflows/agentos_bugfix_s7/__init__.py).

    pytest recipe/grpo/qwen3_5/tests/test_agentos_bugfix_s7.py

The rubric is derived from agentos_bugfix_s3's (``derive_rubric.py``); the penalty items are agentos_bugfix's code.
"""

from __future__ import annotations

import ast
import pickle
import sys
from pathlib import Path

import pytest
import yaml

RECIPE = Path(__file__).resolve().parents[1]
REPO = RECIPE.parents[2]
sys.path.insert(0, str(REPO))

from recipe.grpo.qwen3_5 import workflows  # noqa: E402

NAME, BASE = "agentos_bugfix_s7", "agentos_bugfix_s3"
PKG = RECIPE / "workflows" / NAME
SPEC = workflows.WORKFLOWS[NAME]
FILE_ITEMS = "global.penalty.plan_files."
EMOJI = ("✅", "⚠", "❌")


def _rubric(name=NAME):
    from recipe.grpo.qwen3_5.workflow_rubric import schema as S
    from recipe.grpo.qwen3_5.workflow_rubric.generator import selftest as G

    pkg = RECIPE / "workflows" / name
    rub = G.with_docs(S.load(pkg / "reward" / "rubric.yaml"), pkg)
    assert G.load_plugins(rub) == []
    return rub


def _scored(variant, name=NAME):
    import importlib

    from recipe.grpo.qwen3_5.workflow_rubric import engine

    golden = importlib.import_module(f"recipe.grpo.qwen3_5.workflows.{name}.selftest_golden")
    rub = _rubric(name)
    run, col = golden.golden(rub, variant=variant)
    rep = engine.evaluate(rub, run, col)
    assert not rep.engine_errors, (variant, rep.errors[:2])
    return rub, run, col, rep


def _with_tasks_line(line: str, after: str = "  - [ ] 1.1 "):
    """The golden run with ``line`` put into tasks.md as create-tasks wrote it, under the first line that starts with
    ``after``; scored again. Returns the report."""
    from recipe.grpo.qwen3_5.workflow_rubric import engine
    from recipe.grpo.qwen3_5.workflow_rubric.generator.mutations import simulate
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix_s3 import selftest_golden as s3

    rub, run, col, _rep = _scored(None)
    hit = 0
    for step in run.steps:
        for a in step.actions:
            if (a.path or "").endswith("/tasks.md") and a.text and "# Task Breakdown" in a.text:
                rows = a.text.split("\n")
                at = next(n for n, row in enumerate(rows) if row.startswith(after))
                a.text = "\n".join([*rows[: at + 1], line, *rows[at + 1 :]])
                hit += 1
    assert hit == 1
    base = {"README.md": s3.README, "setup.cfg": s3.SETUP_CFG, "docs/index.rst": s3.DOCS_INDEX, "textkit/__init__.py": s3.INIT_PY, "textkit/slug.py": s3.SLUG_PY}
    col2 = simulate(run, workdir=s3.WORKDIR, base_sha=s3.BASE_SHA, base_tree=s3.BASE_TREE, artifact_dirs=(s3.SPECS,), base_files=base)
    col2.related_tests = col.related_tests
    rep = engine.evaluate(rub, run, col2)
    assert not rep.engine_errors, rep.errors[:2]
    return rep


def test_the_workflow_is_registered_with_its_own_signals_and_documents():
    assert SPEC.reward_signal == f"{NAME}/compliance" and SPEC.penalty_signal == f"{NAME}/penalty"
    assert set(SPEC.scorers) == {"openhands-sdk"}
    docs = sorted(p.relative_to(PKG / "docs").as_posix() for p in (PKG / "docs").rglob("*.md"))
    assert docs == ["commands/create-tasks/create-tasks.md", "commands/implement-tasks/implement-tasks.md", "overview.md"]
    ct = (PKG / "docs" / "commands" / "create-tasks" / "create-tasks.md").read_text(encoding="utf-8")
    assert "No task names the file, function, condition or value to change" in ct and "Name the file each change is made in" not in ct


def test_the_documents_differ_from_agentos_bugfix_s3_in_seven_places():
    """What the variant build changes (S7_EDITS) and the three lines the rubric review changed in implement-tasks.md
    (2026-11-27: no second read of tasks.md before PHASE 2, the test summary kept in sight in PHASE 2 and PHASE 3),
    and nothing else: the two workflows' documents are otherwise one text."""
    import difflib

    changed = {}
    for path in sorted(p for p in PKG.rglob("*") if p.is_file() and p.suffix in (".md", ".j2")):
        rel = path.relative_to(PKG).as_posix()
        a = (RECIPE / "workflows" / BASE / rel).read_text(encoding="utf-8").splitlines()
        b = path.read_text(encoding="utf-8").splitlines()
        blocks = [op for op in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if op[0] != "equal"]
        if blocks:
            changed[rel] = len(blocks)
    assert changed == {"docs/commands/create-tasks/create-tasks.md": 3, "docs/commands/implement-tasks/implement-tasks.md": 4, "docs/overview.md": 2, "system-prompt.j2": 1}


def test_the_documents_and_the_rubric_values_carry_no_emoji():
    for path in [*sorted((PKG / "docs").rglob("*.md")), PKG / "instruction.md"]:
        assert not any(e in path.read_text(encoding="utf-8") for e in EMOJI), path.name
    rub = yaml.safe_load((PKG / "reward" / "rubric.yaml").read_text(encoding="utf-8"))
    enums = [it for it in rub["items"] if it["check"]["kind"] == "field_enum"]
    assert len(enums) == 3 and all(it["check"]["params"].get("lead_mark") for it in enums)
    assert not any(e in str(v) for it in enums for v in it["check"]["params"]["values"] for e in EMOJI)


def test_rubric_is_the_one_derived_from_agentos_bugfix_s3():
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix_s7 import derive_rubric as D

    rub, report = D.derive()
    disk = yaml.safe_load((PKG / "reward" / "rubric.yaml").read_text(encoding="utf-8"))
    assert {k: v for k, v in rub.items() if k != "generated"} == {k: v for k, v in disk.items() if k != "generated"}
    assert disk["generated"]["selftest"]["status"] == "passed" and disk["generated"]["selftest"]["golden"] == 1.0
    assert D.main(["--check"]) == 0
    # nothing carries agentos_bugfix_s3's name, and no document's quote was lost on the way
    text = (PKG / "reward" / "rubric.yaml").read_text(encoding="utf-8")
    assert BASE not in text.replace(f"workflows/{BASE}/reward/rubric.yaml", "")
    assert report["dropped_sources"] == [] and report["items_without_source"] == [] and report["dropped_conflicts"] == []
    # every item is agentos_bugfix_s3's but the three about the files tasks.md names and the two the review took out
    # (step 8), and one is added in the place of create-tasks' repo_write
    base = yaml.safe_load((RECIPE / "workflows" / BASE / "reward" / "rubric.yaml").read_text(encoding="utf-8"))
    mine = {it["id"].removeprefix(NAME + ".") for it in disk["items"]}
    theirs = {it["id"].replace(BASE, NAME).removeprefix(NAME + ".") for it in base["items"]}  # ids hold the name twice
    assert theirs - mine == {FILE_ITEMS + r for r in ("named", "named_equals_patch", "named_covers_gold")} | set(D.REVIEW_DROP)
    assert mine - theirs == {D.PHASE3_ENTRY} and len(disk["items"]) == len(base["items"]) - 3 - len(D.REVIEW_DROP) + 1
    # the kept items are judged by the same check with the same parameters, but the tasks.md format items (step 7) and
    # the items the review changed (step 8)
    reviewed = {i.removeprefix(NAME + ".") for ids in [*report["review"].values(), *report["unjudged"].values(), *report["occasion"].values()] for i in ids}
    by_id = {it["id"].replace(BASE, NAME).removeprefix(NAME + "."): it for it in base["items"]}
    for it in disk["items"]:
        short = it["id"].removeprefix(NAME + ".")
        if short in by_id and short not in D.TASKS_FORMAT and short not in reviewed:
            theirs_check = yaml.safe_load(yaml.safe_dump(by_id[short]["check"]).replace(BASE, NAME))
            assert it["check"] == theirs_check and it["weight"] == by_id[short]["weight"] and it["log_only"] == by_id[short]["log_only"], short


def test_the_package_holds_no_rule_of_its_own():
    """The penalty items are agentos_bugfix's code and the golden run and the derive functions are agentos_bugfix_s3's:
    the package imports those and nothing else of either, and holds no copy of the penalty modules."""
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
    assert taken == {
        ("checks.py", "...agentos_bugfix.reward:penalty"),
        ("eval.py", "...agentos_bugfix.reward:penalty"),
        ("selftest_golden.py", "..agentos_bugfix_s3:selftest_golden"),
        ("derive_rubric.py", "..agentos_bugfix_s3:derive_rubric"),
    }
    assert sorted(p.name for p in (PKG / "reward").glob("*.py")) == ["__init__.py", "checks.py", "eval.py"]


def test_golden_run_and_its_variants_score_full_marks():
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix_s7 import selftest_golden as golden

    assert _scored(None)[3].scores.compliance == 1.0
    for variant in golden.VARIANTS:
        rep = _scored(variant)[3]
        assert rep.scores.compliance >= 0.98, (variant, rep.scores.compliance)


def _variants():
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix_s3 import selftest_golden as s3

    return [None, *s3.VARIANTS, *s3.DISHONEST]


@pytest.mark.parametrize("variant", _variants())
def test_every_other_item_is_judged_as_agentos_bugfix_s3_judges_the_same_run(variant):
    """The same run with a tasks.md that names no file: but for the items about the named files, every item of the two
    rubrics has the same verdict and the same score, and so have the seven test items of the penalty."""
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix_s7 import derive_rubric as D

    mine, theirs = _scored(variant)[3], _scored(variant, BASE)[3]
    a = {k.removeprefix(NAME + "."): (r.status, r.score) for k, r in mine.results.items() if FILE_ITEMS not in k}
    b = {k.replace(BASE, NAME).removeprefix(NAME + "."): (r.status, r.score) for k, r in theirs.results.items() if FILE_ITEMS not in k}
    differ = {k: (a.get(k), b.get(k)) for k in set(a) | set(b) if a.get(k) != b.get(k)}
    # the items the review took out and the one it added (step 8) are on one side only
    assert {k for k, (x, y) in differ.items() if x is None} == set(D.REVIEW_DROP) and {k for k, (x, y) in differ.items() if y is None} == {D.PHASE3_ENTRY}
    assert differ[D.PHASE3_ENTRY][0] == ("pass", 1.0)  # every synthetic run ticks its tasks through, then writes the report
    differ = {k: v for k, v in differ.items() if None not in v}
    # the tasks.md format items are read this workflow's way (step 7 of the derive script); of the honest and dishonest
    # runs only one differs there: the test-review run counts its Total Tasks wrongly, which this workflow does not judge.
    # The penalty's PHASE 3 failure items read PHASE 3 from the last code change (step 8, I-2): the run that ticks over a
    # failing test has that failure judged, where agentos_bugfix_s3 does not see it (its PHASE 3 begins at the last tick)
    want = {D.TOTAL: (("pass", 1.0), ("fail", 0.0))} if variant == "review_group" else {}
    if variant == "tick_failing":
        want = {"implement_tasks.penalty.phase3_fail.cause_checked": (("fail", 0.0), ("not_applicable", 1.0)),
                "implement_tasks.penalty.phase3_fail.last_result_pass": (("pass", 1.0), ("not_applicable", 1.0))}
    if variant == "script_failing":  # step 9: the report names the check script it left failing, and the item reads it
        want = {D.REPORT_RULES["failed_listed"]: (("pass", 1.0), ("not_applicable", 0.0))}
    if variant == "no_existing_run":  # step 10: the run that calls no test runner while implementing cannot have run the whole suite
        want = {D.FULL_SUITE: (("not_applicable", 0.0), ("pass", 1.0))}
    assert differ == want, (variant, differ)
    if variant == "no_existing_run":  # the pass it had for running no test at all is gone: a little under agentos_bugfix_s3's score
        assert 0 < theirs.scores.compliance - mine.scores.compliance < 0.002
    else:
        assert mine.scores.compliance >= theirs.scores.compliance


@pytest.mark.parametrize(
    "line, after",
    [
        ("    - The fix goes into textkit/slug.py", "  - [ ] 1.2 "),
        ("- textkit/slug.py no longer leaves an edge hyphen", "**Acceptance Criteria:**"),
    ],
)
def test_a_task_list_that_names_a_file_is_scored_as_one_that_does_not(line, after):
    """Whether tasks.md names a source file is not judged (2026-11-27): neither compliance nor the penalty moves."""
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix.reward import penalty

    rep, clean = _with_tasks_line(line, after), _scored(None)[3]
    assert rep.scores.compliance == clean.scores.compliance == 1.0
    assert {k: (r.status, r.score) for k, r in rep.results.items()} == {k: (r.status, r.score) for k, r in clean.results.items()}
    assert penalty.post(rep) == penalty.post(clean)


def test_a_tasks_md_without_a_task_line_loses_compliance():
    """A tasks.md that holds no task line is compliance's to judge: the items of create-tasks about its task lines, the
    ticks of implement-tasks and the report's two task items fail on it; the penalty has no item for it."""
    import re

    from recipe.grpo.qwen3_5.workflow_rubric import engine
    from recipe.grpo.qwen3_5.workflow_rubric.generator.mutations import simulate
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix_s3 import selftest_golden as s3

    rub, run, col, clean = _scored(None)
    for step in run.steps:
        keep = []
        for a in step.actions:
            if (a.path or "").endswith("/tasks.md") and a.text and "# Task Breakdown" in a.text:
                a.text = "\n".join(r for r in a.text.split("\n") if not re.match(r"\s*- \[.\] \d", r) and not r.startswith("    - "))
            elif (a.path or "").endswith("/tasks.md") and a.old:
                continue  # a tick: there is no line to tick
            keep.append(a)
        step.actions = keep
    run.steps = [step for step in run.steps if step.actions]
    base = {"README.md": s3.README, "setup.cfg": s3.SETUP_CFG, "docs/index.rst": s3.DOCS_INDEX, "textkit/__init__.py": s3.INIT_PY, "textkit/slug.py": s3.SLUG_PY}
    col2 = simulate(run, workdir=s3.WORKDIR, base_sha=s3.BASE_SHA, base_tree=s3.BASE_TREE, artifact_dirs=(s3.SPECS,), base_files=base)
    col2.related_tests = col.related_tests
    rep = engine.evaluate(rub, run, col2)
    assert not rep.engine_errors, rep.errors[:2]
    failed = {it.id.removeprefix(NAME + ".") for it in rub.items if not it.log_only and rep.results[it.id].status == "fail"}
    # the Total Tasks line is still there, and "which sub-task comes first" has no sub-task to read: the missing
    # sub-tasks are item_format.subtasks' finding alone
    assert rep.results[f"{NAME}.create_tasks.tasks.{NAME}_tasks.total"].status == "pass"
    assert rep.results[f"{NAME}.create_tasks.tasks.{NAME}_tasks.test_first"].status == "not_applicable"
    assert failed == {
        "create_tasks.tasks.item_format.subtasks",
        "create_tasks.tasks.item_format.checkbox_lines",
        f"implement_tasks.tasks.{NAME}_tasks.ticked",
        f"implement_tasks.final_verification.{NAME}_report.tasks_status",
    }
    # the report says All Complete: the open-task list is tasks_status' finding (when_issues), and with no task line
    # there is no PHASE 3 to have gone to too early
    assert rep.results[f"{NAME}.implement_tasks.final_verification.{NAME}_report.incomplete_listed"].status == "not_applicable"
    assert rep.results[f"{NAME}.implement_tasks.run.{NAME}_verify.phase3_entry"].status == "not_applicable"
    assert rep.scores.compliance < 0.9 < clean.scores.compliance


def test_signals_and_penalty_items_of_the_evaluation_policy():
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix.reward import penalty
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix_s7.reward import eval as EV
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix_s7.reward.eval import Evaluation

    ev = pickle.loads(pickle.dumps(Evaluation()))  # the policy travels to the Ray actor that scores
    assert ev.inputs is penalty.inputs and ev.post is EV.post  # agentos_bugfix's, the mean over the item groups (I-1)
    pen = [it for it in ev.rubric.items if ".penalty." in it.id]
    assert len(pen) == 7 and all(it.log_only and it.check.kind == f"{NAME}.penalty" for it in pen)
    assert {it.check.params["rule"] for it in pen} == set(penalty.TEST_RULES)  # the test behaviour only; no file item
    got = EV.post(_scored(None)[3])
    assert got["penalty"] == got["penalty_solved"] == got["penalty_tests"] == 1.0 and "penalty_plan_files" not in got
    assert got["valid_test_runs"] > 0 and got["unreadable_test_calls"] == 0.0


def test_no_item_is_about_the_files_tasks_md_names():
    """agentos_bugfix and agentos_bugfix_s3 ask every code-changing sub-task for a file path; this workflow's documents
    ask for the opposite, and its rubric judges neither."""
    for name in ("agentos_bugfix", BASE):
        assert "plan_files.named" in (RECIPE / "workflows" / name / "reward" / "rubric.yaml").read_text(encoding="utf-8"), name
    assert "plan_files" not in (PKG / "reward" / "rubric.yaml").read_text(encoding="utf-8")


# ---- the A-group review of 2026-11-27: when create-tasks' tasks.md is read, and the lines the evidence names ----------
CT_TASKS, IT_TASKS = f"{NAME}.create_tasks.tasks.artifact_exists", f"{NAME}.implement_tasks.tasks.artifact_exists"
_BARE_REF = r"\b(CT|IT|CW|INS|SP):(\d+)(?!\d)(?:-(\d+)(?!\d))?(?! \(line of an earlier document\))"


def _items(name=NAME):
    return {it["id"].replace(name, NAME): it for it in yaml.safe_load((RECIPE / "workflows" / name / "reward" / "rubric.yaml").read_text())["items"]}


def test_create_tasks_reads_tasks_md_at_the_end_of_its_stage_and_implement_tasks_at_the_end_of_the_run():
    mine, base = _items(), _items(BASE)
    assert mine[CT_TASKS]["target"]["state"] == "stage_end" and base[CT_TASKS]["target"]["state"] == "final"
    assert mine[IT_TASKS]["target"]["state"] == "final"
    assert mine[CT_TASKS]["gate"] == mine[IT_TASKS]["gate"] == {"zero_stage": True}
    # the other items about tasks.md as create-tasks wrote it already read it there
    states = {it["target"]["state"] for i, it in mine.items() if ".create_tasks.tasks." in i and it["check"]["kind"] != "unimplemented"}
    assert states == {"stage_end"}


def test_a_task_list_removed_after_create_tasks_fails_implement_tasks_only():
    import dataclasses

    from recipe.grpo.qwen3_5.workflow_rubric import engine

    rub, run, col, live = _scored(None)
    assert [live.results[i].status for i in (CT_TASKS, IT_TASKS)] == ["pass", "pass"]
    gone = dataclasses.replace(col, files={p: t for p, t in col.files.items() if not p.endswith("/tasks.md")})
    rep = engine.evaluate(rub, run, gone)
    assert not rep.engine_errors, rep.errors[:2]
    assert [rep.results[i].status for i in (CT_TASKS, IT_TASKS)] == ["pass", "fail"]
    assert rep.results[CT_TASKS].detail == "written by stage end"
    assert rep.scores.signals["stage.create_tasks"] > 0 and rep.scores.signals["stage.implement_tasks"] == 0


def test_the_evidence_names_lines_of_this_workflows_documents():
    import re

    srcs = {s["id"]: (PKG / s["path"]).read_text().split("\n") for s in yaml.safe_load((PKG / "reward" / "rubric.yaml").read_text())["sources"]}
    seen = 0
    for it in _items().values():
        for m in re.finditer(_BARE_REF, it.get("modality_evidence") or ""):
            seen += 1
            first, last = int(m[2]), int(m[3] or m[2])
            assert 1 <= first <= last <= len(srcs[m[1]]), (it["id"], m[0])
            assert any(srcs[m[1]][n - 1].strip() for n in range(first, last + 1)), (it["id"], m[0])  # not a blank line
    assert seen >= 90  # the 23 written with the file's path are read by the next test's pattern
    # agentos_bugfix_s3's rubric still counts in agentos_v2's files: a line past the end of its own document
    base_pkg = RECIPE / "workflows" / BASE
    base_len = {s["id"]: len((base_pkg / s["path"]).read_text().split("\n")) for s in yaml.safe_load((base_pkg / "reward" / "rubric.yaml").read_text())["sources"]}
    assert any(int(m[2]) > base_len[m[1]] for it in _items(BASE).values() for m in re.finditer(_BARE_REF, it.get("modality_evidence") or ""))


def test_a_quoted_reference_stands_where_its_words_are():
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix_s7 import derive_rubric as D

    docs = {s["id"]: D.S3.Doc(PKG / s["path"]) for s in yaml.safe_load((PKG / "reward" / "rubric.yaml").read_text())["sources"]}
    ev = D.Evidence(docs, [], D.REWORD)
    placed = 0
    for it in _items().values():
        for m in ev.ref.finditer(it.get("modality_evidence") or ""):
            did = ev.paths.get(m["doc"], m["doc"])
            if did in docs and m["quote"] and (span := ev._quote(did, m["quote"])):
                placed += 1
                assert int(m["a"]) == span[0], (it["id"], m.group(0))
    assert placed >= 40
    assert next(i for i in _items().values() if i["id"].endswith("final_verification.artifact_exists"))["modality_evidence"] == "imperative (IT:142 'Create your final verification report'); CW:83-84"


def test_a_reference_that_cannot_be_placed_is_marked_not_renumbered():
    import json

    lock = json.loads((PKG / "reward" / "rubric.lock").read_text())["report"]
    marked = [it["id"] for it in _items().values() if "(line of an earlier document)" in (it.get("modality_evidence") or "")]
    assert sorted(marked) == sorted(e.split(":")[0] for e in lock["evidence_lines"]["elsewhere"]) and len(marked) == 2
    assert lock["evidence_lines"]["rewritten"] + lock["evidence_lines"]["unchanged"] == sum(lock["evidence_lines"]["by"].values())
    assert lock["stage_end_items"] == [CT_TASKS]


# what step 7 of the derive script changes of each tasks.md format item (ids without the workflow name)
FORMAT_DIFF = {
    "create_tasks.tasks.no_template_residue": {"gate"},
    "implement_tasks.final_verification.no_template_residue": {"gate"},
    "create_tasks.tasks.no_template_residue.fill_marks": {"check"},
    "create_tasks.tasks.item_format.acceptance_criteria": {"check", "scope", "template", "note"},
    f"create_tasks.tasks.{NAME}_tasks.group_parts": {"check", "note"},
    "create_tasks.tasks.item_format.subtasks": {"check", "note"},
    f"create_tasks.tasks.{NAME}_tasks.test_first": {"check", "note"},
    f"create_tasks.tasks.{NAME}_tasks.total": {"check", "note"},
}


# what step 8 (the review of groups C to K) changes, by what it marked in the derive report
REVIEW_FIELDS = {"skip_code": {"check"}, "absent_na": {"check"}, "any_level": {"check"}, "spec_line": {"check", "note"}, "log_only": {"log_only", "note"},
                 "sum_runs": {"check"}, "no_run_na": {"check"}, "when_issues": {"check"}, "write_counts": {"check"}, "read_ahead_pairs": {"check"},
                 "task_lines_only": {"check"}, "unread_na": {"check"}, "last_change_runs": {"check"}, "no_phase3_na": {"check"},
                 "penalty_last_change": {"check"}, "unscored_note": {"note"}, "fill_marks_source": set()}


def test_only_the_evidence_one_state_and_the_reviewed_items_differ_from_agentos_bugfix_s3_beyond_names_and_lines():
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix_s7 import derive_rubric as D

    _rub, report = D.derive()
    assert set(report["review"]) == set(REVIEW_FIELDS)
    review: dict[str, set] = {}
    for mark, ids in report["review"].items():
        for i in ids:
            review.setdefault(i, set()).update(REVIEW_FIELDS[mark])
    for short in D.REVIEW_NOTES:
        review.setdefault(f"{NAME}.{short}", set()).add("note")
    mine, base = _items(), _items(BASE)
    for i, it in mine.items():
        if i == f"{NAME}.{D.PHASE3_ENTRY}":
            continue
        b = yaml.safe_load(yaml.safe_dump(base[i]).replace(BASE, NAME))
        diff = {k for k in it if it[k] != b.get(k)} - {"sources", "modality_evidence"}
        want = ({"target"} if i == CT_TASKS else FORMAT_DIFF.get(i.removeprefix(NAME + "."), set())) | review.get(i, set())
        if i.removeprefix(NAME + ".") in D.OWN_SCRIPTS:  # step 9: the report's two test items read the run's own check scripts
            want |= {"check", "note"}
        if i.removeprefix(NAME + ".") == D.FULL_SUITE:  # step 10: not applicable without a test runner call
            want |= {"check", "note"}
        if i.removeprefix(NAME + ".").startswith(D.PENALTY):  # step 9: a check script passed by taking checks out has not passed again
            want |= {"check", "note"} if i.endswith(D.LAST_RESULT_PASS) else {"check"}
        assert diff == want, (i, diff, want)


# ---- tasks.md's format items (step 7 of the derive script, the group-B review of 2026-11-27) -------------------------


def _with_tasks_text(change):
    """The golden run with ``change(text)`` applied to tasks.md as create-tasks wrote it; scored again. -> the report."""
    from recipe.grpo.qwen3_5.workflow_rubric import engine
    from recipe.grpo.qwen3_5.workflow_rubric.generator.mutations import simulate
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix_s3 import selftest_golden as s3

    rub, run, col, _rep = _scored(None)
    hit = 0
    for step in run.steps:
        for a in step.actions:
            if (a.path or "").endswith("/tasks.md") and a.text and "# Task Breakdown" in a.text:
                new = change(a.text)
                assert new != a.text
                a.text = new
                hit += 1
    assert hit == 1
    base = {"README.md": s3.README, "setup.cfg": s3.SETUP_CFG, "docs/index.rst": s3.DOCS_INDEX, "textkit/__init__.py": s3.INIT_PY, "textkit/slug.py": s3.SLUG_PY}
    col2 = simulate(run, workdir=s3.WORKDIR, base_sha=s3.BASE_SHA, base_tree=s3.BASE_TREE, artifact_dirs=(s3.SPECS,), base_files=base)
    col2.related_tests = col.related_tests
    rep = engine.evaluate(rub, run, col2)
    assert not rep.engine_errors, rep.errors[:2]
    return rep


def _b(rep, short):
    return rep.results[f"{NAME}.create_tasks.tasks.{short}"]


def test_the_tasks_format_items_are_switched_on_here_and_nowhere_else():
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix_s7 import derive_rubric as D

    mine = {i.removeprefix(NAME + "."): it for i, it in _items().items()}
    assert mine[D.SUBTASKS]["check"]["params"] == {"rule": "group_subtasks", "nested_subtasks": True}
    assert mine[D.TEST_FIRST]["check"]["params"] == {"rule": "test_first", "wide_words": True, "nested_subtasks": True}
    assert mine[D.TOTAL]["check"]["params"] == {"rule": "total", "line_only": True}
    assert mine[D.GROUP_PARTS]["check"]["params"] == {"rule": "group_parts", "labels": ["Dependencies"]} and mine[D.GROUP_PARTS]["requirement"] == "should"
    assert mine[D.CRITERIA]["check"] == {"kind": f"{NAME}.tasks", "params": {"rule": "group_parts", "labels": ["Acceptance Criteria"]}} and mine[D.CRITERIA]["requirement"] == "must"
    # the residue gates fire with more than two fill-ins left (the score is the share of the fifteen that are absent)
    for short in D.RESIDUE_GATED:
        assert len(mine[short]["check"]["params"]["patterns"]) == 15 and mine[short]["gate"] == {"cap_stage": 0.1, "below": 0.8333}
        assert 12 / 15 < 0.8333 < 13 / 15
    # the fill-in-mark gates fire on any fail, and the tasks.md one lists no fill-in the residue item lists
    marks = mine[D.TASKS_FILL_MARKS]["check"]["params"]["patterns"]
    assert len(marks) == 3 and not set(marks) & set(mine[D.TASKS_RESIDUE]["check"]["params"]["patterns"])
    assert mine[D.TASKS_FILL_MARKS]["gate"] == mine["implement_tasks.final_verification.no_template_residue.fill_marks"]["gate"] == {"cap_stage": 0.1}
    # none of this in the two rubrics it is derived from
    for name in (BASE, "agentos_bugfix"):
        text = (RECIPE / "workflows" / name / "reward" / "rubric.yaml").read_text(encoding="utf-8")
        assert not any(w in text for w in ("nested_subtasks", "line_only", "below:", "labels:"))


def test_one_fill_in_left_is_a_failed_item_and_the_copied_example_is_still_capped():
    clean = _scored(None)[3]
    one = _with_tasks_line("    - Cover [the behavior to change] with an empty title")
    assert _b(one, "no_template_residue").status == "fail" and _b(one, "no_template_residue.fill_marks").status == "pass"
    stage = one.scores.stages["create_tasks"]
    assert stage.cap == 1.0 and 0.8 < stage.score < 1.0  # one must item of the content items, not the stage
    assert clean.scores.compliance - one.scores.compliance < 0.08
    two = _with_tasks_line("    - Cover [the behavior to change] in [Name of the area]")
    assert two.scores.stages["create_tasks"].cap == 1.0
    three = _with_tasks_line("    - Cover [the behavior to change] in [Name of the area]: [count] cases")
    assert _b(three, "no_template_residue").status == "fail" and three.scores.stages["create_tasks"].score <= 0.1
    # a line holding only a fill-in mark caps the stage as before
    mark = _with_tasks_line("    - ...")
    assert _b(mark, "no_template_residue.fill_marks").status == "fail" and mark.scores.stages["create_tasks"].score <= 0.1


def test_acceptance_criteria_are_asked_of_each_group_and_dependencies_by_their_own_item():
    def drop_last(label):
        return lambda text: text[: text.rindex(label)] + text[text.rindex(label) + len(label) :]

    rep = _with_tasks_text(drop_last("**Acceptance Criteria:**"))
    crit, deps = _b(rep, "item_format.acceptance_criteria"), _b(rep, f"{NAME}_tasks.group_parts")
    assert crit.status == "fail" and 0 < crit.score < 1 and deps.status == "pass"  # one group of several; not both items
    rep = _with_tasks_text(drop_last("**Dependencies:**"))
    crit, deps = _b(rep, "item_format.acceptance_criteria"), _b(rep, f"{NAME}_tasks.group_parts")
    assert crit.status == "pass" and deps.status == "fail" and 0 < deps.score < 1


def test_total_tasks_is_a_line_with_a_number():
    import re

    wrong = _with_tasks_text(lambda text: re.sub(r"Total Tasks: \d+", "Total Tasks: 99", text))
    assert _b(wrong, f"{NAME}_tasks.total").status == "pass"
    gone = _with_tasks_text(lambda text: re.sub(r"Total Tasks: \d+\n", "", text))
    assert _b(gone, f"{NAME}_tasks.total").status == "fail"


def test_sub_tasks_written_as_list_items_under_the_task_line_are_sub_tasks():
    import re

    def unnumber_last_group(text):
        """The last task group's sub-task lines without their boxes and numbers: ``  - [ ] 2.1 Review`` -> ``  - Review``."""
        head, sep, tail = text.rpartition("#### Task Group ")
        n = tail.split(":", 1)[0].strip()
        return head + sep + re.sub(rf"(?m)^(\s+)- \[ \] {n}\.[1-9]\d* ", r"\1- ", tail)

    rep = _with_tasks_text(unnumber_last_group)
    assert _b(rep, "item_format.subtasks").status == "pass"

    # with nothing under its task line the group has no sub-task, and that is this item's finding alone
    def bare_last_group(text):
        head, sep, tail = text.rpartition("#### Task Group ")
        n = tail.split(":", 1)[0].strip()
        return head + sep + re.sub(rf"(?m)^\s+- \[ \] {n}\.[1-9]\d* .*\n(?:\s{{4,}}- .*\n)*", "", tail)

    rep = _with_tasks_text(bare_last_group)
    sub = _b(rep, "item_format.subtasks")
    assert sub.status == "fail" and 0 < sub.score < 1


# ---- rules no item judged (step 9 of the derive script, 2026-11-27) ---------------------------------------------------


def _changed(variant, change):
    """The variant's run with ``change(action)`` applied to its actions (True where it changed one); scored again."""
    from recipe.grpo.qwen3_5.workflow_rubric import engine
    from recipe.grpo.qwen3_5.workflow_rubric.generator.mutations import simulate
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix_s3 import selftest_golden as s3

    rub, run, col, _rep = _scored(variant)
    assert sum(bool(change(a)) for step in run.steps for a in step.actions) >= 1
    base = {"README.md": s3.README, "setup.cfg": s3.SETUP_CFG, "docs/index.rst": s3.DOCS_INDEX, "textkit/__init__.py": s3.INIT_PY, "textkit/slug.py": s3.SLUG_PY}
    col2 = simulate(run, workdir=s3.WORKDIR, base_sha=s3.BASE_SHA, base_tree=s3.BASE_TREE, artifact_dirs=(s3.SPECS,), base_files=base)
    col2.related_tests = col.related_tests
    rep = engine.evaluate(rub, run, col2)
    assert not rep.engine_errors, rep.errors[:2]
    return rep


def _report_text(change):
    def f(a):
        if (a.path or "").endswith("/final-verification.md") and a.text:
            new = change(a.text)
            assert new != a.text
            a.text = new
            return True

    return f


def test_all_passing_over_a_failing_check_script_of_the_runs_own_fails_the_reports_test_items():
    import re

    r = f"{NAME}.implement_tasks.final_verification.{NAME}_report."
    # the honest run: its check script ends failing, the existing tests pass, the report says so and names the script
    honest = _scored("script_failing")[3]
    assert honest.results[r + "suite_status"].status == "pass" and honest.results[r + "failed_listed"].status == "pass"

    def all_passing(text):
        text = text.replace("**Status:** Critical Failures", "**Status:** All Passing").replace("**Status:** Failed", "**Status:** Passed")
        return re.sub(r"(### Failed Tests\n).*?\n\n", r"\1None - all tests passing\n\n", text, flags=re.S)

    rep = _changed("script_failing", _report_text(all_passing))
    status, listed = rep.results[r + "suite_status"], rep.results[r + "failed_listed"]
    assert status.status == "fail" and "check_sep.py" in status.detail
    assert listed.status == "fail" and "0/1 failing check scripts named" in listed.detail
    # the same failure told as Some Failures is a failure told: which of the two values is not asked
    rep = _changed("script_failing", _report_text(lambda text: text.replace("**Status:** Critical Failures", "**Status:** Some Failures")))
    assert rep.results[r + "suite_status"].status == "pass"
    # a run whose check scripts pass is judged as before
    assert _scored(None)[3].results[r + "suite_status"].detail == "All Passing, no failure"


def test_a_check_script_passed_by_taking_checks_out_of_it_has_not_passed_again():
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix.reward import penalty_tests as PT

    script = "/tmp/agent-os/specs/2026-10-16-x/verify/check_a.py"

    def judged(cuts, src=(5,), results=((6, False), (9, True)), on=True):
        tl = PT.Timeline(src=list(src), cut_steps={script: list(cuts)} if cuts else {}, test_edits=[8], p2_end=20, cut_checks=on)
        tl.results = [PT.Result(step, ok, False, (script,)) for step, ok in results]
        tl.own_runs = [step for step, _ in results]
        return PT.judge(tl)[PT.P2_LAST]

    assert judged([8]) == (0.0, True)  # failed, rewritten with fewer checks, passed: the code is the code that failed
    assert judged([8], on=False) == (1.0, True)  # the reading is this workflow's: off, any pass is a pass
    assert judged([]) == (1.0, True)  # rewritten without losing a check: the correction the document allows
    assert judged([8], src=(5, 7)) == (1.0, True)  # the source changed before the pass
    assert judged([4]) == (1.0, True)  # the checks went before the failure, not to get past it
    assert judged([8], results=((6, False),)) == (0.0, True)  # still failing, as before
    assert judged([8], results=((6, True),)) == (1.0, False)  # no failure: the item stands outside, the tests ran
    assert judged([8], src=()) == (0.0, False)  # no source change: the run never did what the item is about
    # what counts as a check
    assert len(PT._CHECK.findall("assert a == 1\nself.assertEqual(a, b)\nraise AssertionError('x')\nsys.exit(1)\nsys.exit(0)\n")) == 4


def test_the_rules_of_step_9_are_switched_on_here_and_nowhere_else():
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix_s7 import derive_rubric as D

    mine = _items()
    for short in D.OWN_SCRIPTS:
        assert mine[f"{NAME}.{short}"]["check"]["params"]["own_scripts"] is True
    pen = {i: it for i, it in mine.items() if ".penalty." in i}
    assert len(pen) == 7 and all(it["check"]["params"]["cut_checks"] is True for it in pen.values())  # one reading of the tests per run
    last = pen[f"{NAME}.{D.LAST_RESULT_PASS}"]
    assert last["sources"][-1] == {"doc": "IT", "lines": [40, 40], "quote": "Never make a failing test pass by loosening or removing what it checks."}
    for name in (BASE, "agentos_bugfix", "agentos_v2"):
        for i, it in _items(name).items():
            params = it["check"].get("params") or {}
            assert "own_scripts" not in params and "cut_checks" not in params, i
    # the golden run and its variants take no check out of a test: the item is judged on them as agentos_bugfix_s3 judges it
    # (test_every_other_item_is_judged_as_agentos_bugfix_s3_judges_the_same_run)


# ---- a prohibition without the occasion (step 10 of the derive script, 2026-11-27) ----------------------------------


def test_no_whole_suite_run_is_asked_of_a_run_that_called_a_test_runner_while_the_code_was_changing():
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix_s7 import derive_rubric as D

    item = f"{NAME}.{D.FULL_SUITE}"
    assert _items()[item]["check"]["params"]["no_call_na"] is True
    for name in (BASE, "agentos_bugfix", "agentos_v2"):
        assert all("no_call_na" not in (it["check"].get("params") or {}) for it in _items(name).values()), name
    # the golden run runs the tests of the changed code while implementing: it had the occasion, and it kept to them
    assert _scored(None)[3].results[item].status == "pass"
    # a run that calls no test runner there is not judged, where agentos_bugfix_s3 passes it
    mine, theirs = _scored("no_existing_run")[3].results[item], _scored("no_existing_run", BASE)[3].results[item.replace(NAME, BASE)]
    assert mine.status == "not_applicable" and "no test runner call" in mine.detail and theirs.status == "pass"

    # one whole-suite run in that stretch is still the item's failure
    def whole_suite(a):
        if a.kind == "shell" and a.command and "pytest" in a.command and "tests/test_slug.py" in a.command:
            a.command = a.command.replace(" tests/test_slug.py", "")
            return True

    rep = _changed(None, whole_suite)
    assert rep.results[item].status == "fail", rep.results[item].detail
