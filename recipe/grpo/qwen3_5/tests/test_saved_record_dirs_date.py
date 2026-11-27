"""A saved episode scored again knows the sandbox's directories and date, or says it does not.

    pytest recipe/grpo/qwen3_5/tests/test_saved_record_dirs_date.py

``episode.artifacts["workflow_outputs"]`` holds files only. A directory the run made and left empty (``verifications/``
when no report was written, a second spec folder) and the day the run began were not in the record, so three
verdicts of a rescore were not the sandbox's (measured 2026-11-27 on 600 agentos_bugfix_s7noplan runs: 36 wrong fails
of ``verifications_dir.artifact_exists``, 8 wrong passes of ``spec_dir.path_match.dated``, 1 of ``spec_folder.single``).
``run_artifacts`` now records both (``workflow_output_dirs``, ``sandbox_date``), ``evaluation.restore_saved`` gives
them to the rescore, and a record made before that answers ``unavailable`` where the verdict hangs on them.
"""

from __future__ import annotations

import dataclasses
import sys
from pathlib import Path
from types import SimpleNamespace

RECIPE = Path(__file__).resolve().parents[1]
REPO = RECIPE.parents[2]
sys.path.insert(0, str(REPO))

from recipe.grpo.qwen3_5 import run_artifacts  # noqa: E402
from recipe.grpo.qwen3_5.workflow_rubric import engine  # noqa: E402
from recipe.grpo.qwen3_5.workflow_rubric.context import Collected  # noqa: E402
from recipe.grpo.qwen3_5.workflow_rubric.evaluation import restore_saved  # noqa: E402

NAME = "agentos_bugfix_s7"
P = NAME + "."
DATED = P + "create_tasks.spec_dir.path_match.dated"
SPEC_DIR = P + "create_tasks.spec_dir.artifact_exists"
VERIF = P + "create_tasks.verifications_dir.artifact_exists"
SINGLE = P + f"global.run.{NAME}_spec_folder.single"
REPORT = P + "implement_tasks.final_verification.artifact_exists"
TASKS = P + "implement_tasks.tasks.artifact_exists"  # the end-of-run file (create-tasks' item reads the stage's end)


def _golden():
    from test_agentos_bugfix_s7 import _scored

    return _scored(None)


def _spec_dir(col) -> str:
    return next(p for p in col.files if p.endswith("/tasks.md")).rsplit("/", 1)[0]


def _rescore(rub, run, col, artifacts, files=None):
    """Score as a saved episode is: the record's files, then whatever else ``artifacts`` holds of the sandbox."""
    saved = dataclasses.replace(col, files=dict(col.files if files is None else files), dirs=set(), today=None, unknown=frozenset())
    restore_saved(saved, SimpleNamespace(artifacts=artifacts))
    rep = engine.evaluate(rub, run, saved)
    assert not rep.engine_errors, rep.errors[:2]
    return saved, rep


def _status(rep, *ids):
    return [rep.results[i].status for i in ids]


def _dirs_of(files) -> list[str]:
    out = set()
    for p in files:
        d = p.rsplit("/", 1)[0]
        while d.count("/") >= 2:
            out.add(d)
            d = d.rsplit("/", 1)[0]
    return sorted(out)


# ---- what the record holds --------------------------------------------------------------------------------------------
def test_parse_reads_the_directories_and_the_date():
    m = "@@RLLM"
    art = run_artifacts.parse(f"{m} base abc\n{m} date 2026-11-26\n{m} dirs\n{m} dir /tmp/agent-os\n{m} dir /tmp/agent-os/specs/2026-11-26-a b/verifications\n")
    assert art["sandbox_date"] == "2026-11-26"
    assert art["workflow_output_dirs"] == ["/tmp/agent-os", "/tmp/agent-os/specs/2026-11-26-a b/verifications"]  # a space in a name is kept
    assert "workflow_output_dirs_truncated" not in art


def test_a_listing_that_ran_and_found_nothing_is_an_empty_list_and_one_that_did_not_run_is_absent():
    assert run_artifacts.parse("@@RLLM base abc\n@@RLLM dirs\n")["workflow_output_dirs"] == []
    old = run_artifacts.parse("@@RLLM base abc\n")
    assert "workflow_output_dirs" not in old and "sandbox_date" not in old
    assert "sandbox_date" not in run_artifacts.parse("@@RLLM date \n@@RLLM date not-a-date\n")


def test_the_directory_listing_is_capped(monkeypatch):
    monkeypatch.setattr(run_artifacts, "MAX_OUTPUT_DIRS", 2)
    art = run_artifacts.parse("@@RLLM dirs\n" + "".join(f"@@RLLM dir /o/d{n}\n" for n in range(3)))
    assert art["workflow_output_dirs"] == ["/o/d0", "/o/d1"] and art["workflow_output_dirs_truncated"] is True


# ---- restore_saved ----------------------------------------------------------------------------------------------------
def test_restore_gives_the_directories_and_the_date_and_names_nothing_unknown():
    c = Collected(files={"/o/a/x.md": "x"})
    restore_saved(c, SimpleNamespace(artifacts={"workflow_output_dirs": ["/o", "/o/a", "/o/empty"], "sandbox_date": "2026-11-26"}))
    assert c.dirs == {"/o", "/o/a", "/o/empty"} and c.today == "2026-11-26" and c.unknown == frozenset()


