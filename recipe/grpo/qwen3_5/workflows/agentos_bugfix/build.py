"""Build ``docs/commands/`` of agentos_bugfix: the agentos_v2 render with the steps a fix does not need cut out.

    python -m recipe.grpo.qwen3_5.workflows.agentos_bugfix.build --upstream /path/to/agent-os-v2.1.1
    python -m recipe.grpo.qwen3_5.workflows.agentos_bugfix.build --upstream ... --check   # exit 1 on drift
    python -m recipe.grpo.qwen3_5.workflows.agentos_bugfix.build --list                   # the cuts

The pipeline is agentos_v2's (``..agentos_v2.build``: tag tree -> its tagged edits on the pre-render sources ->
upstream's ``project-install.sh`` -> the four compiled command files -> standards written out). On top of
agentos_v2's edits each source gets the :data:`CUTS` below, and eight more standards are not installed
(:data:`REMOVED`). ``--upstream`` is the same v2.1.1 checkout agentos_v2 uses.

What is cut (user decisions 2026-11-13, ``CHANGES.md``):

* B1 product context: shape-spec's "Analyze Product Context" step (README / docs index / packaging metadata);
* B2 visuals: the visuals folder, the mandatory ``ls``, visual follow-ups, the visual sections of
  requirements.md and spec.md, every "reference the visuals" line;
* B3 roadmap: the verification's roadmap step and the report's Roadmap section;
* B4 standards: the frontend and backend standards (web UI, REST, database);
* B5 user stories: the spec.md section;
* B6 the empty ``implementation/`` folder;
* B7 the web-application tasks example (database / API / UI groups) -> one group in the same shape plus the
  test-review group;
* B8 follow-up questions: shape-spec's follow-up step and the Follow-up Questions section of requirements.md
  (4-7% of runs wrote one; nobody answers, so there is nothing to follow up on);
* B9 the standards in shape-spec, write-spec and create-tasks: they are coding standards, kept where code is
  written (implement-tasks).

And one rule is changed rather than cut:

* T1 test scope: "run ONLY the tests you've written" (while implementing) and "run the entire tests suite" (final
  verification) both become the tests written plus the existing tests of the changed code. Upstream's two ends
  left the existing tests unrun while the code changed and asked for a run at the end that seldom happened
  (6.8% of evaluation runs, a third of them timing out).
* T3 tasks found while implementing: a task the change needs and tasks.md lacks is added to tasks.md and then
  implemented. "ONLY the tasks assigned to you" stays; tasks.md is the one file a later command may add to.
* T4 the report's overall Status: the template offers three values and upstream never says which holds when. The
  rule is stated after the template: it follows from the two section Statuses.
* T5 a failing test is not ticked over: while implementing, a failure the change causes is fixed before the task
  group's last sub-task is ticked; after at most five attempts it is marked ``- [!]`` instead.
* T6 one fix round after verification: upstream's "DO NOT attempt to fix any failing tests" handed the failures to
  the person reading the report. Here nobody reads it, so a failure the change causes (checked against the
  unchanged code with ``git stash``) sends the run back to PHASE 2 once; every other failure is still only noted.
* T7 the file of each change: create-tasks said "specific and verifiable" and its example's change sub-tasks named
  no file, so 29% of evaluation runs wrote tasks.md without one. Each change sub-task now names, on its task line,
  the path of the file it changes (a constraint, and the example's 1.2 / 1.3 lines).
* T8 what is fixed after a failure while implementing: T5 said "fix the change". A failing test the run wrote can
  itself be wrong, and 81% of the evaluation runs that saw a failure edited a test afterwards, so the line now
  names both: the change, or the test when it is one the run wrote. Existing test lines stay untouched
  (create-tasks), and PHASE 3's return to PHASE 2 still fixes the change only.
* T12 no emoji: the documents carried upstream's emoji in three places -- before each Status value of the report
  template (and of T4's rule), as the mark of a task left failing (T5) and as the mark of a task found not done
  (PHASE 3 Step 1). The Status values are now their words alone, and the mark is the checkbox ``- [!]``. A value or a
  mark is then one thing to write, not a symbol plus words that a run can get half right.
* T2 test-writing standard: its three lines that hold tests back ("write minimal tests", "test only core user
  flows", "defer edge case testing") go. A fix is often about one input's edge behavior, and the test that
  reproduces it is such a test.

And the wording that held for one dataset only is made neutral (G: the ``<issue_description>`` tag and "the
issue" -> the task description in the task message). ``docs/overview.md``, ``instruction.md`` and
``system-prompt.j2`` are hand-written copies of agentos_v2's with the same cuts and wording.

Two names differ from agentos_v2 (2026-11-21, the names three workflows trained together share): the entry document
is ``overview.md`` (agentos_v2's ``core-workflow.md``), and the spec folder's folder of the run's own test scripts is
``verify/`` (agentos_v2's ``checks/``). The command documents get the folder's new name from :data:`RENAME`.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from ..agentos_v2 import build as base

HERE = Path(__file__).resolve().parent
OUT_DIR = HERE / "docs"

COMMANDS = base.COMMANDS
# agentos_v2's sources plus the one standard this workflow edits (T2)
SOURCES = {**base.SOURCES, "std/testing/test-writing": (base.PROFILE + "/standards/testing/test-writing.md",) * 2}
UPSTREAM_COMMIT = base.UPSTREAM_COMMIT

_STD = base.PROFILE + "/standards/"
# B4: not installed, so they drop out of every {{standards/*}} list (agentos_v2 already drops tech-stack, G7-6).
REMOVED = base.REMOVED + tuple(
    _STD + name
    for name in (
        "backend/api.md", "backend/migrations.md", "backend/models.md", "backend/queries.md",
        "frontend/accessibility.md", "frontend/components.md", "frontend/css.md", "frontend/responsive.md",
    )
)

# Wording that must not survive in a shipped command document.
# T12: no emoji is left either (the three the documents carried).
FORBIDDEN = ("checks/", "visual", "Visual", "roadmap", "Roadmap", "User Stories", "issue_description", "/testbed", "README", "implementation/", "✅", "⚠", "❌")

_TASKS_EXAMPLE = """\
### [Area of the change]

