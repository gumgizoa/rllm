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
    """What the variant build changes (S7_EDITS), and nothing else: the two workflows' documents are otherwise one text."""
    import difflib

    changed = {}
    for path in sorted(p for p in PKG.rglob("*") if p.is_file() and p.suffix in (".md", ".j2")):
        rel = path.relative_to(PKG).as_posix()
        a = (RECIPE / "workflows" / BASE / rel).read_text(encoding="utf-8").splitlines()
        b = path.read_text(encoding="utf-8").splitlines()
        blocks = [op for op in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if op[0] != "equal"]
        if blocks:
            changed[rel] = len(blocks)
    assert changed == {"docs/commands/create-tasks/create-tasks.md": 3, "docs/commands/implement-tasks/implement-tasks.md": 1, "docs/overview.md": 2, "system-prompt.j2": 1}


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
    # every item is agentos_bugfix_s3's but the three about the files tasks.md names, and none is added
    base = yaml.safe_load((RECIPE / "workflows" / BASE / "reward" / "rubric.yaml").read_text(encoding="utf-8"))
    mine = {it["id"].removeprefix(NAME + ".") for it in disk["items"]}
    theirs = {it["id"].replace(BASE, NAME).removeprefix(NAME + ".") for it in base["items"]}  # ids hold the name twice
    assert theirs - mine == {FILE_ITEMS + r for r in ("named", "named_equals_patch", "named_covers_gold")}
    assert mine - theirs == set() and len(disk["items"]) == len(base["items"]) - 3
    # the kept items are judged by the same check with the same parameters
    by_id = {it["id"].replace(BASE, NAME).removeprefix(NAME + "."): it for it in base["items"]}
    for it in disk["items"]:
        short = it["id"].removeprefix(NAME + ".")
        if short in by_id:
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
    mine, theirs = _scored(variant)[3], _scored(variant, BASE)[3]
    a = {k.removeprefix(NAME + "."): (r.status, r.score) for k, r in mine.results.items() if FILE_ITEMS not in k}
    b = {k.replace(BASE, NAME).removeprefix(NAME + "."): (r.status, r.score) for k, r in theirs.results.items() if FILE_ITEMS not in k}
    assert a == b, (variant, {k: (a[k], b[k]) for k in a if a[k] != b[k]})
    assert mine.scores.compliance == theirs.scores.compliance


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
    assert failed == {
        "create_tasks.tasks.item_format.subtasks",
        "create_tasks.tasks.item_format.checkbox_lines",
        f"create_tasks.tasks.{NAME}_tasks.total",
        f"create_tasks.tasks.{NAME}_tasks.test_first",
        f"implement_tasks.tasks.{NAME}_tasks.ticked",
        f"implement_tasks.final_verification.{NAME}_report.incomplete_listed",
        f"implement_tasks.final_verification.{NAME}_report.tasks_status",
    }
    assert rep.scores.compliance < 0.85 < clean.scores.compliance


def test_signals_and_penalty_items_of_the_evaluation_policy():
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix.reward import penalty
    from recipe.grpo.qwen3_5.workflows.agentos_bugfix_s7.reward.eval import Evaluation

    ev = pickle.loads(pickle.dumps(Evaluation()))  # the policy travels to the Ray actor that scores
    assert ev.inputs is penalty.inputs and ev.post is penalty.post
    pen = [it for it in ev.rubric.items if ".penalty." in it.id]
    assert len(pen) == 7 and all(it.log_only and it.check.kind == f"{NAME}.penalty" for it in pen)
    assert {it.check.params["rule"] for it in pen} == set(penalty.TEST_RULES)  # the test behaviour only; no file item
    got = penalty.post(_scored(None)[3])
    assert got["penalty"] == got["penalty_solved"] == got["penalty_tests"] == 1.0 and "penalty_plan_files" not in got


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


def test_only_the_evidence_and_one_state_differ_from_agentos_bugfix_s3_beyond_names_and_lines():
    mine, base = _items(), _items(BASE)
    for i, it in mine.items():
        b = yaml.safe_load(yaml.safe_dump(base[i]).replace(BASE, NAME))
        diff = {k for k in it if it[k] != b.get(k)} - {"sources", "modality_evidence"}
        assert diff == ({"target"} if i == CT_TASKS else set()), (i, diff)
