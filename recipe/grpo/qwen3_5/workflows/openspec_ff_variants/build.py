"""Builds the openspec_ff workflow variants used to find where the resolve rate drops (2026-11-27).

Each variant is a workflow package next to ``openspec_ff`` (same sandbox: the ``openspec`` CLI, ``/openspec``, the
forked schema, ``setup.sh``), written by this script from ``openspec_ff`` so that every difference is one of the
edits below and nothing else. An anchor that is not found is an error.

    python -m recipe.grpo.qwen3_5.workflows.openspec_ff_variants.build      # rewrites the four packages

``openspec_ff_slim``       the same actions, artifacts and commands; three blocks of text that cannot apply here are
                           removed: the "Project check" paragraphs (the project is always set up), explore's
                           sections written for a conversation with a person, verify's REMOVED / RENAMED checks
                           (``/openspec/specs`` starts empty, so every delta is ADDED). Scored by openspec_ff's rubric.
``openspec_ff_noplan``     slim without ff: explore -> apply -> verify. No proposal, specs, design or tasks, so no
                           ``openspec`` call and no archive; the issue takes the place of the specs in verify.
``openspec_ff_codefirst``  slim with the fix made first: the issue is solved the usual way (the SDK's default
                           procedure section is back in the system prompt), then explore -> ff -> apply -> verify ->
                           archive record and check that change. The stage documents are slim's, unchanged.

``openspec_ff_tasksonly``  slim with ff writing ``tasks.md`` alone: the schema fork keeps the tasks artifact only (no
                           proposal, specs or design; ``openspec new change`` then sets ``skip_specs`` itself and
                           archive passes), the issue takes the place of the specs in verify. Added 2026-11-30.
                           Scored by a rubric of its own, ``reward/rubric.yaml``, written by ``tasksonly_rubric.py``
                           (four gates and thirteen items; added 2026-12-02).

``openspec_ff_baseline``   slim with one sentence of the tasks instruction reworded so that it asks to run the baseline
                           tests first and to record them second (noplan's apply wording). Scored by openspec_ff's rubric.

noplan and codefirst have no compliance scorer (the rubric's order rules do not hold for them): resolve rate only.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from . import tasksonly_rubric

HERE = Path(__file__).resolve().parent
WF = HERE.parent
SRC = WF / "openspec_ff"
SECTION = re.compile(r"<PROBLEM_SOLVING_WORKFLOW>.*?</PROBLEM_SOLVING_WORKFLOW>", re.S)

# openhands-sdk 1.42.1's own section (openhands/sdk/agent/prompts, read out of the agent image).
DEFAULT_SECTION = """<PROBLEM_SOLVING_WORKFLOW>
1. EXPLORATION: Thoroughly explore relevant files and understand the context before proposing solutions
2. ANALYSIS: Consider multiple approaches and select the most promising one
3. TESTING:
   * For bug fixes: Create tests to verify issues before implementing fixes
   * For new features: Consider test-driven development when appropriate
   * Do NOT write tests for documentation changes, README updates, configuration files, or other non-functionality changes
   * Do not use mocks in tests unless strictly necessary and justify their use when they are used. You must always test real code paths in tests, NOT mocks.
   * If the repository lacks testing infrastructure and implementing tests would require extensive setup, consult with the user before investing time in building testing infrastructure
   * If the environment is not set up to run tests, consult with the user first before investing time to install all dependencies
4. IMPLEMENTATION:
   * Make focused, minimal changes to address the problem
   * Always modify existing files directly rather than creating new versions with different suffixes
   * If you create temporary files for testing, delete them after confirming your solution works
5. VERIFICATION: If the environment is set up to run tests, test your implementation thoroughly, including edge cases. If the environment is not set up to run tests, consult with the user first before investing time to run tests.
</PROBLEM_SOLVING_WORKFLOW>"""


def cut(text: str, start: str, end: str, *, keep_end: bool = True, count: int = 1) -> str:
    """``text`` without what lies from ``start`` up to ``end`` (``end`` itself stays when ``keep_end``)."""
    assert text.count(start) == count, f"{start[:50]!r}: {text.count(start)} != {count}"
    for _ in range(count):
        i = text.index(start)
        j = text.index(end, i + len(start))
        text = text[:i] + text[j if keep_end else j + len(end):]
    return text


def swap(text: str, old: str, new: str, count: int = 1) -> str:
    assert text.count(old) == count, f"{old[:60]!r}: {text.count(old)} != {count}"
    return text.replace(old, new)


# ------------------------------------------------------------------------------------------------ slim

def slim_stage(name: str, text: str) -> str:
    # 1. The "Project check" paragraphs: what to do when the project has no OpenSpec root. setup.sh makes the root
    #    before the agent starts and stops the rollout when it cannot, and nobody is there to ask.
    text = cut(text, "**Project check:**", "do not let a command create it.\n\n", keep_end=False)
    if name == "00-explore.md":
        # 2. Sections addressed to a conversation with a person: the stance, the menu of things one might do with
        #    the ASCII-diagram guidance, the list of things one need not do, the example dialogue.
        text = cut(text, "## The Stance\n", "## Planning a Change\n")
        text = cut(text, "## What You Might Do\n", "## OpenSpec Awareness\n")
        text = cut(text, "## What You Don't Have To Do\n", "## Ending Discovery\n")
    if name == "03-verify.md":
        # 3. Checks for REMOVED and RENAMED requirements. /openspec/specs starts empty and the project config has
        #    every delta written as ADDED, so there is never a requirement to remove or rename.
        text = cut(text, "     - For each REMOVED requirement,", "\n6. **Verify Correctness**")
        text = cut(text, "   If the delta specs are readable and contain at least one REMOVED or RENAMED requirement but no ADDED",
                   "   **Requirement Implementation Mapping**:")
        text = cut(text, "   - Skip scenarios under a REMOVED requirement;", "\n7. **Verify Coherence**")
        text = cut(text, "      - Removed requirements still implemented\n", "      - A test or check script that failed")
    return text


def build_slim() -> Path:
    out = WF / "openspec_ff_slim"
    _fresh(out)
    shutil.copy(SRC / "docs" / "core-workflow.md", out / "docs" / "core-workflow.md")
    for p in sorted((SRC / "docs" / "stages").glob("*.md")):
        (out / "docs" / "stages" / p.name).write_text(slim_stage(p.name, p.read_text(encoding="utf-8")), encoding="utf-8")
    shutil.copy(SRC / "instruction.md", out / "instruction.md")
    shutil.copy(SRC / "system-prompt.j2", out / "system-prompt.j2")
    _init(out, "openspec_ff_slim", scorer=True)
    return out


# ---------------------------------------------------------------------------------------------- noplan

NOPLAN_CORE = """# The Workflow in One Session