#### Task Group 1: [Name of the area]
**Dependencies:** None

- [ ] 1.0 Complete [the change in this area]
  - [ ] 1.1 Write 2-8 focused tests for [the behavior to change]
    - Limit to 2-8 highly focused tests maximum
    - Test only critical behaviors
    - Skip exhaustive coverage of all methods and edge cases
  - [ ] 1.2 [First change to make] in [path of the file to change]
    - [details]
    - Reuse pattern from: [existing code if applicable]
  - [ ] 1.3 [Next change to make] in [path of the file to change]
    - [details]
  - [ ] 1.4 Ensure the tests of this group pass
    - Run the 2-8 tests written in 1.1 and the existing tests of the changed code
    - Do NOT run the entire test suite at this stage

**Acceptance Criteria:**
- The 2-8 tests written in 1.1 and the existing tests of the changed code pass
- [what works once this group is done]

### Testing

#### Task Group 2: Test Review & Gap Analysis
**Dependencies:** Task Group 1

- [ ] 2.0 Review existing tests and fill critical gaps only
  - [ ] 2.1 Review tests from Task Group 1
    - Review the 2-8 tests written in Task 1.1
  - [ ] 2.2 Analyze test coverage gaps for THIS feature only
    - Identify critical user workflows that lack test coverage
    - Focus ONLY on gaps related to this spec's feature requirements
    - Do NOT assess entire application test coverage
    - Prioritize end-to-end workflows over unit test gaps
  - [ ] 2.3 Write up to 10 additional strategic tests maximum
    - Add maximum of 10 new tests to fill identified critical gaps
    - Focus on integration points and end-to-end workflows
    - Do NOT write comprehensive coverage for all scenarios
    - Skip edge cases and performance tests unless business-critical
  - [ ] 2.4 Run feature-specific tests only
    - Run ONLY tests related to this spec's feature (tests from 1.1 and 2.3, and the existing tests of the changed code)
    - Do NOT run the entire application test suite
    - Verify critical workflows pass