def test_a_record_without_them_names_both_unknown():
    for episode in (SimpleNamespace(artifacts={"workflow_outputs": {}}), SimpleNamespace(artifacts=None), SimpleNamespace()):
        c = Collected(files={"/o/a/x.md": "x"})
        restore_saved(c, episode)
        assert c.dirs == set() and c.today is None and c.unknown == frozenset({"dirs", "today"})


def test_a_listing_cut_short_is_not_a_listing():
    c = Collected()
    restore_saved(c, SimpleNamespace(artifacts={"workflow_output_dirs": ["/o"], "workflow_output_dirs_truncated": True, "sandbox_date": "2026-11-26"}))
    assert c.dirs == set() and c.unknown == frozenset({"dirs"})


def test_the_live_collection_names_nothing_unknown():
    assert Collected().unknown == frozenset()
    rub, run, col, rep = _golden()
    assert col.unknown == frozenset() and "unavailable" not in _status(rep, DATED, SPEC_DIR, VERIF, SINGLE)


# ---- a record that holds them: the sandbox's verdicts ------------------------------------------------------------------
def test_with_the_listing_and_the_date_the_rescore_gives_the_live_verdicts():
    rub, run, col, live = _golden()
    day = _spec_dir(col).rsplit("/", 1)[1][:10]
    saved, rep = _rescore(rub, run, col, {"workflow_output_dirs": _dirs_of(col.files), "sandbox_date": day})
    assert saved.unknown == frozenset()
    assert {i: r.status for i, r in rep.results.items()} == {i: r.status for i, r in live.results.items()}
    assert _status(rep, DATED, SPEC_DIR, VERIF, SINGLE) == ["pass"] * 4


def test_an_empty_verifications_folder_is_there():
    rub, run, col, _ = _golden()
    spec = _spec_dir(col)
    files = {p: t for p, t in col.files.items() if "/verifications/" not in p}  # the report was never written
    day = spec.rsplit("/", 1)[1][:10]
    _, rep = _rescore(rub, run, col, {"workflow_output_dirs": [*_dirs_of(files), spec + "/verifications"], "sandbox_date": day}, files)
    assert _status(rep, VERIF, REPORT) == ["pass", "fail"]


def test_a_folder_dated_another_day_fails():
    rub, run, col, _ = _golden()
    _, rep = _rescore(rub, run, col, {"workflow_output_dirs": _dirs_of(col.files), "sandbox_date": "2031-05-04"})
    assert _status(rep, DATED) == ["fail"] and "the date is not the run's" in rep.results[DATED].detail


def test_a_second_spec_folder_left_empty_fails_the_single_folder_item():
    rub, run, col, _ = _golden()
    spec = _spec_dir(col)
    day = spec.rsplit("/", 1)[1][:10]
    _, rep = _rescore(rub, run, col, {"workflow_output_dirs": [*_dirs_of(col.files), spec.rsplit("/", 1)[0] + f"/{day}-other"], "sandbox_date": day})
    assert _status(rep, SINGLE) == ["fail"] and "2 spec folders" in rep.results[SINGLE].detail


# ---- a record made before: unavailable, not a verdict the sandbox might not have given --------------------------------
def test_an_old_record_cannot_pass_the_date_or_the_single_folder():
    rub, run, col, _ = _golden()
    saved, rep = _rescore(rub, run, col, {})
    assert saved.unknown == frozenset({"dirs", "today"})
    assert _status(rep, DATED, SINGLE) == ["unavailable", "unavailable"]
    # a folder that holds a file is known to be there
    assert _status(rep, SPEC_DIR, VERIF, TASKS, REPORT) == ["pass"] * 4


def test_an_old_record_without_the_report_cannot_fail_the_verifications_folder():
    rub, run, col, _ = _golden()
    files = {p: t for p, t in col.files.items() if "/verifications/" not in p}
    _, rep = _rescore(rub, run, col, {}, files)
    assert _status(rep, VERIF, REPORT) == ["unavailable", "fail"]  # the file is known absent, the folder is not


def test_an_old_record_with_no_file_at_all_fails_the_files_only():
    rub, run, col, _ = _golden()
    _, rep = _rescore(rub, run, col, {}, {})
    assert _status(rep, TASKS, REPORT) == ["fail", "fail"]
    assert _status(rep, SPEC_DIR, DATED, VERIF, SINGLE) == ["unavailable"] * 4


def test_an_old_record_still_fails_what_the_files_alone_show():
    rub, run, col, _ = _golden()
    spec = _spec_dir(col)
    root = spec.rsplit("/", 1)[0]
    # two folders that each hold a file
    _, rep = _rescore(rub, run, col, {}, {**col.files, f"{root}/2026-11-26-other/tasks.md": "x\n"})
    assert _status(rep, SINGLE) == ["fail"]
    # a name that is not <date>-<kebab-case>, whatever the day
    bad = {p.replace(spec, spec + "_x"): t for p, t in col.files.items()}
    _, rep = _rescore(rub, run, col, {}, bad)
    assert _status(rep, DATED) == ["fail"] and "does not match" in rep.results[DATED].detail


def test_unavailable_items_leave_the_score_instead_of_counting_as_failures():
    rub, run, col, live = _golden()
    _, rep = _rescore(rub, run, col, {})
    assert rep.scores.compliance == live.scores.compliance == 1.0
    assert rep.scores.diagnostics["unavailable"] == live.scores.diagnostics["unavailable"] + 2