In this session the path is

```
explore ──► apply ──► verify
```

No one types these actions: you take every one yourself, in this order, within this one session, and
explore always comes first. No planning artifact (proposal, specs, design, tasks) is written: the code
is changed directly from what explore found. This document (`/opsx/core-workflow.md`) and the
stage documents beside it live in `/opsx`, a top-level directory of the filesystem; the repository you
change is `/testbed`, a different place.

## Actions

| Action | Open this first | Starts from | Leaves |
|--------|-----------------|-------------|--------|
| explore | `/opsx/stages/00-explore.md` | the issue | no file: only the "What We Figured Out" summary, in a message no later than the turn that opens the apply document |
| apply | `/opsx/stages/02-apply.md` | explore's summary | the code change |
| verify | `/opsx/stages/03-verify.md` | the code change, then your own review | `verify.md` |

Each stage document says where to go next.

## Fixed Names

- The working folder is `/openspec/changes/issue/`, outside the repository. apply creates it.
- From the apply action on, scripts you write to reproduce or check behavior go in
  `/openspec/changes/issue/checks/`. Explore writes none.

## The Input

The input to explore, and after it to apply, is the issue, the text between `<issue_description>` and
`</issue_description>` in the task message. It says what to build or what to fix. Work from that text,
the repository and the installed environment only: do not open links found in the issue, do not search
for anything online, and do not install packages.

## No One Will Answer

Nobody reads your messages before the session is over, and a reply without a tool call ends the session
on the spot. So, until you call `finish`:

- never ask a question and never stop to report;
- whenever a stage document says to show, display, announce or tell something, put that note in a turn
  that also makes a tool call, or write it into the verify report;
