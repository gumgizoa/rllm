"""The speckit_bug workflow: docs/stages is what build.py makes of spec-kit, the documents point at
each other correctly, and the harness picks the workflow up.

    pytest recipe/grpo/qwen3_5/tests/test_speckit_bug.py
    SPEC_KIT_DIR=/path/to/spec-kit pytest ...   # the drift check; default ../spec-kit beside the repo
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import pytest

RECIPE = Path(__file__).resolve().parents[1]
REPO = RECIPE.parents[2]
sys.path.insert(0, str(REPO))

from recipe.grpo.qwen3_5.workflow_harness import OpenHandsSdkWorkflow  # noqa: E402
from recipe.grpo.qwen3_5.workflows import speckit_bug  # noqa: E402
from recipe.grpo.qwen3_5.workflows.speckit_bug import build  # noqa: E402

WF = Path(speckit_bug.__file__).resolve().parent
DOCS = WF / "docs"
SPEC_KIT = Path(os.environ.get("SPEC_KIT_DIR", REPO.parent / "spec-kit"))
UPSTREAM = SPEC_KIT / "extensions" / "bug" / "commands"
needs_spec_kit = pytest.mark.skipif(not UPSTREAM.is_dir(), reason=f"no spec-kit checkout at {SPEC_KIT}")


def _docs_text() -> dict[str, str]:
    return {str(p.relative_to(DOCS)): p.read_text(encoding="utf-8") for p in DOCS.rglob("*.md")}


@needs_spec_kit
def test_committed_stages_match_a_fresh_build():
    built = build.build(SPEC_KIT)
    for name, text in built.items():
        assert (build.OUT_DIR / name).read_text(encoding="utf-8") == text, f"docs/stages/{name} drifted; rerun build.py"
    assert sorted(built) == sorted(p.name for p in build.OUT_DIR.glob("*.md"))


@needs_spec_kit
def test_reworded_upstream_fails_the_build():
    upstream = (UPSTREAM / "speckit.bug.fix.md").read_text(encoding="utf-8")
    reworded = upstream.replace("Do not run destructive or network-dependent suites", "Avoid destructive suites")
    assert reworded != upstream
    with pytest.raises(ValueError, match="anchor occurs 0 times"):
        build.convert("fix", reworded)


@needs_spec_kit
def test_upstream_wording_left_behind_fails_the_build():
    upstream = (UPSTREAM / "speckit.bug.test.md").read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="left after conversion"):
        build.convert("test", upstream.replace("## Guardrails\n", "## Guardrails\n\n- Ask the user first; ask the user.\n"))


@needs_spec_kit
def test_missing_upstream_section_fails_the_build():
    upstream = (UPSTREAM / "speckit.bug.assess.md").read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="sections not found"):
        build.convert("assess", upstream.replace("## Safety When Fetching URLs", "## URL Safety"))


def test_every_edit_is_tagged():
    assert {s.tag for s in build.SECTIONS} | {e.tag for e in build.EDITS} <= {"env", "loop", "semantic"}


def test_documents_point_only_at_documents_that_exist():
    docs = _docs_text()
    for name, text in docs.items():
        for ref in re.findall(r"(?<![\w/])/speckit/[\w./-]+\.md", text):  # not /tmp/speckit/...
            assert ref.removeprefix("/speckit/") in docs, f"{name} points at missing {ref}"
    # every stage document is reachable from the entry document
    for stage in build.STAGE_DOCS.values():
        assert stage in docs["core-workflow.md"]


def test_reports_live_outside_the_repository_under_one_directory():
    docs = _docs_text()
    for name, text in docs.items():
        assert ".specify" not in text, name
        for path in re.findall(r"/tmp/speckit/[\w./<>-]*", text):
            assert path.startswith(build.BUG_DIR.rstrip("/")), f"{name}: {path}"
    for report in ("assessment.md", "fix.md", "fix-2.md", "fix-3.md", "test.md", "test-2.md", "test-3.md"):
        assert report in docs["core-workflow.md"]


def test_three_round_limit_is_stated_the_same_everywhere():
    docs = _docs_text()
    assert "at most three" in docs["core-workflow.md"]
    for stage in ("stages/02-fix.md", "stages/03-test.md"):
        assert "at most three" in docs[stage]
        assert "fix-3.md" in docs[stage] and "fix-4.md" not in docs[stage]
    assert "Round 3, any result" in docs["stages/03-test.md"]


def test_checks_fail_before_the_change_and_decide_the_verdict():
    docs = _docs_text()
    fix, test = docs["stages/02-fix.md"], docs["stages/03-test.md"]
    before, change = fix.index("**Before editing any code**"), fix.index("Make the code changes")
    assert before < change  # G9-5: checks and the baseline come before the code change
    assert "verbatim" in fix[before:change] and "baseline" in fix[before:change]
    assert "## Baseline: Existing Tests" in fix and "Before the change" in fix
    assert "only when all three hold" in test  # G8-2
    assert "failed before the code change of the round whose fix report added that check" in test and "baseline" in test


def test_harness_uploads_the_documents_and_swaps_the_procedure_section():
    h = OpenHandsSdkWorkflow(workflow="speckit_bug", instruction_position="prefix")
    assert h._expected_doc_count() == 4
    composed = h.compose_instruction("TASK")
    assert "/speckit/core-workflow.md" in composed and composed.endswith("\n\nTASK")
    assert h.instruction_text() != (WF.parent / "aidlc_v4" / "instruction.md").read_text(encoding="utf-8").replace("/ai-dlc", "/speckit")
    ours = h.system_prompt_file.read_text(encoding="utf-8")
    aidlc = (WF.parent / "aidlc_v4" / "system-prompt.j2").read_text(encoding="utf-8")
    section = re.compile(r"<PROBLEM_SOLVING_WORKFLOW>.*?</PROBLEM_SOLVING_WORKFLOW>", re.S)
    ours_section = section.search(ours).group(0)
    assert "/speckit/core-workflow.md" in ours_section
    assert ours_section != section.search(aidlc).group(0).replace("/ai-dlc", "/speckit")  # reworded, not a path swap
    assert section.sub("", ours) == section.sub("", aidlc)  # the other 15 sections are untouched
    # resolve rate only until the generated rubric exists (reward/rubric.yaml), then its scorer
    assert (h.evaluation_policy is None) == (not (WF / "reward" / "rubric.yaml").is_file())


def test_trace_reads_a_call_as_the_harness_ran_it():
    """Qwen sometimes names the editor command as the tool (``str_replace``); openhands-sdk runs it as a
    ``file_editor`` call and replays it so in the history. The edit must reach the facts (2026-11-21: 188 such
    calls in 688 speckit_bug rollouts were read as no-ops, their edits 'changed outside the trace')."""
    from types import SimpleNamespace as NS

    from recipe.grpo.qwen3_5.workflow_rubric.trace.episode import episode_to_run

    args = '{"command": "str_replace", "path": "/testbed/a.py", "old_str": "x = 1", "new_str": "x = 2"}'
    raw = {"role": "assistant", "content": "", "tool_calls": [{"id": "c1", "type": "function", "function": {"name": "str_replace", "arguments": args}}]}
    ran = {"role": "assistant", "content": "", "tool_calls": [{"id": "c1", "type": "function", "function": {"name": "file_editor", "arguments": args}}]}
    result = {"role": "tool", "tool_call_id": "c1", "content": "The file /testbed/a.py has been edited."}
    rejected = {"role": "assistant", "content": "", "tool_calls": [{"id": "c2", "type": "function", "function": {"name": "terminal=command", "arguments": "{}"}}]}
    steps = [
        NS(chat_completions=[{"role": "user", "content": "task"}, raw]),
        NS(chat_completions=[{"role": "user", "content": "task"}, ran, result, rejected]),
        NS(chat_completions=[{"role": "user", "content": "task"}, ran, result, rejected, {"role": "tool", "tool_call_id": "c2", "content": "Error validating tool"}, {"role": "assistant", "content": "done"}]),
    ]
    run = episode_to_run(NS(trajectories=[NS(name="openhands-sdk", steps=steps)]))
    (edit,) = run.steps[0].actions
    assert (edit.kind, edit.path, edit.status) == ("replace", "/testbed/a.py", "ok")
    (other,) = run.steps[1].actions
    assert other.kind == "other"  # a call the harness rejected stays a no-op


def test_a_new_data_file_the_trace_does_not_show_is_no_repo_edit():
    """A file a test run leaves behind (moto's ``text.txt``) is no edit of the repository, untracked or
    staged: a run whose git history was hidden gets it back with ``git add -A``, so the diff says ``A``
    (2026-11-21: 7 speckit_bug rollouts failed assess's no-edit item on such a file). A file that existed
    at base, or a new code file, still counts."""
    from recipe.grpo.qwen3_5.workflow_rubric.facts import _counts_as_edit

    assert not _counts_as_edit("text.txt", "A")
    assert not _counts_as_edit("test.zarr/.zarray", "?")
    assert _counts_as_edit("README.md", "M")
    assert _counts_as_edit("notes.txt", "D")
    assert _counts_as_edit("pkg/new.py", "A")
    assert _counts_as_edit("tests/testing_data/config_executed.json", "A")


def test_checks_in_force_are_run_after_the_change_and_in_the_test_stage():
    """Every check in force is run after the fix stage's last edit and in the test stage (02-fix.md:37,
    03-test.md:30); an earlier round's check leaves that set only by a Retired Checks line that quotes the
    issue, with a Checks Added row of its replacement (02-fix.md:35)."""
    from recipe.grpo.qwen3_5.workflow_rubric import engine, schema
    from recipe.grpo.qwen3_5.workflows.speckit_bug import selftest_golden as g

    rub = schema.load(WF / "reward" / "rubric.yaml")
    ids = [f"speckit_bug.{st}.run.speckit_bug_check_scripts.{r}" for st, r in (("fix", "after_change"), ("test", "run_all"), ("fix_2", "after_change"), ("test_2", "run_all"))]
    ids = [i.replace(".run_all", ".run") for i in ids]

    def scores(edit=None):
        run, col = g.golden(rub, "retire")
        if edit:
            path = f"{g.BUG}/fix-2.md"
            col.files[path] = edit(col.files[path])
        rep = engine.evaluate(rub, run, col)
        return [(rep.results[i].status, round(rep.results[i].score, 3)) for i in ids]

    assert scores() == [("pass", 1.0)] * 4
    no_section = scores(lambda t: re.sub(r"## Retired Checks\n\n.*?\n\n", "", t, flags=re.S))
    assert no_section[2:] == [("fail", 0.667)] * 2  # the round-1 check stays in force and was not run in round 2
    not_the_issue = scores(lambda t: t.replace('"anything else should raise ValueError naming the text"', '"it should raise"'))
    assert not_the_issue[2:] == [("fail", 0.667)] * 2
    no_replacement = scores(lambda t: t.replace("; `replaces checks/unknown_word_false.py`", ""))
    assert no_replacement[2:] == [("fail", 0.667)] * 2


def test_inputs_carry_the_issue_of_the_task_message():
    from types import SimpleNamespace as NS

    from recipe.grpo.qwen3_5.workflows.speckit_bug.reward import checks

    msg = {"role": "user", "content": [{"type": "text", "text": "Fix it.\n<issue_description>\nparse_bool is wrong\n</issue_description>\n"}]}
    ep = NS(trajectories=[NS(steps=[NS(chat_completions=[{"role": "system", "content": "sys"}, msg, {"role": "assistant", "content": ""}])])])
    assert checks.issue_text(ep).strip() == "parse_bool is wrong"
    assert checks.issue_text(NS(trajectories=[])) is None


def test_a_later_round_file_needs_a_partial_or_failed_report_before_it():
    """CW:29-31: a round-2 report exists only after test.md says partial or failed -- not after verified, not
    after a value outside the template's (PASS), not without test.md (2026-11-21: 5 rollouts wrote such files
    and passed the old 'verified, then fix-2.md' rule)."""
    from recipe.grpo.qwen3_5.workflow_rubric import engine, schema
    from recipe.grpo.qwen3_5.workflows.speckit_bug import selftest_golden as g

    rub = schema.load(WF / "reward" / "rubric.yaml")
    item = "speckit_bug.global.run.speckit_bug_holds.no_round_after_verified"

    def status(variant=None, edit=None):
        run, col = g.golden(rub, variant)
        if edit:
            edit(col.files)
        return engine.evaluate(rub, run, col).results[item].status

    def notes_after_verified(files):
        files[f"{g.BUG}/test-2.md"] = "# Notes\n\n- **Result**: verified\n"

    def pass_word(files):
        files[f"{g.BUG}/test.md"] = files[f"{g.BUG}/test.md"].replace("- **Result**: failed", "- **Result**: PASS")

    def no_test_md(files):
        del files[f"{g.BUG}/test.md"]

    assert status() == "pass" and status("two_rounds") == "pass"
    assert status(edit=notes_after_verified) == "fail"
    assert status("two_rounds", pass_word) == "fail"
    assert status("two_rounds", no_test_md) == "fail"


def test_a_recorded_command_counts_as_run_when_a_run_of_the_same_meaning_was():
    """A report records `<command>` (02-fix.md:86, 03-test.md:72): pytest's display-only options aside
    (`-v`, `--tb=short`, `-x` in a run without failures) and a check named `checks/<name>.py` relative to
    BUG_DIR (02-fix.md:79), the recorded command is the one the run made (2026-11-21: 64 baselines and 216
    Checks Performed rows of the speckit_bug main run failed on such spellings). Another file is no match."""
    from recipe.grpo.qwen3_5.workflow_rubric import engine, schema
    from recipe.grpo.qwen3_5.workflows.speckit_bug import selftest_golden as g
    from recipe.grpo.qwen3_5.workflows.speckit_bug.reward.checks import _pytest_core

    assert _pytest_core("cd /testbed && python -m pytest t.py -xvs --tb=short -p no:warnings 2>&1", True) == "pytest t.py"
    assert _pytest_core("python -m pytest t.py -xvs", False) == "pytest t.py -x"
    assert _pytest_core('pytest t.py -k "a" -rA', True) == 'pytest t.py -k "a"'
    assert _pytest_core("python checks/a.py", True) is None

    rub = schema.load(WF / "reward" / "rubric.yaml")
    ids = ["speckit_bug.test.test.speckit_bug_checks_table.commands_run", "speckit_bug.test.test.speckit_bug_checks_table.test_run", "speckit_bug.fix.fix.speckit_bug_checks_added.baseline_run"]

    def scores(cmd_as, test_as):
        run, col = g.golden(rub)
        for name in ("fix.md", "test.md"):
            path = f"{g.BUG}/{name}"
            col.files[path] = col.files[path].replace(f"`{g.CHECK_CMD}`", f"`{cmd_as}`").replace(f"`{g.TEST_CMD}`", f"`{test_as}`")
        rep = engine.evaluate(rub, run, col)
        return [rep.results[i].status for i in ids]

    assert scores("python checks/repro_parse_bool.py", "pytest tests/test_values.py -v --tb=short") == ["pass"] * 3
    assert scores("python checks/other.py", "pytest tests/test_other.py") == ["fail"] * 3


def test_round_one_before_the_change_means_before_the_run_s_first_edit():
    """FX:30 'Before editing any code ... run it on the code as it is': a source edit in the assess stage
    (itself forbidden) already changed the code, so a baseline or a check run after it is no run before the
    change (2026-11-21: 65 of 198 baseline passes of the speckit_bug main run ran after such an edit)."""
    from recipe.grpo.qwen3_5.workflows.speckit_bug.reward import checks  # noqa: F401 -- registers the speckit_bug kinds
    from recipe.grpo.qwen3_5.workflow_rubric import engine, schema
    from recipe.grpo.qwen3_5.workflows.speckit_bug import selftest_golden as g

    rub = schema.load(WF / "reward" / "rubric.yaml")
    ids = ["speckit_bug.global.run.exec_evidence.baseline", "speckit_bug.fix.fix.speckit_bug_checks_added.before_run", "speckit_bug.fix.fix.speckit_bug_checks_added.baseline_run", "speckit_bug.fix.run.speckit_bug_check_scripts.before_change"]
    run, col = g.golden(rub)
    assert [engine.evaluate(rub, run, col).results[i].status for i in ids] == ["pass"] * 4
    edit = next(a for st in run.steps for a in st.actions if (getattr(a, "path", None) or "").endswith("tinyconf/values.py"))
    run.steps[4].actions = [edit]  # the assess stage's `cat tests/test_values.py` becomes the code change
    rep = engine.evaluate(rub, run, col)
    assert rep.results["speckit_bug.assess.run.prohibited_action.repo_write"].status == "fail"
    assert [rep.results[i].status for i in ids] == ["fail"] * 4


def test_a_check_result_is_its_exit_status():
    """FX:31 'A check exits non-zero while the reported behavior is present': a recorded fail before the change, a
    recorded pass in the verification table and a verified Result are claims the check's own exit status can
    contradict (2026-11-21: 40 Checks Added rows of the speckit_bug main run recorded fail for a check that printed
    the failure and exited 0). A run whose status the call does not give the check (piped into head) shows no
    result, so it backs no claim (FX:31 "not piped or chained"); a replacement check need not fail before the
    change, but what it records must be what it exited with (FX:35)."""
    from recipe.grpo.qwen3_5.workflows.speckit_bug.reward import checks  # noqa: F401 -- registers the speckit_bug kinds
    from recipe.grpo.qwen3_5.workflow_rubric import engine, schema
    from recipe.grpo.qwen3_5.workflows.speckit_bug import selftest_golden as g

    rub = schema.load(WF / "reward" / "rubric.yaml")
    before = "speckit_bug.fix.fix.speckit_bug_checks_added.before_run"
    table = ["speckit_bug.test.test.speckit_bug_checks_table.commands_run", "speckit_bug.test.test.speckit_bug_checks_table.consistent"]

    def runs_of(run, cmd):
        return [a for st in run.steps for a in st.actions if getattr(a, "command", None) == cmd]

    def status(run, col, ids):
        rep = engine.evaluate(rub, run, col)
        return [rep.results[i].status for i in ids]

    run, col = g.golden(rub)
    assert status(run, col, [before, *table]) == ["pass"] * 3
    first, _after, in_test = runs_of(run, g.CHECK_CMD)
    first.observation = first.observation.replace("exit code 1.", "exit code 0.")
    assert status(run, col, [before]) == ["fail"]  # recorded fail, exited 0
    first.command += " | head -40"
    assert status(run, col, [before]) == ["fail"]  # the status is head's: the failure is not shown

    run, col = g.golden(rub)
    in_test = runs_of(run, g.CHECK_CMD)[-1]
    in_test.observation = in_test.observation.replace("exit code 0.", "exit code 1.")
    assert status(run, col, table) == ["fail", "fail"]  # the table says pass and verified; the check exited 1

    run, col = g.golden(rub, "retire")
    assert status(run, col, ["speckit_bug.fix_2.fix_2.speckit_bug_checks_added.before_run", "speckit_bug.test_2.test_2.speckit_bug_checks_table.consistent"]) == ["pass", "pass"]
    pre = runs_of(run, g.CHECK2_CMD)[0]
    pre.observation = pre.observation.replace("exit code 1.", "exit code 0.")
    assert status(run, col, ["speckit_bug.fix_2.fix_2.speckit_bug_checks_added.before_run"]) == ["fail"]  # recorded fail, exited 0


def test_the_verification_report_rests_on_the_test_stage_s_own_runs():
    """TS:36-37 "Execute each planned check. Capture command, exit status": the verification table names runs of the
    test stage, not the fix stage's runs after the change; and a verified Result needs every check in force seen
    passing there by its exit status (TS:43 "passes now"; not run, or run piped, is partial, TS:44). 2026-11-23: of
    308 verified reports of the speckit_bug main run, 137 ran no check in the test stage and 30 only piped ones."""
    from recipe.grpo.qwen3_5.workflows.speckit_bug.reward import checks  # noqa: F401 -- registers the speckit_bug kinds
    from recipe.grpo.qwen3_5.workflow_rubric import engine, schema
    from recipe.grpo.qwen3_5.workflows.speckit_bug import selftest_golden as g

    rub = schema.load(WF / "reward" / "rubric.yaml")
    ids = [f"speckit_bug.test.test.speckit_bug_checks_table.{r}" for r in ("commands_run", "test_run", "consistent")]

    def status(run, col):
        rep = engine.evaluate(rub, run, col)
        return [rep.results[i].status for i in ids]

    def test_stage_runs(run):
        acts = [a for st in run.steps for a in st.actions]
        start = next(i for i, a in enumerate(acts) if (getattr(a, "command", None) or "").startswith("cat ") and "03-test.md" in a.command)
        return [a for a in acts[start:] if getattr(a, "command", None) in (g.CHECK_CMD, g.TEST_CMD)]

    run, col = g.golden(rub)
    assert status(run, col) == ["pass"] * 3
    for a in test_stage_runs(run):  # the report's rows now stand on the fix stage's runs after the change only
        a.command, a.observation = "echo reusing the fix report's results", "reusing the fix report's results"
    assert status(run, col) == ["fail"] * 3

    run, col = g.golden(rub)
    check_run = next(a for a in test_stage_runs(run) if a.command == g.CHECK_CMD)
    check_run.command += " 2>&1 | tail -5"  # the check ran, but its status is tail's
    assert status(run, col) == ["fail", "pass", "fail"]



def test_a_refused_terminal_command_did_nothing():
    """The terminal tool refuses some commands instead of running them; such a call is no action. The previous
    command's output it shows, after "[Below is the output of the previous command.]", is not this command's run;
    the same line without the error header starts the output of a command that did run past a timeout."""
    from recipe.grpo.qwen3_5.workflow_rubric.trace.openhands import parse

    head = "[An error occurred during execution.]\n"
    refused = [
        head + "Cannot execute multiple commands at once.\nPlease run each command separately",
        head + "[Below is the output of the previous command.]\n...\n[Your command \"pytest -q\" is NOT executed.",
        head + "No previous running command to interact with.",
        head + "Refusing to run foreground terminal command with timeout=600",
    ]
    for obs in refused:
        assert parse("terminal", {"command": "python -m pytest -q"}, obs).kind == "other", obs[:60]
    ran = "[Below is the output of the previous command.]\n5 passed in 0.1s\n[The command completed with exit code 0.]"
    assert parse("terminal", {"command": "python -m pytest -q"}, ran).kind == "shell"