**Acceptance Criteria:**
- All feature-specific tests pass
- Critical user workflows for this feature are covered
- No more than 10 additional tests added when filling in testing gaps
- Testing focused exclusively on this spec's feature requirements

## Execution Order

Recommended implementation sequence:
1. [Area of the change] (Task Group 1)
2. Test Review & Gap Analysis (Task Group 2)
"""

# T7: every change sub-task names its file (the example's 1.2 / 1.3 lines carry the path too).
_NAME_THE_FILE = (
    "- **Name the file each change is made in**: every sub-task that changes code names, on its task line, the path in the repository of the file it changes. "
    "A task added while implementing does the same, and is added before that file is edited.\n"
)

# T10: what is adapted is the content of tasks.md's sections, not the sections themselves (the Execution Order is where the
# plan's order is written down, create-tasks' Core Responsibility 2).
_KEEP_SECTIONS = (
    "Whatever you adapt, every tasks.md keeps the example's three sections: `## Overview` with its `Total Tasks:` line, `## Task List`, "
    "and `## Execution Order` (the order in which the task groups are implemented).\n"
)

# T4: which overall Status holds when, stated after the report template (T12: the values without upstream's emoji).
_STATUS_RULE = """

The **Status** at the top of the report follows from the two sections below it:
- `Passed`: Tasks Verification is `All Complete` and Test Suite Results is `All Passing`.
- `Passed with Issues`: a task is marked `- [!]` (Tasks Verification `Issues Found`), or a test fails that is not one you wrote for this change (Test Suite Results `Some Failures`).
- `Failed`: a test you wrote for this change fails (Test Suite Results `Critical Failures`).
"""

# source key -> cuts applied after agentos_v2's edits, in order. ("sub", old, new, note): ``old`` occurs exactly
# once ("all": every occurrence). ("span", start, end, new, note): the text from ``start`` up to (not including)
# ``end`` (``"$"``: the end of the source) -> ``new``.
CUTS: dict[str, tuple[tuple, ...]] = {
    "wf/initialize-spec": (
        ("sub", "Take it from the issue in `<issue_description>`", "Take it from the task description in the task message", "G: dataset-neutral input"),
        ("sub", "4. **Create Create Implementation & Verification Folders**: Setup folder structure for tracking implementation of this spec.",
         "4. **Create Verification Folder**: Set up the folder for this spec's verification report.", "B6: no implementation/ folder"),
        ("sub", "the issue in `<issue_description>` of the task message", "the task description in the task message", "G: dataset-neutral input"),
        ("sub", "mkdir -p $SPEC_PATH/planning/visuals\n", "", "B2: no visuals folder"),
        ("span", "### Step 3: Create Implementation Folder", "### Step 4: Save Raw Idea",
         "### Step 3: Create Verification Folder\n\nCreate the folder `$SPEC_PATH/verifications/`.\n\nLeave this folder empty, for now.\n\n", "B6: only verifications/ is created"),
        ("sub", "Write the issue text from `<issue_description>` to", "Write the task description from the task message to", "G: dataset-neutral input"),
        ("sub", "- Implementation folder should be empty, for now\n", "- Verification folder should be empty, for now\n", "B6"),
    ),
    "wf/research-spec": (
        ("sub", "2. **Analyze Product Context**: Understand product mission, roadmap, and how this feature fits\n", "", "B1: responsibility line"),
        ("sub", "3. **Ask Clarifying Questions**", "2. **Ask Clarifying Questions**", "B1: renumbered"),
        ("sub", "4. **Process Answers**: Analyze responses and any provided visuals", "3. **Process Answers**: Analyze responses", "B1 renumbered; B2"),
        ("sub", "5. **Ask Follow-ups**: Based on answers and visual analysis if needed", "4. **Ask Follow-ups**: Based on answers if needed", "B1 renumbered; B2"),
        ("sub", "6. **Save Requirements**", "5. **Save Requirements**", "B1: renumbered"),
        ("span", "### Step 2: Analyze Product Context", "### Step 3: Generate First Round of Questions", "", "B1: the product-context step"),
        ("sub", "### Step 3: Generate First Round of Questions", "### Step 2: Generate First Round of Questions", "B1: renumbered"),
        ("sub", "reading of the issue and the repository", "reading of the task description and the repository", "G: dataset-neutral input"),
        ("sub", "by looking in the repository yourself (Step 4).", "by looking in the repository yourself (Step 3).", "B1: renumbered"),
        ("sub", "### Step 4: Process Answers and MANDATORY Visual Check", "### Step 3: Process Answers", "B1 renumbered; B2"),
        ("span", "2. **MANDATORY: Check for visual assets regardless of user's response:**", "4. Answer the reusability question by looking in the repository", "", "B2: the mandatory ls and the visual analysis"),
        ("sub", "4. Answer the reusability question by looking in the repository", "2. Answer the reusability question by looking in the repository", "B2: renumbered"),
        ("sub", "### Step 5: Generate Follow-up Questions (if needed)", "### Step 4: Generate Follow-up Questions (if needed)", "B1: renumbered"),
        ("span", "**Visual-triggered follow-ups:**", "**User's Answers-triggered follow-ups:**", "", "B2: visual follow-ups"),
        ("sub", "Based on your answers [and the visual files I found], I have", "Based on your answers, I have", "B2"),
        ("sub", "### Step 6: Save Complete Requirements", "### Step 5: Save Complete Requirements", "B1: renumbered"),
        ("all", "[its basis in the issue or the repository]", "[its basis in the task description or the repository]", "G: dataset-neutral input"),
        ("span", "## Visual Assets", "## Requirements Summary", "", "B2: the Visual Assets section of requirements.md"),
        ("sub", "- **MANDATORY**: Always run bash command to check visuals folder after answering the questions\n", "", "B2"),
        ("sub", "- Visual check is based on actual file(s) found via bash, NOT user statements\n", "", "B2"),
        ("sub", "- Check filenames for low-fidelity indicators and clarify design intent if found\n", "", "B2"),
        ("sub", "- Document all visual findings including fidelity level\n", "", "B2"),
        ("sub", "4. **Ask Follow-ups**: Based on answers if needed\n", "", "B8: responsibility line"),
        ("sub", "5. **Save Requirements**", "4. **Save Requirements**", "B8: renumbered"),
        ("span", "### Step 4: Generate Follow-up Questions (if needed)", "### Step 5: Save Complete Requirements", "", "B8: the follow-up step"),
        ("sub", "### Step 5: Save Complete Requirements", "### Step 4: Save Complete Requirements", "B8: renumbered"),
        ("span", "### Follow-up Questions", "## Requirements Summary", "", "B8: the Follow-up Questions section of requirements.md"),
        ("sub", "- Keep follow-ups minimal (1-3 questions max)\n", "", "B8"),
    ),
    "shape-2": (("span", "{{UNLESS standards_as_claude_code_skills}}", "$", "", "B9: no standards in shape-spec"),),
    "write": (("span", "{{UNLESS standards_as_claude_code_skills}}", "$", "", "B9: no standards in write-spec"),),
    "tasks-2": (("span", "{{UNLESS standards_as_claude_code_skills}}", "$", "", "B9: no standards in create-tasks"),),
    "wf/write-spec": (
        ("sub", "Load and analyze requirements and visual assets thoroughly", "Load and analyze requirements thoroughly", "B2"),
        ("span", "\n# Check for visual assets\n", "```\n\nParse and analyze:", "", "B2: the visuals ls"),
        ("sub", "- Visual mockups or screenshots (if present)\n", "", "B2"),
        ("span", "## User Stories", "## Specific Requirements", "", "B5: the User Stories section of spec.md"),
        ("span", "## Visual Design", "## Existing Code to Leverage", "", "B2: the Visual Design section of spec.md"),
        ("sub", "2. **Reference visual assets** when available\n", "", "B2"),
        ("sub", "3. **Do NOT write actual code** in the spec", "2. **Do NOT write actual code** in the spec", "B2: renumbered"),
        ("sub", "4. **Keep each section short**", "3. **Keep each section short**", "B2: renumbered"),
        ("sub", "5. **Do NOT deviate from the template above**", "4. **Do NOT deviate from the template above**", "B2: renumbered"),
    ),
    "wf/create-tasks-list": (
        ("span", "### Database Layer", "```\n\n**Note**: Adapt this structure", _TASKS_EXAMPLE, "B7: one group in the upstream shape plus the test-review group"),
        ("sub", "  - Each task group (1-3) should write 2-8 focused tests maximum", "  - Each implementation task group should write 2-8 focused tests maximum", "B7: the example has one such group"),
        ("sub", "- **Reference visual assets** if visuals are available\n", "", "B2"),
        ("sub", "  - Test verification should run ONLY the newly written tests, not the entire suite",
         "  - Test verification should run the newly written tests and the existing tests of the changed code, not the entire suite", "T1: test scope"),
        ("sub", "and ends with running ONLY those tests (final sub-task)", "and ends with running those tests and the existing tests of the changed code (final sub-task)", "T1: test scope"),
        ("sub", "- **Create tasks that are specific and verifiable**\n", "- **Create tasks that are specific and verifiable**\n" + _NAME_THE_FILE, "T7: a change task names the file it changes"),
        ("sub", "- More or fewer sub-tasks per group\n", "- More or fewer sub-tasks per group\n\n" + _KEEP_SECTIONS, "T10: tasks.md keeps the example's three sections"),
    ),
    "std/testing/test-writing": (
        ("span", "- **Write Minimal Tests During Development**", "- **Test Behavior, Not Implementation**", "", "T2: the three lines that hold tests back"),
    ),
    "wf/run-all-tests": (
        ("sub", "Run the entire tests suite for the application so that ALL tests run.",
         "Run the tests of the changed code once more: the test modules that cover the files you changed, and the tests you wrote. "
         "Run the entire tests suite as well only if it finishes within a few minutes.", "T1: test scope of the final verification"),
        ("sub", "DO NOT attempt to fix any failing tests.  Just note their failures in your final verification report.",
         "IF a test fails, find out whether your change causes it. A test you wrote for this change: it does. An existing test: run it once without your change, "
         "in one command (`git stash -q && <the test command>; git stash pop -q`); if it fails there as well, your change does not cause it.\n\n"
         "- Your change causes the failure, and the test is not one that asserts the behavior the task asks to change: go back to PHASE 2 once, fix the change, "
         "then carry out PHASE 3 again from Step 1. Go back once only; a failure that is still there afterwards is noted in the report.\n"
         "- Any other failure: DO NOT attempt to fix it.  Just note it in your final verification report.",
         "T6: one return to PHASE 2 for a failure the change causes"),
        ("sub", "Include these counts and the list of failed tests in your final verification report.",
         "Include these counts and the list of failed tests in your final verification report. Keep the summary line of every run in its output: shorten it with `| tail`, not `| head`.",
         "G-1: the same in PHASE 3"),
    ),
    "wf/implement-tasks": (
        ("sub", "1. Analyze the provided spec.md, requirements.md, and visuals (if any)", "1. Analyze the provided spec.md and requirements.md", "B2"),
        ("sub", "one task group per pass of PHASE 2.",
         "one task group per pass of PHASE 2. If, while implementing, you find work the change needs that no task covers (another file to change, a case the tasks miss), "
         "add it to `agent-os/specs/[this-spec]/tasks.md` first, as a new sub-task of the current task group or as a new task group at the end, and implement it as an assigned task. "
         "Add lines only: do not reword or remove the tasks that are there.", "T3: a missing task is added to tasks.md, then implemented"),
        ("sub", "- Running ONLY the tests you've written (if any;", "- Running the tests you've written (each implementation task group writes them first, as its x.1 sub-task;",
         "T1: test scope; T9: every implementation task group writes its tests (create-tasks), so there is no 'if any'"),
        ("sub", "run through that module with the test runner) and ensuring those tests pass.",
         "run through that module with the test runner) and the existing tests of the code you changed, and ensuring they pass. "
         "An existing test that asserts the behavior the task asks to change is expected to fail: leave your change as it is and list that test under Failed Tests in the final "
         "verification report, noting that it is an expected failure (it asserts the behavior the task asks to change).",
         "T1: test scope; an existing test of the old behavior is not a reason to undo the change; A-3: it is listed under Failed Tests as an expected failure"),
        ("sub", "(it asserts the behavior the task asks to change).",
         "(it asserts the behavior the task asks to change).\n"
         "- IF a test fails because of your change, fix the change and run the tests again before you tick the task group's last sub-task. "
         "Make up to five attempts. If it still does not pass, mark that sub-task's checkbox with `- [!]` instead of ticking it, and go on; do not make a sixth attempt.",
         "T5: a failing test is fixed before the tick; `- [!]` after at most five attempts (T12: not an emoji)"),
        ("sub", "- IF a test fails because of your change, fix the change and run the tests again",
         "- IF a test fails because of your change, or because a test you wrote is itself wrong, fix the change or that test and run the tests again",
         "T8: a test the run wrote may be the thing to fix"),
        ("sub", "instead of ticking it, and go on; do not make a sixth attempt.",
         "instead of ticking it, and go on; do not make a sixth attempt. A test you wrote is wrong only when it checks something the task does not ask for: then correct what it checks. "
         "Never make a failing test pass by loosening or removing what it checks.",
         "A-6: correcting a test you wrote keeps what it checks"),
        ("sub", "(it asserts the behavior the task asks to change).\n- IF a test fails",
         "(it asserts the behavior the task asks to change). When you shorten a test run's output, keep its end (`| tail -n 30`, not `| head`): "
         "the summary line with the numbers of passing and failing tests has to be in what you see.\n- IF a test fails",
         "G-1 (rubric review 2026-11-27): a cut summary line left 18% of the saved runs' test calls unreadable"),
        # S-1 (2026-12-02): the two bullets under "Self-verify" had grown to three rules each (T1, T5, T8, T9, T11, A-3, G-1 were
        # appended to them one after another). One rule per bullet; no sentence is reworded and no heading changes.
        ("sub", "and ensuring they pass. An existing test that asserts", "and ensuring they pass.\n- An existing test that asserts", "S-1: one rule per bullet"),
        ("sub", "(it asserts the behavior the task asks to change). When you shorten", "(it asserts the behavior the task asks to change).\n- When you shorten", "S-1"),
        ("sub", "before you tick the task group's last sub-task. Make up to five attempts.", "before you tick the task group's last sub-task.\n- Make up to five attempts.", "S-1"),
        ("sub", "do not make a sixth attempt. A test you wrote is wrong only", "do not make a sixth attempt.\n- A test you wrote is wrong only", "S-1"),
        # S-2 (2026-12-02): step 4 of "Implementation process" said to tick what is implemented, and T5's bullet said the last
        # sub-task is ticked only after the tests pass. Step 4 now names that exception and points at the rule; it adds no rule.
        ("sub", "by updating their checkbox to checked state: `- [x]`",
         "by updating their checkbox to checked state: `- [x]`. The task group's last sub-task, the one that runs the tests, is the exception: "
         "when it is ticked is said under \"Self-verify and test your work by\" below.",
         "S-2: when the last sub-task is ticked is said in one place"),
    ),
    "impl-1": (
        ("sub", "Read `agent-os/specs/[this-spec]/tasks.md` to review the available task groups, then proceed with implementation of all task groups in tasks.md, in order:",
         "Proceed with implementation of all task groups in `agent-os/specs/[this-spec]/tasks.md`, in order:",
         "E-1 (rubric review 2026-11-27): tasks.md is not read again before PHASE 2 -- the run wrote it and read it back in create-tasks"),
    ),
    "impl-2": (
        ("sub", "IF all tasks are now marked as done (with `- [x]`) in", "IF all tasks are now marked as done (with `- [x]`, or with `- [!]` where a test could not be made to pass) in",
         "T5: a `- [!]` task does not hold PHASE 3 back"),
    ),
    "impl-3": (
        ("span", "### Step 2: Update roadmap (if applicable)", "### Step 3: Run entire tests suite", "", "B3: the roadmap step"),
        ("sub", "### Step 3: Run entire tests suite", "### Step 2: Run the tests of the changed code", "B3: renumbered; T1: test scope"),
        ("sub", "### Step 4: Create final verification report", "### Step 3: Create final verification report", "B3: renumbered"),
    ),
    "wf/verify-tasks": (
        ("sub", "then mark this checkbox with ⚠️ and", "then mark this checkbox with `- [!]` and", "T12: the mark of a task found not done is a checkbox, not an emoji"),
    ),
    "wf/verification-report": (
        ("span", "## 2. Roadmap Updates", "## 3. Test Suite Results", "", "B3: the report's Roadmap section"),
        ("sub", "**Status:** ✅ Passed | ⚠️ Passed with Issues | ❌ Failed", "**Status:** Passed | Passed with Issues | Failed", "T12: the Status values without emoji"),
        ("sub", "**Status:** ✅ All Complete | ⚠️ Issues Found", "**Status:** All Complete | Issues Found", "T12"),
        ("sub", "**Status:** ✅ All Passing | ⚠️ Some Failures | ❌ Critical Failures", "**Status:** All Passing | Some Failures | Critical Failures", "T12"),
        ("sub", "## 3. Test Suite Results", "## 2. Test Suite Results", "B3: renumbered"),
        ("sub", "[Any additional context about test results, known issues, or regressions]\n```",
         "[Any additional context about test results, known issues, or regressions]\n```" + _STATUS_RULE.rstrip("\n"), "T4: the overall Status follows from the section Statuses"),
    ),
}


# The spec folder's test-script folder, renamed (``checks/`` -> ``verify/``) in every shipped command document after
# agentos_v2's render: (old, new, how many times the four documents together hold it).
RENAME = (("/tmp/agent-os/specs/[this-spec]/checks/", "/tmp/agent-os/specs/[this-spec]/verify/", 2),)


def _once(key: str, text: str, needle: str) -> int:
    n = text.count(needle)
    if n != 1:
        raise ValueError(f"{key}: anchor occurs {n} times (want 1): {needle[:80]!r}")
    return text.index(needle)


def convert(key: str, upstream: str) -> str:
    """One pre-render source with agentos_v2's edits, then this workflow's cuts."""
    text = base.convert(key, upstream)
    for cut in CUTS.get(key, ()):
        if cut[0] in ("sub", "all"):
            _, old, new, _note = cut
            if cut[0] == "sub":
                _once(key, text, old)
            elif old not in text:
                raise ValueError(f"{key}: anchor not found: {old[:80]!r}")
            text = text.replace(old, new)
        else:
            _, start, end, new, _note = cut
            a = _once(key, text, start)
            b = len(text) if end == "$" else text.index(end, a + len(start))
            text = text[:a] + new + text[b:]
    return text


def finish(name: str, text: str, standards: Path) -> str:
    text = base.finish(name, text, standards)
    for old, new, _n in RENAME:
        text = text.replace(old, new)
    left = [w for w in FORBIDDEN if w in text]
    if left:
        raise ValueError(f"{name}: cut wording left after conversion: {left}")
    return text


def install(upstream: Path, home: Path, project: Path) -> Path:
    """agentos_v2's install with this workflow's sources and removals; returns the project's ``agent-os/`` folder."""
    root = home / "agent-os"
    shutil.copytree(upstream, root, ignore=shutil.ignore_patterns(".git"))
    for key, (src, dest) in SOURCES.items():
        (root / dest).write_text(convert(key, (upstream / src).read_text(encoding="utf-8")), encoding="utf-8")
    for rel in REMOVED:
        (root / rel).unlink()
    cfg = root / "config.yml"
    text = cfg.read_text(encoding="utf-8")
    for old, new in base.CONFIG:
        if text.count(old) != 1:
            raise ValueError(f"config.yml: {old.strip()!r} occurs {text.count(old)} times (want 1)")
        text = text.replace(old, new)
    cfg.write_text(text, encoding="utf-8")
    project.mkdir(parents=True)
    run = subprocess.run(
        ["bash", str(root / "scripts" / "project-install.sh")],
        cwd=project, env={**os.environ, "HOME": str(home)}, stdin=subprocess.DEVNULL, capture_output=True, text=True,
    )
    if run.returncode != 0:
        raise RuntimeError(f"project-install.sh exited {run.returncode}:\n{run.stdout}\n{run.stderr}")
    if "⚠️ This workflow file was not found" in "".join(
        p.read_text(encoding="utf-8") for p in (project / "agent-os" / "commands").rglob("*.md")
    ):
        raise RuntimeError("project-install.sh: a {{workflows/...}} reference did not resolve")
    return project / "agent-os"