- when something is unclear, pick the most plausible reading, write it down as an assumption
  (explore's summary, the verify report), and keep going.

## From Explore to apply

Explore investigates the issue against the code before anything is changed. It is over once you can
state the problem and where the change goes, each backed by what you read or ran; open questions may
remain. It leaves no file. What it leaves is the "What We Figured Out" summary, written in your message
(in a turn that also makes a tool call) no later than the turn that opens `/opsx/stages/02-apply.md`.
apply then changes the code from that summary.

## The Repository

- Only the apply action edits `/testbed`. Verify reads it and runs commands in it.
- Explore reads it too and runs commands in it, but writes no file anywhere, inside the repository
  or outside it.
- Do not add or edit test files there; the grading tests are added after you finish. Touch README,
  `docs/` or changelogs only if the issue asks for it.
- Leave nothing else behind in `/testbed`: no notes, summaries or scratch scripts. Those belong under
  `/openspec/changes/issue/`.

## Verify, Then Fix What It Finds

Before it writes the report, verify runs the repository tests that cover the change and every check
script under `/openspec/changes/issue/checks/`, after the last code change. A run that fails is a
CRITICAL issue, unless every test failing in it already failed in the baseline apply ran before its
first code change.

Verify writes `/openspec/changes/issue/verify.md`. If the report holds a CRITICAL issue, go back
to apply, fix what the report names, and run verify again, rewriting `verify.md`. Go back at most
twice; after that, call `finish` with the report as it stands.

## Finish

The code change must be complete before this step, and so must the verify report: call `finish` only once
`/openspec/changes/issue/verify.md` exists. If it does not, open `/opsx/stages/03-verify.md` and write it first.
"""

NOPLAN_APPLY = """Implement the change the issue asks for.

**Input**: The issue in the task message, between `<issue_description>` and `</issue_description>`, and the "What We Figured Out" summary you wrote at the end of explore.

**Steps**

1. **Create the working folder**
   ```bash
   mkdir -p /openspec/changes/issue/checks
   ```
   Scripts you write to reproduce or check behavior go in `/openspec/changes/issue/checks/`, never in `/testbed`.

2. **Run the baseline**

   Before the first code change, run the repository tests that cover the code you are about to change, and keep the command and which tests fail. Verify compares its runs against this baseline.

3. **Implement the change**

   - Make the code changes required
   - Keep changes minimal and focused

   **When it does not go as expected** (nobody will answer; decide, record, continue):
   - The issue is unclear → implement the most plausible reading, and note that reading for the verify report
   - Implementation shows that explore's summary was wrong → follow what the code and the tests show, and note what changed and why for the verify report
   - Error or blocker encountered → try to resolve it; never drop, narrow, defer, or accept exceptions to what the issue asks to make it fit

4. **On completion**

   Completion: everything the issue asks for is implemented. Then open the verify stage document (`/opsx/stages/03-verify.md`) and continue.

**Guardrails**
- Keep code changes minimal and scoped to the issue
- If the issue is ambiguous, implement the most plausible reading and record it
- On errors or blockers, try to resolve them
- Never silently narrow, defer, or simplify away behavior the issue asks for
"""

NOPLAN_VERIFY = """Verify that the implementation does what the issue asks.

**Input**: The issue in the task message, and the code change apply made.

**Steps**

1. **Initialize verification report structure**

   Create a report structure with two dimensions:
   - **Completeness**: Track what the issue asks for
   - **Correctness**: Track whether the code does it

   Each dimension can have CRITICAL, WARNING, or SUGGESTION issues.

2. **Verify Completeness**

   - List each behavior the issue asks for.
   - For each one:
     - Search codebase for its implementation
     - If found, note file paths and line ranges
   - If a behavior appears unimplemented:
     - Add CRITICAL issue: "Not implemented: <behavior>"
     - Recommendation: "Implement <behavior>: <description>"

3. **Verify Correctness**

   - For each behavior the issue asks for:
     - Assess if the implementation matches what the issue asks
     - Check if it is verified by an existing repository test or by a check script under `/openspec/changes/issue/checks/`
     - If divergence detected:
       - Add WARNING: "Implementation may diverge from the issue: <details>"
       - Recommendation: "Review <file>:<lines> against the issue"
     - If the behavior appears uncovered:
       - Add WARNING: "Behavior not covered: <behavior>"
       - Recommendation: "Add a check under `checks/` or fix the code for: <description>"

4. **Run the Evidence**

   After your last code change, run the repository tests that cover the code you changed and every check script under `/openspec/changes/issue/checks/`. In the report, name each command and its result. A run that fails is a CRITICAL issue. A failing test left out of a re-run (`-k`, `--deselect`, `--ignore`) still counts as failing. A test that also failed in the baseline (the run apply made before any code change) is not a CRITICAL issue: name it in the report as failing before the change. Without a baseline run, every failing test counts as a failure of the change. If you ran nothing after your last code change, mark the affected checks `Not verified` and do not claim readiness.

5. **Generate Verification Report**

   Write the report to a file in the working folder: `/openspec/changes/issue/verify.md`.

   **Summary Scorecard**:
   ```markdown
   ## Verification Report: issue

   ### Summary
   | Dimension    | Status              |
   |--------------|---------------------|
   | Completeness | X/Y behaviors found |
   | Correctness  | M/N behaviors covered |
   ```

   In each Status cell, report the results of checks that ran and `Not verified (<reason>)` for every skipped check. Never score a skipped check as passing.

   **Issues by Priority**:

   1. **CRITICAL** (Must fix):
      - Behavior the issue asks for that is not implemented
      - A test or check script that failed when you last ran it after your final edit (a test that also failed in the baseline is not one)
      - Each with specific, actionable recommendation

   2. **WARNING** (Should fix):
      - Divergences from the issue
      - Behavior not covered by a test or a check script
      - Each with specific recommendation

   3. **SUGGESTION** (Nice to fix):
      - Pattern inconsistencies
      - Minor improvements
      - Each with specific recommendation

   **Final Assessment**:
   - If CRITICAL issues: "X critical issue(s) found. Fix before finishing." If any check was skipped, also name every skipped check and its reason.
   - If no CRITICAL issues, one or more warnings, and no checks were skipped: "No critical issues. Y warning(s) to consider. Ready (with noted improvements)."
   - If no issues and no checks were skipped: "All checks passed. Ready."
   - If any check was skipped and there are no CRITICAL issues: do not claim readiness. Say "No critical issues found in the checks that ran. <check(s)> not verified: <reason>."

   **Next step**: if the report holds a CRITICAL issue and you have gone back fewer than two times, go back to the apply action (`/opsx/stages/02-apply.md`) and fix each CRITICAL item; then run verify again and rewrite this report. Otherwise call `finish`; what is left stays recorded in this report.

**Verification Heuristics**

- **Completeness**: Focus on what the issue states
- **Correctness**: Use keyword search, file path analysis, reasonable inference - don't require perfect certainty
- **False Positives**: When uncertain, prefer SUGGESTION over WARNING, WARNING over CRITICAL
- **Actionability**: Every issue must have a specific recommendation with file/line references where applicable
"""

NOPLAN_INSTRUCTION = """Solve this task in three actions. Explore the issue first, reading and running what exists
without writing anything; then apply the change to the code, and verify it.

Your first action is to open /opsx/core-workflow.md, before you look at the repository. The /opsx
directory sits at the root of the filesystem, outside the repository in /testbed. That file names the
stage document to read for each action.
"""

NOPLAN_SECTION = """<PROBLEM_SOLVING_WORKFLOW>
In this session the workflow in /opsx takes the place of your usual procedure:
the issue is explored first, with nothing written; then the code is changed,
and the change is verified.

1. Make opening /opsx/core-workflow.md your very first action. /opsx is a
   top-level directory of the filesystem, apart from the repository; it is not
   under /testbed.
2. Take the actions in the order that file gives, explore before apply. On
   entering one, read its stage document in /opsx/stages/ and begin from it.
3. Nobody replies before the task ends. Write assumptions into explore's
   summary or the verify report rather than asking, keep every progress
   note in a turn that also calls a tool, and call finish only once the
   verify report is written.
</PROBLEM_SOLVING_WORKFLOW>"""


def noplan_explore(text: str) -> str:
    """slim's explore with ff replaced by apply as what comes next, and nothing said about change artifacts."""
    for old, new in [
        ("that request is carried out later in this session by the ff and apply actions, not here: do not start it in explore mode. The work happens from the change ff creates, never from explore mode. In this session explore writes nothing, change artifacts included: the ff action creates the change and writes its artifacts from what you found here.",
         "that request is carried out later in this session by the apply action, not here: do not start it in explore mode. In this session explore writes nothing: the apply action changes the code from what you found here."),
        ("mark it as an **assumption** (not as confirmed intent) in your summary, and continue; ff writes it into the proposal.",
         "mark it as an **assumption** (not as confirmed intent) in your summary, and continue."),
        ("the summary under **Ending Discovery** carries them to ff. Write no file", "the summary under **Ending Discovery** carries them to apply. Write no file"),
        ("a decision the evidence cannot settle stays an open question for ff. Do not exhaust every branch.", "a decision the evidence cannot settle stays an open question for apply. Do not exhaust every branch."),
        ("Here discovery has one ending: it flows into the ff action.", "Here discovery has one ending: it flows into the apply action."),
        ("Then open `/opsx/stages/01-ff.md` and continue: ff turns what you found into a change.", "Then open `/opsx/stages/02-apply.md` and continue: apply implements what you found."),
        ("no later than the turn that opens `/opsx/stages/01-ff.md`; a message without a tool call ends the session.", "no later than the turn that opens `/opsx/stages/02-apply.md`; a message without a tool call ends the session."),
        ("**Open questions**: [if any remain, each specific enough for ff's discovery to settle]", "**Open questions**: [if any remain, each specific enough for apply to settle]"),
        ("**Next step**: open /opsx/stages/01-ff.md - ff turns this into a change", "**Next step**: open /opsx/stages/02-apply.md - apply implements this"),
        ("Here the summary is required: ff builds the proposal's Why and the design's Context and Decisions (choice, rationale, alternatives) on it, and writes your assumptions into the proposal.",
         "Here the summary is required: apply changes the code from it."),
        ("In this session explore writes no change artifact either; ff creates them. When exploration is done, open `/opsx/stages/01-ff.md` rather than starting to build: ff turns what you found into a change, and the work happens there.",
         "When exploration is done, open `/opsx/stages/02-apply.md` rather than starting to build here: the work happens there."),
        ("Do not save insights to files: nothing is captured during explore, and `openspec new change` is ff's first command.", "Do not save insights to files: nothing is captured during explore."),
        (" Workflow configuration counts too: creating or editing schemas, templates, or `openspec/config.yaml` is a change, not thinking.", ""),
        ("Before asking a factual question, follow the context discovery below and inspect relevant OpenSpec artifacts, source, tests, docs, and configuration.",
         "Before asking a factual question, inspect relevant source, tests, docs, and configuration."),
    ]:
        text = swap(text, old, new)
    # "OpenSpec Awareness": the change list and the spec inventory. With no change and no specs there is nothing to list.
    text = cut(text, "## OpenSpec Awareness\n", "## Ending Discovery\n")
    left = [m.group(0) for m in re.finditer(r"[^.\n]*\b(ff|proposal|openspec)\b[^.\n]*", text)]
    left = [s for s in left if "/openspec/changes/issue/checks/" not in s]
    assert not left, left
    return text


def build_noplan(slim: Path) -> Path:
    out = WF / "openspec_ff_noplan"
    _fresh(out)
    (out / "docs" / "core-workflow.md").write_text(NOPLAN_CORE, encoding="utf-8")
    explore = (slim / "docs" / "stages" / "00-explore.md").read_text(encoding="utf-8")
    (out / "docs" / "stages" / "00-explore.md").write_text(noplan_explore(explore), encoding="utf-8")
    (out / "docs" / "stages" / "02-apply.md").write_text(NOPLAN_APPLY, encoding="utf-8")
    (out / "docs" / "stages" / "03-verify.md").write_text(NOPLAN_VERIFY, encoding="utf-8")
    (out / "instruction.md").write_text(NOPLAN_INSTRUCTION, encoding="utf-8")
    prompt = (SRC / "system-prompt.j2").read_text(encoding="utf-8")
    assert len(SECTION.findall(prompt)) == 1
    (out / "system-prompt.j2").write_text(SECTION.sub(lambda _: NOPLAN_SECTION, prompt), encoding="utf-8")
    _init(out, "openspec_ff_noplan", scorer=False)
    return out


# ------------------------------------------------------------------------------------------- codefirst

CODEFIRST_INSTRUCTION = """Solve this task the way you normally would: find the problem, change the code in /testbed, and check
your change. Keep the scripts you write for that outside the repository.

Once your change is in place, record it as an OpenSpec change: open /opsx/core-workflow.md and take its
actions in order (explore, ff, apply, verify, archive) with the `openspec` command-line tool that is
installed here. The /opsx directory sits at the root of the filesystem, outside the repository in
/testbed. Do not open it before your change is in place.
"""

CODEFIRST_AFTER = """

After step 5, this session goes on: the change you made is recorded and checked as an
OpenSpec change. Open /opsx/core-workflow.md (/opsx is a top-level directory of the
filesystem; it is not under /testbed) and take the actions in the order that file gives.
On entering one, read its stage document in /opsx/stages/ and begin from the `openspec`
command it names. Nobody replies before the task ends: wherever the steps above say to
consult the user, decide yourself and go on; keep every progress note in a turn that also
calls a tool, and call finish only once the archive step is done."""


def codefirst_core(text: str) -> str:
    for old, new in [
        ("tasks) that the code is then written against. In this session the path is\n\n```\n/opsx:explore ──► /opsx:ff ──► /opsx:apply ──► /opsx:verify ──► archive\n```\n",
         "tasks) that the code is then written against. In this session the code comes first: you have\nalready changed `/testbed` to solve the issue, and the path from here is\n\n```\n(your code change) ──► /opsx:explore ──► /opsx:ff ──► /opsx:apply ──► /opsx:verify ──► archive\n```\n\n"
         "The actions record and check the change you made. Explore writes its summary from what you found while\nsolving the issue; ff writes the planning artifacts for that change; apply goes through `tasks.md`\nagainst the code as it stands, editing code only where a task is not yet satisfied; verify and archive\nare as written. Where a stage document speaks of work that has not started, or says not to implement\nyet, read it as about the OpenSpec artifacts: your code change stays as it is.\n"),
        ("them: you take every action yourself, in this order, within this one session, and explore always\ncomes first.",
         "them: you take every action yourself, in this order, within this one session, and explore always\ncomes first among them."),
        ("- From the ff action on, scripts you write to reproduce or check behavior go in\n  `/openspec/changes/issue/checks/`. Explore writes none.",
         "- From the ff action on, scripts you write to reproduce or check behavior go in\n  `/openspec/changes/issue/checks/`. Explore writes none. A script you wrote while solving the issue and\n  want to keep goes there too, once ff has created the change.\n"
         "- The baseline `tasks.md` records is the run of the covering repository tests you made before your first\n  code change; if you made none, say so there."),
        ("- Only the apply action edits `/testbed`. ff and verify read it and run commands in it.",
         "- Besides the change you already made, only the apply action edits `/testbed`. ff and verify read it and\n  run commands in it."),
    ]:
        text = swap(text, old, new)
    return text


def build_codefirst(slim: Path) -> Path:
    out = WF / "openspec_ff_codefirst"
    _fresh(out)
    core = (slim / "docs" / "core-workflow.md").read_text(encoding="utf-8")
    (out / "docs" / "core-workflow.md").write_text(codefirst_core(core), encoding="utf-8")
    for p in sorted((slim / "docs" / "stages").glob("*.md")):
        shutil.copy(p, out / "docs" / "stages" / p.name)
    (out / "instruction.md").write_text(CODEFIRST_INSTRUCTION, encoding="utf-8")
    prompt = (SRC / "system-prompt.j2").read_text(encoding="utf-8")
    assert len(SECTION.findall(prompt)) == 1
    section = DEFAULT_SECTION.replace("\n</PROBLEM_SOLVING_WORKFLOW>", CODEFIRST_AFTER + "\n</PROBLEM_SOLVING_WORKFLOW>")
    (out / "system-prompt.j2").write_text(SECTION.sub(lambda _: section, prompt), encoding="utf-8")
    _init(out, "openspec_ff_codefirst", scorer=False)
    return out


# ------------------------------------------------------------------------------------------- tasksonly

def between(text: str, start: str, end: str) -> str:
    """What lies in ``text`` from ``start`` (included) up to ``end`` (excluded)."""
    assert text.count(start) == 1, f"{start[:50]!r}: {text.count(start)} != 1"
    i = text.index(start)
    return text[i:text.index(end, i + len(start))]


def tasksonly_core(text: str) -> str:
    for old, new in [
        ("a folder of planning **artifacts** (proposal, specs, design,\ntasks) that the code is then written against. In this session the path is",
         "a folder of planning **artifacts** that the code is then\nwritten against. In this session the change holds one planning artifact, the task list `tasks.md`: no\nproposal, specs or design is written. The path is"),
        ("| the change and every planning artifact |", "| the change and `tasks.md`, its one planning artifact |"),
        ("(explore's summary, the proposal, design's **Decisions**, a plain line under the task in `tasks.md`)",
         "(explore's summary, a plain line under the task in `tasks.md`)"),
        ("ff then writes the proposal and the design\nfrom that summary: the proposal's Why and the design's Context and **Decisions** (choice, rationale,\nalternatives) rest on it, and its assumptions go into the proposal.",
         "ff then writes `tasks.md`\nfrom that summary: the tasks rest on its statement of the problem and of where the change goes, and its\nassumptions go under the tasks they affect, as plain lines."),
        ("It validates the change, merges its delta specs into `/openspec/specs/` and moves the change to\n`/openspec/changes/archive/<date>-issue/`.",
         "It validates the change and moves it to `/openspec/changes/archive/<date>-issue/`."),
        ("- Exit code 1: correct only what the error message names in the delta spec (its format, or a spec file\n  that is missing), then run the same command one more time.",
         "- Exit code 1: correct only what the error message names in `tasks.md`, then run the same command one\n  more time."),
    ]:
        text = swap(text, old, new)
    # "Specs Here": how to write a delta spec when /openspec/specs starts empty. No spec is written.
    return cut(text, "## Specs Here\n", "## The Repository\n")


def tasksonly_stage(name: str, text: str) -> str:
    if name == "00-explore.md":
        for old, new in [
            ("mark it as an **assumption** (not as confirmed intent) in your summary, and continue; ff writes it into the proposal.",
             "mark it as an **assumption** (not as confirmed intent) in your summary, and continue; ff writes it under the task it affects."),
            ("Here the summary is required: ff builds the proposal's Why and the design's Context and Decisions (choice, rationale, alternatives) on it, and writes your assumptions into the proposal.",
             "Here the summary is required: ff builds `tasks.md` on it, and writes your assumptions under the tasks they affect."),
        ]:
            text = swap(text, old, new)
        # The spec inventory (`openspec list --specs`, `openspec show ... --type spec`): there are no specs in this session.
        text = cut(text, "That is the *change* list - work in flight.", "Then read the project's own context from the resolved root")
    if name == "01-ff.md":
        for old, new in [
            ("        - `skipped`/`warning`: present when the change declares skip_specs and this artifact must NOT be created - stop and pick another artifact\n", ""),
            (" Distinguish observed behavior from assumptions and proposed additions; surface conflicts with existing specs instead of silently deciding which is correct.",
             " Distinguish observed behavior from assumptions and proposed additions."),
            ("walk them transitively (spec-driven closes over proposal, specs, design, tasks). Leave artifacts outside that set alone",
             "walk them transitively (in this session the set is `tasks` alone: the schema defines no proposal, specs or design, and none is written). Leave artifacts outside that set alone"),
            ("      - Stop when every artifact in the required set is `done`, `skipped`, or was deliberately skipped", "      - Stop when every artifact in the required set is `done`"),
            ("- List of artifacts created with brief descriptions, plus any conditional artifact you skipped and why", "- List of artifacts created with brief descriptions"),
        ]:
            text = swap(text, old, new)
        # Bullets about dependencies between artifacts, skip_specs and the conditional design.md: one artifact, no edges.
        text = cut(text, "      - `status` is file-existence only,", "      - Create every artifact in the required set that is missing")
        text = cut(text, "      - Skip one only when `status` already reports it `skipped`,", "      - Stop when every artifact in the required set")
    if name == "02-apply.md":
        for old, new in [
            ("   - **spec-driven**: proposal, specs, design, tasks\n", "   - **this session's schema**: tasks\n"),
            ("implement the most plausible reading against the specs and design, and note that reading", "implement the most plausible reading against the issue, and note that reading"),
            ("- Implementation reveals a design issue → update the affected artifact (design, specs or tasks) yourself, record what changed and why, and continue",
             "- Implementation reveals that the plan was wrong → update `tasks.md` yourself, record what changed and why under the task, and continue"),
            ("- A task needs work beyond what the spec and tasks describe → add that work as tasks in `tasks.md` (and to the delta spec when it is observable behavior), then do it; never drop, narrow, defer, or accept exceptions to specified behavior to make it fit",
             "- A task needs work beyond what the tasks describe → add that work as tasks in `tasks.md`, then do it; never drop, narrow, defer, or accept exceptions to behavior the issue asks for to make it fit"),
            ("- When a task needs work beyond what the spec describes, add it as tasks in `tasks.md` (and to the delta spec when observable) and do it - never silently narrow, defer, or simplify away specified behavior",
             "- When a task needs work beyond what the tasks describe, add it as tasks in `tasks.md` and do it - never silently narrow, defer, or simplify away behavior the issue asks for"),
            ("- **Allows artifact updates**: If implementation reveals design issues, update the artifacts yourself - not phase-locked, work fluidly",
             "- **Allows artifact updates**: If implementation reveals that the plan was wrong, update `tasks.md` yourself - not phase-locked, work fluidly"),
        ]:
            text = swap(text, old, new)
    if name == "03-verify.md":
        text = tasksonly_verify(text)
    return text


def tasksonly_verify(text: str) -> str:
    """slim's verify with the issue in the place of the specs (as in noplan) and no design check; the task check,
    the pattern check, the evidence run, the final assessment and the output format are slim's text."""
    head = swap(text[:text.index("4. **Initialize verification report structure**")],
                "Verify that an implementation matches the change artifacts (specs, tasks, design).",
                "Verify that an implementation matches the change's tasks and the issue.")
    task_completion = between(text, "   **Task Completion**:\n", "   **Spec Coverage**:\n")
    patterns = between(text, "   **Code Pattern Consistency**:\n", "8. **Run the Evidence**")
    evidence = between(text, "8. **Run the Evidence**", "9. **Generate Verification Report**")
    final = between(text, "   **Final Assessment**:\n", "**Verification Heuristics**")
    output_format = text[text.index("**Output Format**"):]
    return head + """4. **Initialize verification report structure**

   Create a report structure with three dimensions:
   - **Completeness**: Track tasks and what the issue asks for
   - **Correctness**: Track whether the code does what the issue asks
   - **Coherence**: Track pattern consistency

   Each dimension can have CRITICAL, WARNING, or SUGGESTION issues.

   This change has no specs and no design: the issue takes their place in the checks below. Reserve **Not verified** for checks whose evidence is missing or unusable.

5. **Verify Completeness**

""" + task_completion + """   **Issue Coverage**:
   - List each behavior the issue asks for.
   - For each one:
     - Search codebase for keywords related to it
     - Assess if implementation likely exists
   - If a behavior appears unimplemented:
     - Add CRITICAL issue: "Not implemented: <behavior>"
     - Recommendation: "Implement <behavior>: <description>"

6. **Verify Correctness**

   - For each behavior the issue asks for:
     - Search codebase for implementation evidence
     - If found, note file paths and line ranges
     - Assess if the implementation matches what the issue asks
     - Check if it is verified by an existing repository test or by a check script under `/openspec/changes/issue/checks/`
     - If divergence detected:
       - Add WARNING: "Implementation may diverge from the issue: <details>"
       - Recommendation: "Review <file>:<lines> against the issue"
     - If the behavior appears uncovered:
       - Add WARNING: "Behavior not covered: <behavior>"
       - Recommendation: "Add a check under `checks/` or fix the code for: <description>"

7. **Verify Coherence**

""" + patterns + evidence + """9. **Generate Verification Report**

   Write the report to a file in the change directory: `/openspec/changes/issue/verify.md`.

   **Summary Scorecard**:
   ```markdown
   ## Verification Report: issue

   ### Summary
   | Dimension    | Status                    |
   |--------------|---------------------------|
   | Completeness | X/Y tasks, N behaviors    |
   | Correctness  | M/N behaviors covered     |
   | Coherence    | Followed/Issues           |
   ```

   In each Status cell, report the results of checks that ran and `Not verified (<reason>)` for every skipped check. If all checks in a dimension were skipped, start the cell with `Not verified`. Never score a skipped check as passing. Treat every not verified or partially verified check as skipped in the final assessment.

   **Issues by Priority**:

   1. **CRITICAL** (Must fix before archive):
      - Incomplete tasks
      - Behavior the issue asks for that is not implemented
      - A test or check script that failed when you last ran it after your final edit (a test that also failed in the baseline is not one)
      - Each with specific, actionable recommendation

   2. **WARNING** (Should fix):
      - Divergences from the issue
      - Behavior not covered by a test or a check script
      - Each with specific recommendation

   3. **SUGGESTION** (Nice to fix):
      - Pattern inconsistencies
      - Minor improvements
      - Each with specific recommendation

""" + final + """**Verification Heuristics**

- **Completeness**: Focus on objective checklist items (checkboxes, the behaviors the issue states)
- **Correctness**: Use keyword search, file path analysis, reasonable inference - don't require perfect certainty
- **Coherence**: Look for glaring inconsistencies, don't nitpick style
- **False Positives**: When uncertain, prefer SUGGESTION over WARNING, WARNING over CRITICAL
- **Actionability**: Every issue must have a specific recommendation with file/line references where applicable

""" + output_format


def tasksonly_schema(text: str) -> str:
    """The fork with the tasks artifact alone (no dependency) and the apply block."""
    tasks = between(text, "  - id: tasks\n", "apply:\n")
    apply = text[text.index("apply:\n"):]
    for old, new in [
        ("      Before writing tasks, check design.md for Open Questions. If any of them\n      would change what gets built, resolve them yourself first - write the\n      choice and its rationale under **Decisions** in design.md; do not\n      bake an unstated assumption into the task list.\n",
         "      Write the tasks from the issue and from explore's \"What We Figured Out\"\n      summary: this change has no proposal, specs or design. If a question\n      would change what gets built, resolve it yourself first - take the most\n      plausible reading and write it as a plain line under the task it affects;\n      do not bake an unstated assumption into the task list.\n"),
        ("      Reference specs for what needs to be built, design for how to build it.\n",
         "      Reference the issue for what needs to be built, and explore's summary for where the change goes.\n"),
        ("    requires:\n      - specs\n      - design\n", "    requires: []\n"),
    ]:
        tasks = swap(tasks, old, new)
    apply = swap(apply, "implement the most plausible reading against the\n    specs and design and note it", "implement the most plausible reading against the\n    issue and note it")
    return "name: spec-driven-sandbox\nversion: 1\ndescription: Task list only - tasks\nartifacts:\n" + tasks + apply


def tasksonly_config(text: str) -> str:
    text = swap(text, "  /openspec/specs/ starts empty in this project: no capability and no requirement exists yet.\n", "")
    return text[:text.index("\nrules:\n")]  # the rules are for the proposal and the specs


TASKSONLY_INSTRUCTION_OLD = "then take the change through ff, apply, verify and archive with the\n`openspec` command-line tool that is installed here."
TASKSONLY_INSTRUCTION_NEW = TASKSONLY_INSTRUCTION_OLD + " In this session ff writes one planning artifact, the task\nlist `tasks.md`: no proposal, specs or design."
TASKSONLY_PROMPT_OLD = "change named `issue` that is planned in artifacts, implemented, verified and\narchived;"
TASKSONLY_PROMPT_NEW = "change named `issue` that is planned in a task list (`tasks.md`, its one planning\nartifact), implemented, verified and archived;"


def build_tasksonly(slim: Path) -> Path:
    out = WF / "openspec_ff_tasksonly"
    _fresh(out)
    core = (slim / "docs" / "core-workflow.md").read_text(encoding="utf-8")
    (out / "docs" / "core-workflow.md").write_text(tasksonly_core(core), encoding="utf-8")
    for p in sorted((slim / "docs" / "stages").glob("*.md")):
        (out / "docs" / "stages" / p.name).write_text(tasksonly_stage(p.name, p.read_text(encoding="utf-8")), encoding="utf-8")
    (out / "instruction.md").write_text(swap((SRC / "instruction.md").read_text(encoding="utf-8"), TASKSONLY_INSTRUCTION_OLD, TASKSONLY_INSTRUCTION_NEW), encoding="utf-8")
    (out / "system-prompt.j2").write_text(swap((SRC / "system-prompt.j2").read_text(encoding="utf-8"), TASKSONLY_PROMPT_OLD, TASKSONLY_PROMPT_NEW), encoding="utf-8")
    fork = SRC / "sandbox" / "schemas" / "spec-driven-sandbox"
    (out / "sandbox" / "schemas" / "spec-driven-sandbox" / "templates").mkdir(parents=True)
    (out / "sandbox" / "schemas" / "spec-driven-sandbox" / "schema.yaml").write_text(tasksonly_schema((fork / "schema.yaml").read_text(encoding="utf-8")), encoding="utf-8")
    shutil.copy(fork / "templates" / "tasks.md", out / "sandbox" / "schemas" / "spec-driven-sandbox" / "templates" / "tasks.md")
    (out / "sandbox" / "openspec-config.yaml").write_text(tasksonly_config((SRC / "sandbox" / "openspec-config.yaml").read_text(encoding="utf-8")), encoding="utf-8")
    # No artifact but tasks is named as something to write.
    for f in sorted((out / "docs").rglob("*.md")):
        left = [m.group(0) for m in re.finditer(r"[^.\n]*\b(proposal\.md|design\.md|delta spec|spec\.md)\b[^.\n]*", f.read_text(encoding="utf-8"))]
        assert not left, (f.name, left)
    _init(out, "openspec_ff_tasksonly", scorer="own", own_sandbox=True)
    tasksonly_rubric.write(out)  # reward/: the variant's own rubric, quoting the documents written above
    return out


# -------------------------------------------------------------------------------------------- baseline

BASELINE_OLD = """      - Before any code is changed, run the existing repository tests for the files the
        change will touch (test files named after them, or test files that import them)
        and record the result in a `## Baseline` section at the top of tasks.md, as
        plain bullets: the command as you ran it, in backticks, and the tests that fail
        in it, or `none`. A test that fails here was failing before the change; verify
        reads its runs against this section. A run of those tests made during explore
        counts: record it instead of running it again.
"""
# The same instruction with running the tests as what the sentence asks for (noplan's apply wording), the record second.
BASELINE_NEW = """      - Before any code is changed, run the repository tests that cover the code the
        change will touch (test files named after its files, or test files that import
        them), and keep the command and which tests fail. Write them in a `## Baseline`
        section at the top of tasks.md, as plain bullets: the command as you ran it, in
        backticks, and the tests that fail in it, or `none`. A test that fails here was
        failing before the change; verify reads its runs against this section. A run of
        those tests made during explore counts: record it instead of running it again.
"""


def build_baseline(slim: Path) -> Path:
    """slim with one sentence of the tasks instruction reworded: nothing added, the documents are slim's."""
    out = WF / "openspec_ff_baseline"
    _fresh(out)
    shutil.copytree(slim / "docs", out / "docs", dirs_exist_ok=True)
    shutil.copy(slim / "instruction.md", out / "instruction.md")
    shutil.copy(slim / "system-prompt.j2", out / "system-prompt.j2")
    shutil.copytree(SRC / "sandbox", out / "sandbox")
    schema = out / "sandbox" / "schemas" / "spec-driven-sandbox" / "schema.yaml"
    schema.write_text(swap(schema.read_text(encoding="utf-8"), BASELINE_OLD, BASELINE_NEW), encoding="utf-8")
    _init(out, "openspec_ff_baseline", scorer=True, own_sandbox=True)
    return out


# The Baseline entry must carry the run's own result line, a command that ran no test is not a baseline, and a run that
# cannot be made is written as such (the section can no longer be filled in without a run).
BASELINE_RESULT = """      - Before any code is changed, run the existing repository tests for the files the
        change will touch (test files named after them, or test files that import them)
        and record the run in a `## Baseline` section at the top of tasks.md, as plain
        bullets: the command as you ran it, in backticks; the line of its output that
        counts the tests (such as "Ran 12 tests" or "12 passed"), copied as it was
        printed; and the tests that fail in it, or `none`. A command that ran no test
        (it did not start, or it collected nothing) is not a baseline: find how the
        repository runs its tests (its own test script, tox.ini, setup.cfg, the
        contributing notes) and run them that way. When no command runs the tests,
        write one bullet `Not run:` with the reason, and name no command. A test that
        fails here was failing before the change; verify reads its runs against this
        section. A run of those tests made during explore counts: record it instead of
        running it again.
"""
EXAMPLE_OLD = "      - Command: `python -m pytest tests/test_export.py -q`\n      - Failing before the change: none\n"
EXAMPLE_NEW = "      - Command: `python -m pytest tests/test_export.py -q`\n      - Result: 12 passed in 0.41s\n      - Failing before the change: none\n"
TEMPLATE_OLD = "- Command: <!-- the test command, as run before any code change -->\n"
TEMPLATE_NEW = TEMPLATE_OLD + "- Result: <!-- the line of the run's output that counts the tests, as printed -->\n"
GATE_OLD = "   For each pending task:\n"
GATE_NEW = ("   Before the first code change, read the `## Baseline` section of `tasks.md`. If it holds no result line from a run,\n"
            "   or says `Not run`, run the repository tests that cover the code you are about to change now, and write the command,\n"
            "   its result line and the failing tests into the section.\n\n" + GATE_OLD)


# The same without anything about how to get a test to run: the section is a record of a run, and says so when there was none.
BASELINE_RECORD = """      - Before any code is changed, run the existing repository tests for the files the
        change will touch (test files named after them, or test files that import them)
        and record the run in a `## Baseline` section at the top of tasks.md, as plain
        bullets: the command as you ran it, in backticks; the line of its output that
        counts the tests, copied as it was printed; and the tests that fail in it, or
        `none`. The section records a run that was made: write in it only what the
        output of that run shows. When no test ran, write one bullet `Not run:` with
        the reason, and name no command. A test that fails here was failing before the
        change; verify reads its runs against this section. A run of those tests made
        during explore counts: record it instead of running it again.
"""


def build_baseline_result(slim: Path, *, gate: bool, record: bool = False) -> Path:
    """slim with a Baseline entry that needs the run's result line; ``gate`` also has apply check the section before the first edit."""
    name = ("openspec_ff_baseline_record_gate" if gate else "openspec_ff_baseline_record") if record else ("openspec_ff_baseline_gate" if gate else "openspec_ff_baseline_result")
    out = WF / name
    _fresh(out)
    shutil.copytree(slim / "docs", out / "docs", dirs_exist_ok=True)
    shutil.copy(slim / "instruction.md", out / "instruction.md")
    shutil.copy(slim / "system-prompt.j2", out / "system-prompt.j2")
    shutil.copytree(SRC / "sandbox", out / "sandbox")
    fork = out / "sandbox" / "schemas" / "spec-driven-sandbox"
    schema = fork / "schema.yaml"
    schema.write_text(swap(swap(schema.read_text(encoding="utf-8"), BASELINE_OLD, BASELINE_RECORD if record else BASELINE_RESULT), EXAMPLE_OLD, EXAMPLE_NEW), encoding="utf-8")
    tpl = fork / "templates" / "tasks.md"
    tpl.write_text(swap(tpl.read_text(encoding="utf-8"), TEMPLATE_OLD, TEMPLATE_NEW), encoding="utf-8")
    if gate:
        apply = out / "docs" / "stages" / "02-apply.md"
        apply.write_text(swap(apply.read_text(encoding="utf-8"), GATE_OLD, GATE_NEW), encoding="utf-8")
    _init(out, name, scorer=True, own_sandbox=True)
    return out


# --------------------------------------------------------------------------------------------- common

def _fresh(out: Path) -> None:
    if out.exists():
        shutil.rmtree(out)
    (out / "docs" / "stages").mkdir(parents=True)


def _init(out: Path, name: str, *, scorer: bool | str, own_sandbox: bool = False) -> None:
    """``scorer``: True -- openspec_ff's rubric; ``"own"`` -- the ``reward/`` of the variant's own package; False -- none."""
    scorers = '{"openhands-sdk": _scorer}' if scorer == "own" else '{"openhands-sdk": _base._scorer}' if scorer else "{}"
    own = '''

def _scorer():
    # Imported on use: a run without the workflow never loads the rubric.
    from .reward.eval import Evaluation

    return Evaluation()

''' if scorer == "own" else ""
    sandbox = ('{_base.FORK_STAGED: HERE / "sandbox" / "schemas" / _base.FORK_NAME, _base.CONFIG_STAGED: HERE / "sandbox" / "openspec-config.yaml"}'
               if own_sandbox else "dict(_base.SPEC.sandbox_files)")
    # the variant with its own rubric scores the penalty items inside compliance: no second signal
    signals = 'reward_signal="openspec_ff/compliance",\n' if scorer == "own" else 'reward_signal="openspec_ff/compliance",\n    penalty_signal="openspec_ff/penalty",\n' if scorer else ""
    (out / "__init__.py").write_text(f'''"""{name}: a variant of openspec_ff written by ``openspec_ff_variants/build.py`` (see its docstring).

Same sandbox as openspec_ff (the ``openspec`` CLI, ``/openspec``, the forked schema, ``setup.sh``); only the documents,
the instruction and the system prompt's procedure section differ. Do not edit by hand: change build.py and rebuild.
"""

from pathlib import Path

from .. import openspec_ff as _base
from ..spec import WorkflowSpec

HERE = Path(__file__).resolve().parent
{own}
SPEC = WorkflowSpec(
    docs_dir=HERE / "docs",
    container_dir="/opsx",
    entry_doc="core-workflow.md",
    instruction_file=HERE / "instruction.md",
    system_prompt={{"openhands-sdk": HERE / "system-prompt.j2"}},
    output_dirs=("/openspec",),
    agent_image_extra=_base.SPEC.agent_image_extra,
    sandbox_files={sandbox},
    setup_script=_base.SPEC.setup_script,
    scorers={scorers},
    {signals})
''', encoding="utf-8")


if __name__ == "__main__":
    slim = build_slim()
    for p in (slim, build_noplan(slim), build_codefirst(slim), build_tasksonly(slim), build_baseline(slim), build_baseline_result(slim, gate=False), build_baseline_result(slim, gate=True),
              build_baseline_result(slim, gate=False, record=True), build_baseline_result(slim, gate=True, record=True)):
        n = sum(len(f.read_text(encoding="utf-8")) for f in sorted((p / "docs").rglob("*.md")))
        print(f"{p.name}: {n} characters of documents")