def build(upstream: Path) -> dict[str, str]:
    """Output path (relative to ``docs/``) -> text of the four shipped command documents."""
    with tempfile.TemporaryDirectory(prefix="agentos_bugfix-build-") as tmp:
        installed = install(upstream, Path(tmp) / "home", Path(tmp) / "project")
        out = {}
        for cmd in COMMANDS:
            name = f"commands/{cmd}/{cmd}.md"
            out[name] = finish(name, (installed / name).read_text(encoding="utf-8"), installed / "standards")
        for _old, new, n in RENAME:  # the old name is gone (FORBIDDEN); the new one stands where it stood
            got = sum(t.count(new) for t in out.values())
            if got != n:
                raise ValueError(f"RENAME: {new!r} occurs {got} times in the shipped documents (want {n})")
        return out


def drift(built: dict[str, str]) -> list[str]:
    """Shipped documents that differ from ``built``, plus any stray file under ``docs/commands/``."""
    bad = [name for name, text in built.items() if not (OUT_DIR / name).is_file() or (OUT_DIR / name).read_text(encoding="utf-8") != text]
    shipped = {p.relative_to(OUT_DIR).as_posix() for p in (OUT_DIR / "commands").rglob("*") if p.is_file()}
    return bad + sorted(shipped - set(built))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--upstream", type=Path, help="checkout of agent-os at tag v2.1.1")
    ap.add_argument("--check", action="store_true", help="compare a fresh render with the committed docs instead of writing")
    ap.add_argument("--list", action="store_true", help="print the cuts on top of agentos_v2's edits")
    args = ap.parse_args(argv)
    if args.list:
        for key, cuts in CUTS.items():
            for cut in cuts:
                print(f"  {key:<22} {cut[0]:<4} {cut[-1]}")
        print(f"  removed    {', '.join(r.removeprefix(_STD) for r in REMOVED)}: B4 / G7-6")
        return 0
    if args.upstream is None:
        ap.error("--upstream is required")
    built = build(args.upstream)
    if args.check:
        bad = drift(built)
        for name in bad:
            print(f"drift: docs/{name}", file=sys.stderr)
        return 1 if bad else 0
    for name, text in built.items():
        dest = OUT_DIR / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8")
        print(f"wrote {dest.relative_to(HERE)} ({text.count(chr(10))} lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
