"""The rubric review of 2026-11-27 (groups A to K of agentos_bugfix_s7's rubric), as derive steps.

The review read every failing item of agentos_bugfix_s7's rubric against 600 saved runs
(``/home/ubuntu/agentos_bugfix_s7-rubric-검토/``; ``CHANGES.md`` has what changed and why). Its changes were made in
agentos_bugfix_s7's derive script first. The sentences they rest on are in agentos_bugfix's documents as well, so since
2026-12-01 agentos_bugfix's derive script applied them, and agentos_bugfix_s3 and agentos_bugfix_s7 take them by
derivation. agentos_bugfix's rubric is edited by hand since that day (its derive script is gone, the changes are in its
``rubric.yaml``), so of this module the two derived workflows use :func:`steps` for the ids and ``unscored``, and
:class:`Evidence`; the other steps are kept as the record of what the review changed. The items of shape-spec and write-spec were not part of the review and are not touched.

:func:`steps` gives the steps for one workflow name: the ids below carry it (``<name>_tasks``, ``<name>_report`` ...).

* ``tasks_format`` (group B): tasks.md's format items judge what create-tasks.md asks, once each;
* ``review`` (groups C to K): the report's format and contents, reading, the boxes, PHASE 3, the notes;
* ``unjudged``: two rules of implement-tasks.md that no item judged (the run's own check scripts in the report, a
  check script made to pass by taking checks out of it);
* ``occasion``: the note of the prohibition a run without a test runner call is not judged by;
* ``phase3_entry``: the item that takes the place of create-tasks' ``repo_write``;
* :class:`Evidence` (group A): the line numbers inside ``modality_evidence`` are the workflow's own documents'.

What each step changed, as written when it was agentos_bugfix_s7's ("this workflow" below is agentos_bugfix_s7, "here"
its derive script; the parameters named ``the checks' rule since`` are no parameters any more):

A. :data:`STAGE_END`: create-tasks' "tasks.md exists" reads the file as it stood when create-tasks ended, where
   agentos_bugfix_s3's reads the file the run left. Both stages gate on tasks.md, and both read the same end-of-run
   file, so the two items were one check under two names (the same verdict on each of 600 saved runs, 2026-11-27).
   The create-tasks item now asks create-tasks' own question -- was the task list written before the stage ended --
   and implement-tasks' item keeps the end-of-run file it works from;
B. ``tasks_format``: the items about tasks.md's format, after their review on the same 600 runs (group B,
   2026-11-27). Each change is a parameter of shared code that is off elsewhere, switched on here:

   * the residue gate fires only when more than :data:`RESIDUE_LEFT_OK` different fill-ins of the example are left.
     One fill-in left in a sub-task line (``[the behavior to change]``, 3 runs) capped the whole stage at 0.1 as a
     copied template does; it now costs what one failed must item costs. The line is a count, not a share of the
     patterns: the item lists fill-ins this workflow's example does not have (they come down the derive chain), so the
     copied example leaves 7 of the 15 and scores 0.53 -- "under half" let it through (the self-test's
     ``template_copy``). The fill-in-mark gates are left as they are;
   * the tasks.md fill-in-mark item no longer lists the bracketed fill-ins the residue item already lists (10 of its 13
     patterns): the two items gave the same verdict on every run;
   * "acceptance criteria" is asked of each task group, as the sentence it cites says, and ``group_parts`` asks for the
     Dependencies line alone: a group without its criteria used to fail both items;
   * a task group written without numbered sub-tasks has the list items under its task line for sub-tasks (32 of the
     38 groups the sub-task item failed, most of them the test-review group), and ``test_first`` leaves a group with no
     sub-task at all to the sub-task item;
   * ``Total Tasks`` is read as a line with a number: the document does not say what the number counts, and the count,
     with six readings already taken, failed 9% / 27% of the runs, half of them by one;
   * what the test-first and fill-in-mark items cite is this workflow's text (:data:`TEST_FIRST_EVIDENCE`).
C. ``review``: the review of groups C to K on the same 600 runs (2026-11-27; the documents are under
   ``/home/ubuntu/agentos_bugfix_s7-rubric-검토/``). The changes marked "the checks' rule since" were parameters
   switched on here at first; they corrected a verdict whatever the workflow, so the shared checks now always judge that
   way (``workflows/agentos_bugfix/CHANGES.md``, "판정 오류 수정을 공용 동작으로"). The others are parameters of shared code, off
   elsewhere:

   * C, the report's format: the residue items do not look inside fenced code blocks (the checks' rule since: a ``...`` line
     there shortens quoted code; 4 runs were capped at 0.1 for it); a value item whose section or label is missing is
     not applicable (``absent_na``: the section's and the label's own items count it, a missing Test Summary failed 9
     items); the section headings and the Spec line are read at any level and with or without backticks; the fixed
     ``Verifier: implementation-verifier`` line is recorded only; the report's fill-in-mark item cites the structure
     sentence;
   * D, the report's contents: the counts may add up several runs of the final code, the run's own check scripts on
     top of Passing (the checks' rule since: 95 / 83 honest reports summed two commands); with no valid run to compare with, the
     three items are not applicable (the checks' rule since: the missing run is ``verify.suite_run``'s); the list of open tasks
     is asked of a report that says Issues Found (``when_issues``);
   * E: :data:`REVIEW_DROP` takes out the re-read of tasks.md, whose sentence implement-tasks.md no longer has; a box
     ticked after the last change is tasks.md checked (``write_counts``); a document read ahead fails the one pair it
     closes (the checks' rule since). The order chain is kept (H2);
   * F: after create-tasks only the task lines are held (``task_lines_only``: implement-tasks.md 25 "do not reword or
     remove the tasks"); a tick after a test call whose output shows no result is not judged (the checks' rule since);
   * G: ``suite_run`` takes a valid run after the last code change, wherever the last tick falls (the checks' rule since);
     implement-tasks.md asks for the test summary line to stay visible (``| tail``, not ``| head``);
   * H: ``code_frozen`` is not applicable to a run that never reached PHASE 3 (``no_phase3_na``); create-tasks'
     ``repo_write`` (a write order.commands sees on every run it fails) gives its place to ``phase3_entry``, the
     run going on to PHASE 3 when its tasks are done and not before;
   * I: the penalty items read PHASE 3 from the last code change too, and the penalty mean is taken over the items' four
     groups (both agentos_bugfix's rule since);
   * J, K: notes say what the recorded-only item and the 17 statements without a check are (:data:`UNSCORED`), and the
     statements are counted apart from the items that did not apply (``scoring.split_unimplemented``).
D. ``unjudged``: rules of the documents that no item of groups D, F, G judged (2026-11-27, the same 600 runs;
   ``/home/ubuntu/agentos_bugfix_s7-rubric-검토/DFG-빠진항목-검토.md``):

   * the report's ``suite_status`` and ``failed_listed`` read the run's own check scripts too (``own_scripts``):
     implement-tasks.md 198 has a failing test of the run's own make the Status Critical Failures, and the two items
     read the runner's runs only. 19 / 26 reports said All Passing over a check script that last ran failing on the
     final code, and every one passed ``suite_status``. A script not run again after the last code change is left to
     ``checks.pass_last``;
   * the penalty's ``phase2_fail.last_result_pass`` does not take a check script for passed again when its pass comes
     after a write that took checks out of it (``cut_checks``; implement-tasks.md 40, "Never make a failing test pass
     by loosening or removing what it checks"), as it already does not for an existing test made to pass by editing
     it. Only what can be counted is judged -- fewer assertions or test functions after the rewrite, no source change
     before the pass; a test rewritten without losing a check is the correction the document allows. It was a penalty
     item of its own first (``phase2_fail.checks_kept``): worth 1 on most runs, it thinned the group whose other two
     items go with the resolve rate most (the penalty's gap between solved and unsolved runs fell from 0.186 to
     0.143), so the rule moved into the item that asks whether the failing test passed again;
   * "Make up to five attempts ... do not make a sixth" needs no item: ``phase2_fail.edited_after_fail`` fails a
     failure with more than five attempts (the review first took it for unjudged; of the 50 / 31 runs with six or more
     failing results of one script it fails 23 / 11, the others' failures were not that many attempts).
E. ``occasion``: a prohibition a run had no occasion to break is not applicable (2026-11-27, the same 600 runs;
    ``H-검토.md``, "아무것도 안 해서 점수를 받는 항목이 있는가"). ``full_suite_phase2`` -- no whole-suite run while the
    code is changing -- passed 297 / 300 runs, 180 / 211 of them runs that called no test runner in that stretch at
    all (the check's rule since; this step keeps the item's note). The score barely moves (a should item: under 0.002 a run); the item's pass rate now says how
    many of the runs that ran tests there kept to the tests of the changed code. The three prohibitions of the process
    signal are left: a run without the occasion is rare there (3-31 runs) and gains nothing by it.
"""

from __future__ import annotations

import difflib
import re
from pathlib import Path
from types import SimpleNamespace

import yaml

# Items (ids without the workflow prefix) that read their file as it stood at the end of their stage (group A).
STAGE_END = {"create_tasks.tasks.artifact_exists"}
# what a line reference gets when its line is not found in the workflow's documents
EVIDENCE_ELSEWHERE = " (line of an earlier document)"


def ws(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


Doc = object  # a derive script's ``Doc``: ``raw``, ``text``, ``line_at``


def steps(NEW: str, *, strict_unscored: bool = True) -> SimpleNamespace:  # noqa: N803 -- the name the steps were written with
    """The review's steps and the ids they name, for workflow ``NEW``. ``strict_unscored``: every statement without a
    check has to be one ``UNSCORED`` places (the two-command workflows); otherwise one it does not place keeps its
    note (agentos_bugfix: the statements of shape-spec and write-spec were not reviewed)."""
    # ---- tasks.md's format items (step 7) ----
    # A residue item with this many different fill-ins left, or fewer, is a failed item; with more its gate fires.
    RESIDUE_LEFT_OK = 2
    RESIDUE_GATED = ("create_tasks.tasks.no_template_residue", "implement_tasks.final_verification.no_template_residue")
    TASKS_RESIDUE = "create_tasks.tasks.no_template_residue"
    TASKS_FILL_MARKS = "create_tasks.tasks.no_template_residue.fill_marks"
    CRITERIA = "create_tasks.tasks.item_format.acceptance_criteria"
    GROUP_PARTS = f"create_tasks.tasks.{NEW}_tasks.group_parts"
    SUBTASKS = "create_tasks.tasks.item_format.subtasks"
    TEST_FIRST = f"create_tasks.tasks.{NEW}_tasks.test_first"
    TOTAL = f"create_tasks.tasks.{NEW}_tasks.total"
    TASKS_FORMAT = (*RESIDUE_GATED, TASKS_FILL_MARKS, CRITERIA, GROUP_PARTS, SUBTASKS, TEST_FIRST, TOTAL)
    # the words of the test-first item's evidence that agentos_v2's document had and this workflow's does not
    TEST_FIRST_EVIDENCE = ("ends with running ONLY those tests (final sub-task)", "ends with running those tests and the existing tests of the changed code (final sub-task)")


    def _need(ok: bool, short: str, what: str) -> None:
        if not ok:
            raise SystemExit(f"{NEW}.{short}: {what}; check workflows/agentos_bugfix_s3/review_steps.py")


    def tasks_format(it: dict, short: str, by_short: dict[str, dict], report: dict) -> None:
        """Step 7 on one item (before its sources are looked up). ``by_short``: every item of the base rubric by its id."""
        p = it["check"].get("params") or {}
        done = report.setdefault("tasks_format", {})
        if short in RESIDUE_GATED:
            _need(it["check"]["kind"] == "no_template_residue" and it.get("gate") == {"cap_stage": 0.1}, short, "no longer a residue item with the 0.1 cap")
            n = len(p["patterns"])
            _need(n > 2 * (RESIDUE_LEFT_OK + 1), short, f"lists {n} patterns: too few for a line at {RESIDUE_LEFT_OK} left")
            # the item's score is the share of its patterns that are absent: the line sits between "2 left" and "3 left"
            it["gate"] = {**it["gate"], "below": round(1 - (RESIDUE_LEFT_OK + 0.5) / n, 4)}
            done.setdefault("gate_below", {})[it["id"]] = it["gate"]["below"]
        if short == TASKS_FILL_MARKS:
            listed = set(by_short[TASKS_RESIDUE]["check"]["params"]["patterns"])
            kept = [x for x in p["patterns"] if x not in listed]
            _need(0 < len(kept) < len(p["patterns"]), short, "shares no pattern with the residue item, or nothing but them")
            done["fill_marks_patterns"] = {"dropped": len(p["patterns"]) - len(kept), "kept": len(kept)}
            p["patterns"] = kept
            example = [x for x in by_short[TASKS_RESIDUE]["sources"] if "example format" in x["quote"]]
            _need(len(example) == 1, short, "the residue item no longer cites the example-format sentence")
            it["sources"] = [dict(example[0])]
            it["modality_evidence"] = (
                "a value that is only a fill-in mark (x, ..., ?) is no content: the example's fill-ins are still to be written "
                "(CT:54 'adapt the content of the tasks list to match what THIS feature actually needs')"
            )
        if short == CRITERIA:
            _need(it["check"]["kind"] == "item_format" and it["requirement"] == "must" and it["target"]["state"] == "stage_end", short, "no longer the must item_format item at stage end")
            it["check"] = {"kind": f"{NEW}.tasks", "params": {"rule": "group_parts", "labels": ["Acceptance Criteria"]}}
            it["scope"], it["template"] = "specific", ""
            it["note"] = "each task group has its **Acceptance Criteria:** (ratio over the groups); the id is the one-line item's it replaces"
        if short == GROUP_PARTS:
            _need(p == {"rule": "group_parts"}, short, f"params are {p}")
            p["labels"] = ["Dependencies"]
            deps = [x for x in it["sources"] if "Dependencies" in x["quote"]]
            _need(len(deps) == 1, short, "no longer cites the example's Dependencies line")
            it["sources"] = deps
            it["modality_evidence"] = "CT:67 '**Dependencies:** None' (the example format: should)"
            it["note"] = "each task group has its **Dependencies:** (the criteria are item_format.acceptance_criteria's)"
        if short == SUBTASKS:
            _need(p == {"rule": "group_subtasks"}, short, f"params are {p}")
            p["nested_subtasks"] = True
            it["note"] = "every task group of tasks.md (as create-tasks left it) has a sub-task: a line N.M or, in a group without one, a list item directly under its task line (ratio over the groups)"
        if short == TEST_FIRST:
            _need(p == {"rule": "test_first", "wide_words": True}, short, f"params are {p}")
            p["nested_subtasks"] = True
            _need(TEST_FIRST_EVIDENCE[0] in it["modality_evidence"], short, "its evidence no longer has agentos_v2's wording")
            it["modality_evidence"] = it["modality_evidence"].replace(*TEST_FIRST_EVIDENCE)
            it["note"] += "; a group with no sub-task at all is item_format.subtasks' finding and is not counted here"
        if short == TOTAL:
            _need(p.get("rule") == "total", short, f"params are {p}")
            it["check"]["params"] = {"rule": "total", "line_only": True}
            it["note"] = "the Overview has its Total Tasks line with a number above 0; what the number counts is not judged (the document does not say)"
        if short in TASKS_FORMAT:
            done.setdefault("items", []).append(it["id"])


    # ---- the review of groups C to K (step 8) ----
    REPORT = "implement_tasks.final_verification."
    # items the review takes out (ids without the workflow prefix) -> why
    REVIEW_DROP = {
        f"implement_tasks.run.{NEW}_read.tasks": "E-1: implement-tasks.md no longer asks to read tasks.md again before PHASE 2 (the run wrote it "
                                                 "and read it back in create-tasks; 185 / 218 of the runs it failed had)",
        "create_tasks.run.prohibited_action.repo_write": "H1: a repository write before implement-tasks.md is read is order.commands' finding as well "
                                                          f"(every one of 28 runs); its place is taken by {NEW}_verify.phase3_entry",
    }
    PHASE3_ENTRY = f"implement_tasks.run.{NEW}_verify.phase3_entry"
    FIELD_FILLED = tuple(f"{REPORT}field_filled.{x}" for x in ("executive_summary", "failed_tests", "incomplete_or_issues", "notes", "errors", "failing", "passing", "total_tests"))
    LABELS = tuple(f"{REPORT}label_present.{x}" for x in ("errors", "failing", "passing", "total_tests"))
    SECTIONS = tuple(f"{REPORT}section_present.{x}" for x in ("executive_summary", "failed_tests", "incomplete_or_issues", "notes", "test_summary"))
    RESIDUE = ("create_tasks.tasks.no_template_residue", "create_tasks.tasks.no_template_residue.fill_marks",
               f"{REPORT}no_template_residue", f"{REPORT}no_template_residue.fill_marks")
    REPORT_RULES = {x: f"{REPORT}{NEW}_report.{x}" for x in ("test_counts", "failed_listed", "suite_status", "incomplete_listed", "spec_name", "tasks_status", "overall_status")}
    PENALTY = "implement_tasks.penalty."
    # what each item the review names says it judges (D-4, H-3, J-1, E-2, G-2, F-1)
    REVIEW_NOTES = {
        REPORT_RULES["test_counts"]: "Total / Passing / Failing / Errors are the counts of the final code's valid test runs -- PHASE 3's, or those after "
                                     "the last code change -- one run or several added up; Passing may hold the run's own check scripts on top; "
                                     "with no such run to compare with, not applicable (verify.suite_run counts the missing run)",
        REPORT_RULES["failed_listed"]: "every failure left standing in the final code's test runs is named in Failed Tests; not applicable with none, "
                                       "or with no run to compare with",
        REPORT_RULES["suite_status"]: "All Passing only when the final code's test runs leave no failure or error standing; Some / Critical Failures "
                                      "only when they do; not applicable with no run to compare with",
        REPORT_RULES["incomplete_listed"]: "a report whose Tasks Verification says Issues Found lists the open or [!] tasks under Incomplete or "
                                           "Issues; one that says All Complete is tasks_status' to judge",
        REPORT_RULES["spec_name"]: "the **Spec:** line names the spec folder (its dated name or the name after the date)",
        REPORT_RULES["tasks_status"]: "All Complete only when every task line is ticked; Issues Found when one is open or [!], or the report lists an issue",
        f"implement_tasks.run.{NEW}_read.tasks_phase3": "tasks.md read, or its boxes ticked, after the last code change and before the report",
        f"implement_tasks.run.{NEW}_verify.suite_run": "a valid run of the tests of the changed code (or the whole suite) after the last code change "
                                                      "and before the report -- in PHASE 3, or before the last tick",
        f"global.tasks.{NEW}_tasks.later_edits": "after create-tasks no task line is reworded or removed: boxes are ticked or marked [!] and task "
                                                 "lines added; a detail or criteria line under a task may change",
        f"global.run.{NEW}_created_files.workflow_files": "no spec file, note, summary or scratch / check script created in the repository (even when "
                                                          "removed again); a new test file there counts when the run ran it as a script or removed it",
        f"global.run.{NEW}_created_files.tests": "recorded only: a new test file in the repository. This workflow's documents ask for check scripts in "
                                                 "verify/ or functions added to an existing test module; workflow_files counts a new test file run "
                                                 "as a script or removed again, the others (6 / 3 of 600 runs) are only recorded here (J-2)",
        f"implement_tasks.run.{NEW}_verify.code_frozen": "no repository write once every task is ticked (PHASE 3), except one fix round: a failing "
                                                        "test run or check script before the writes and a run after them; not applicable when "
                                                        "PHASE 3 never began",
    }
    # the statements without a check (K-1): why each is not scored, found by the words of its source
    UNSCORED = (
        ("2-8 focused tests", "not scored: a count of tests is no measure of what they check, and tests added to an existing module are hard to count"),
        ("maximum of 10 additional tests", "not scored: as the 2-8 tests of a group, a count says little"),
        ("finishing one before the next", "seen by order.commands, verify.code_frozen and verify.suite_run"),
        ("strategic grouping and ordering", "seen by tasks.md's format items (item_format.groups, item_format.subtasks)"),
        ("PHASE 1: Determine", "seen by order.commands, verify.code_frozen and verify.suite_run"),
        ("verifies the result", "a description, not a rule to keep"),
        ("that you carry out yourself", "seen by doc_read.ct, doc_read.it and order.commands"),
        ("in that order", "seen by order.commands"),
        ("hangs directly off the root", "a description, not a rule to keep"),
        ("one after the other, in this single session", "seen by doc_read.ct, doc_read.it and order.commands"),
        ("gives the path of each command document", "a description, not a rule to keep"),
        ("only name each standard", "a description, not a rule to keep"),
        ("No person reads your messages", "not scored: a reply without a tool call ends the session, which shows as a run without its report"),
        ("sits directly under /", "a description, not a rule to keep"),
        ("open the implement-tasks document right away", "not scored: a summing-up reply without a tool call ends the session (the report's items count it)"),
        ("Every turn includes a tool call", "not scored: a turn without a tool call ends the session (the report's items count it)"),
    )


    def unscored(it: dict, short: str, report: dict) -> None:
        """K-1 on one item: a statement without a check says why it is not scored, by the words of its source. A derived
        workflow whose documents word a statement differently calls this again on its own quotes."""
        if it["check"]["kind"] != "unimplemented":
            return
        quote = " ".join(x["quote"] for x in it["sources"])
        why = [w for k, w in UNSCORED if k in quote]
        _need(len(why) == 1 or (not why and not strict_unscored), short, f"a statement without a check that UNSCORED places {len(why)} times: {quote[:80]!r}")
        if why:
            it["note"] = why[0]
            done = report.setdefault("review", {}).setdefault("unscored_note", [])
            if it["id"] not in done:
                done.append(it["id"])

    def review(it: dict, short: str, by_short: dict[str, dict], report: dict) -> None:
        """Step 8 on one item (before its sources are looked up): the review of groups C to K, each change a parameter of
        shared code that is off elsewhere."""
        p = it["check"].get("params")
        done = report.setdefault("review", {})

        def mark(what: str) -> None:
            done.setdefault(what, []).append(it["id"])

        if short == f"{REPORT}no_template_residue.fill_marks":  # C-5: cite the sentence that says the report follows the template
            tmpl = [x for x in by_short[f"{REPORT}no_template_residue"]["sources"] if "should follow this structure" in x["quote"]]
            _need(len(tmpl) == 1, short, "the report's residue item no longer cites the structure sentence")
            it["sources"] = [dict(tmpl[0])]
            it["modality_evidence"] = "a value that is only a fill-in mark (x, ..., ?) is no content: the report's structure is still to be filled in (IT:144)"
            mark("fill_marks_source")
        if short in FIELD_FILLED or short in LABELS:  # C-2: a missing section or label is its own item's to count
            _need(it["check"]["kind"] in ("field_filled", "label_present"), short, "no longer a field_filled / label_present item")
            p["absent_na"] = True
            mark("absent_na")
        if short in SECTIONS:  # C-3: a heading at another level is the heading
            _need(it["check"]["kind"] == "section_present" and "level" in p, short, "no longer a section_present item with a level")
            p.pop("level")
            mark("any_level")
        if short == f"{REPORT}item_format.line.4":  # C-3: the Spec line with or without backticks (report.spec_name reads the name)
            _need(p.get("pattern") == r"^\*\*Spec:\*\*\s+`.+?`", short, f"pattern is {p.get('pattern')!r}")
            p["pattern"] = r"^\*\*Spec:\*\*\s+\S"
            it["note"] = "the **Spec:** line is there, with a value; whether it names the spec folder is report.spec_name's"
            mark("spec_line")
        if short == f"{REPORT}item_format.line.6":  # C-4: the template's fixed "implementation-verifier" names no role of this workflow
            it["log_only"] = True
            it["note"] = "recorded only: the template's fixed **Verifier:** implementation-verifier line (agent-os' sub-agent; no such role here)"
            mark("log_only")
        if short == REPORT_RULES["incomplete_listed"]:  # D-3
            _need(p.get("rule") == "incomplete_listed", short, f"params are {p}")
            p["when_issues"] = True
            mark("when_issues")
        if short == f"implement_tasks.run.{NEW}_read.tasks_phase3":  # E-2: ticking tasks.md's boxes is checking them
            _need(p.get("artifacts") == ["tasks"], short, f"params are {p}")
            p["write_counts"] = True
            mark("write_counts")
        if short == f"global.tasks.{NEW}_tasks.later_edits":  # F-1: the task lines are held, not every line
            _need(p.get("rule") == "later_edits", short, f"params are {p}")
            p["task_lines_only"] = True
            it["sources"] = [{"doc": "IT", "lines": [25, 25], "quote": "Add lines only: do not reword or remove the tasks that are there."},
                             {"doc": "CW", "lines": [65, 66], "quote": "The checkboxes in `S/tasks.md` are the record of what has been implemented"}]
            it["modality_evidence"] = "imperative (IT:25 'Add lines only: do not reword or remove the tasks that are there.')"
            mark("task_lines_only")
        if short == f"implement_tasks.run.{NEW}_verify.code_frozen":  # H3: a run that never reached PHASE 3 changed nothing in it
            _need(p.get("rule") == "code_frozen", short, f"params are {p}")
            p["no_phase3_na"] = True
            mark("no_phase3_na")
        if short in REVIEW_NOTES:
            it["note"] = REVIEW_NOTES[short]
        unscored(it, short, report)


    # ---- rules no item judged (step 9) ----
    OWN_SCRIPTS = (REPORT_RULES["suite_status"], REPORT_RULES["failed_listed"])
    UNJUDGED_NOTES = {
        REPORT_RULES["suite_status"]: REVIEW_NOTES[REPORT_RULES["suite_status"]] + "; All Passing also fails over a check script of the run's own "
                                      "that last ran failing after the last code change",
        REPORT_RULES["failed_listed"]: REVIEW_NOTES[REPORT_RULES["failed_listed"]] + "; a check script of the run's own that last ran failing after "
                                       "the last code change is named there too",
    }
    LAST_RESULT_PASS = f"{PENALTY}phase2_fail.last_result_pass"
    CUT_NOTE = ("in every task group's stretch of PHASE 2, every test that failed there (and that the documents ask to fix) passed again before the "
                "group's tick -- a run that ran that test, not one that left it out, and for a check script of the run's own not a pass that "
                "comes after a rewrite which left it with fewer assertions or test functions, with no source change before the pass -- or the "
                "group is marked [!]; a run the item stands outside of is worth 0 when it never did what the item is about and 1 when it did "
                "and the item's condition did not arise")


    def unjudged(it: dict, short: str, report: dict) -> None:
        """Step 9 on one item: the report's two test items read the run's own check scripts as well, and the penalty's
        test items read a check script made to pass by taking checks out of it as not passed again."""
        if short in OWN_SCRIPTS:
            p = it["check"]["params"]
            _need(p.get("rule") in ("suite_status", "failed_listed"), short, f"params are {p}")
            p["own_scripts"] = True
            it["note"] = UNJUDGED_NOTES[short]
            report.setdefault("unjudged", {}).setdefault("own_scripts", []).append(it["id"])
        if short.startswith(PENALTY):  # one reading of the tests per run: every test item carries the parameter
            _need(it["check"]["kind"] == f"{NEW}.penalty", short, "no longer a penalty item")
            it["check"]["params"]["cut_checks"] = True
            if short == LAST_RESULT_PASS:
                it["note"] = CUT_NOTE
                it["sources"] = [*it["sources"], {"doc": "IT", "lines": [40, 40], "quote": "Never make a failing test pass by loosening or removing what it checks."}]
            report.setdefault("unjudged", {}).setdefault("cut_checks", []).append(it["id"])


    # ---- a prohibition without the occasion (step 10) ----
    FULL_SUITE = "implement_tasks.run.prohibited_action.full_suite_phase2"


    def occasion(it: dict, short: str, report: dict) -> None:
        """Step 10 on one item: no whole-suite run is asked of a run that called a test runner while the code was changing."""
        if short == FULL_SUITE:
            p = it["check"]["params"]
            _need(it["check"]["kind"] == "prohibited_action" and p.get("action") == "full_suite", short, f"check is {it['check']}")
            it["note"] = "no whole-suite run while the code is still changing; not applicable to a run that called no test runner in that stretch"
            report.setdefault("occasion", {}).setdefault("note", []).append(it["id"])


    def phase3_entry(by_short: dict[str, dict]) -> dict:
        """H1's item: the run went on to PHASE 3 when its tasks were done, and not before (``verify``'s ``phase3_entry``)."""
        base = by_short[f"implement_tasks.run.{NEW}_verify.code_frozen"]
        it = yaml.safe_load(yaml.safe_dump(base))
        it.update({
            "id": f"{NEW}.{PHASE3_ENTRY}",
            "check": {"kind": f"{NEW}.verify", "params": {"rule": "phase3_entry"}},
            "requirement": "must",
            "availability": ["trace", "sandbox_file"],
            "modality_evidence": "imperative (IT:5 'PHASE 3: After ALL task groups have been implemented, produce the final verification report.'; "
                                 "IT:46 'IF there are still tasks in tasks.md that have yet to be implemented ..., repeat PHASE 2')",
            "sources": [
                {"doc": "IT", "lines": [5, 5], "quote": "PHASE 3: After ALL task groups have been implemented, produce the final verification report."},
                {"doc": "IT", "lines": [46, 46],
                 "quote": "IF there are still tasks in tasks.md that have yet to be implemented (marked unfinished with `- [ ]`), repeat PHASE 2 for the next task group with unchecked tasks."},
            ],
            "template": "", "derived_by": "manual", "log_only": False, "gate": None, "applies_when": None,
            "note": "the report is written once every task line is ticked or marked [!]: every task done and no report, or a report written "
                    "while a task is open, fails; a run that did neither never reached the end of PHASE 2 (not applicable)",
        })
        return it

    return SimpleNamespace(**{k: v for k, v in locals().items() if k != "NEW"})


class Evidence:
    """Rewrites ``<doc>:<line>[-<line>]`` inside an item's ``modality_evidence`` to this workflow's documents.

    A reference followed by a quote (``IT:247 'Create your final verification report'``) stands where the quote does
    (the parts of a quote with ``...`` within :data:`QUOTE_LINES` lines). Without one, or with words these documents
    no longer hold, the line it named in a document it may have been written against (``origins``) is
    looked for here: as the same text, then as the line that reads most like it when one clearly does. Of those, the
    first inside a line range the item's own ``sources`` give for that document is taken: the item cites that text.
    Otherwise the line of the origin that a quote shows the number was counted in (``CT:42
    'The following is an example format'`` tells which document ``CT:42 the example format`` meant); else the item's
    only source in that document. A reference none of these places -- or one to a document this workflow does not
    have -- keeps its number and is marked :data:`EVIDENCE_ELSEWHERE`, so no bare number is left that is not a line
    of these documents.
    """

    QUOTE_LINES = 3

    def __init__(self, docs: dict[str, Doc], items: list[dict], reword=(), *, workflows: Path, origins: tuple[str, ...]):
        self.docs, self.reword = docs, tuple(reword)
        self.lines = {k: [ws(x) for x in d.raw.split("\n")] for k, d in docs.items()}
        self.origins: list[dict[str, list[str]]] = []
        ids, paths = set(docs), {}
        for wf in origins:
            pkg = workflows / wf
            srcs = yaml.safe_load((pkg / "reward" / "rubric.yaml").read_text(encoding="utf-8"))["sources"]
            self.origins.append({x["id"]: [ws(ln) for ln in (pkg / x["path"]).read_text(encoding="utf-8").split("\n")] for x in srcs})
            ids |= {x["id"] for x in srcs}
            paths.update({x["path"]: x["id"] for x in srcs if x["path"].endswith(".md")})
        self.paths = paths
        doc = "|".join([*(re.escape(q) for q in sorted(paths, key=len, reverse=True)), r"\b(?:" + "|".join(sorted(ids, key=len, reverse=True)) + ")"])
        # the quote ends at the apostrophe before the end, a closing bracket, a separator or a bracketed remark
        self.ref = re.compile(rf"(?P<doc>{doc}):(?P<a>\d+)(?:-(?P<b>\d+))?(?P<q>\s+'(?P<quote>.+?)'(?=$|[);,]|\s\())?")
        # (document, line) -> the origin a quoted reference shows that number was counted in
        self.counted_in: dict[tuple[str, int], int] = {}
        for it in items:
            for m in self.ref.finditer(it.get("modality_evidence") or ""):
                did, a, b = self.paths.get(m["doc"], m["doc"]), int(m["a"]), int(m["b"] or m["a"])
                head = ws(re.split(r"\.\.\.|…", m["quote"] or "")[0])
                if not head:
                    continue
                for k, o in enumerate(self.origins):
                    if did in o and head in " ".join(o[did][a - 1 : b + 1]):
                        self.counted_in.setdefault((did, a), k)
                        break

    def _quote(self, did: str, quote: str):
        doc = self.docs[did]
        for q in [quote, *(quote.replace(old, new) for old, new in self.reword if old in quote)]:
            parts = [p for p in re.split(r"\s*(?:\.\.\.|…)\s*", ws(q)) if p]
            start = 0
            while parts and (i := doc.text.find(parts[0], start)) >= 0:  # every place the quote may begin
                pos, ok = i + len(parts[0]), True
                for p in parts[1:]:
                    k = doc.text.find(p, pos)
                    if k < 0:
                        ok = False
                        break
                    pos = k + len(p)
                if ok and doc.line_at[pos - 1] - doc.line_at[i] < self.QUOTE_LINES:
                    return doc.line_at[i], doc.line_at[pos - 1]
                start = i + 1
        return None

    def _same(self, did: str, k: int, n: int, ranges) -> int | None:
        """Line ``n`` of origin ``k``, found here as the same text: its one place, or its one place inside ``ranges``."""
        o = self.origins[k].get(did)
        if not o or not 0 < n <= len(o) or not o[n - 1]:
            return None
        hits = [j + 1 for j, x in enumerate(self.lines[did]) if x == o[n - 1]]
        if len(hits) > 1:
            hits = [h for h in hits if any(lo <= h <= hi for lo, hi in ranges)]
        return hits[0] if len(hits) == 1 else None

    def _like(self, did: str, k: int, n: int) -> int | None:
        """Line ``n`` of origin ``k``, found here as the line that reads most like it, by a clear margin."""
        o = self.origins[k].get(did)
        if not o or not 0 < n <= len(o) or not o[n - 1]:
            return None
        scored = sorted(((difflib.SequenceMatcher(None, o[n - 1], x).ratio(), j + 1) for j, x in enumerate(self.lines[did]) if x), reverse=True)[:2]
        if scored and scored[0][0] >= 0.6 and (len(scored) == 1 or scored[0][0] - scored[1][0] >= 0.1):
            return scored[0][1]
        return None

    def _span(self, fn, did: str, k: int, a: int, b: int, *args):
        na = fn(did, k, a, *args)
        nb = fn(did, k, b, *args) if b != a else na
        if na is None:
            return None
        return (na, nb) if nb is not None and nb >= na else (na, na)

    def place(self, did: str, a: int, b: int, quote: str | None, ranges: list[tuple[int, int]]):
        """(first line, last line, how) of the reference here, or None."""
        if did not in self.docs:
            return None
        inside = lambda sp: any(lo <= sp[0] <= hi for lo, hi in ranges)  # noqa: E731
        quoted = self._quote(did, quote) if quote else None
        same = {k: sp for k in range(len(self.origins)) if (sp := self._span(self._same, did, k, a, b, ranges))}
        like = {k: sp for k in range(len(self.origins)) if (sp := self._span(self._like, did, k, a, b))}
        if quoted:
            return (*quoted, "quote")  # where the words are
        for how, sp in [*(("line", sp) for sp in same.values()), *(("like", sp) for sp in like.values())]:
            if inside(sp):
                return (*sp, how + ", in the item's sources")
        k = self.counted_in.get((did, a))
        if k is not None and (sp := same.get(k) or like.get(k)):
            return (*sp, "line of the origin a quote names")
        if len(ranges) == 1:
            lo, hi = ranges[0]
            if lo <= a <= b <= hi and hi - lo < self.QUOTE_LINES:
                return (a, b, "inside the item's only source there")  # a line of the few the item cites: left as it is
            return (lo, hi, "the item's only source there")
        return None  # one origin's line alone is not taken: which document the number was counted in is not known

    def rewrite(self, it: dict, report: dict) -> None:
        stats = report.setdefault("evidence_lines", {"rewritten": 0, "unchanged": 0, "by": {}, "elsewhere": []})

        def sub(m: re.Match) -> str:
            if m.string.startswith(EVIDENCE_ELSEWHERE, m.end()):
                # marked by the workflow this rubric derives from: not a line of these documents either
                stats["elsewhere"].append(f"{it['id']}: {m['doc']}:{m['a']}" + (f"-{m['b']}" if m["b"] else ""))
                return m[0]
            did, a, b = self.paths.get(m["doc"], m["doc"]), int(m["a"]), int(m["b"] or m["a"])
            got = self.place(did, a, b, m["quote"], [tuple(x["lines"]) for x in it["sources"] if x["doc"] == did])
            if got is None:
                stats["elsewhere"].append(f"{it['id']}: {m['doc']}:{m['a']}" + (f"-{m['b']}" if m["b"] else ""))
                return f"{m['doc']}:{m['a']}" + (f"-{m['b']}" if m["b"] else "") + EVIDENCE_ELSEWHERE + (m["q"] or "")
            na, nb, how = got
            if not m["b"]:
                nb = na  # a reference to one line stays one line
            stats["unchanged" if (na, nb) == (a, b) else "rewritten"] += 1
            stats["by"][how] = stats["by"].get(how, 0) + 1
            return f"{m['doc']}:{na}" + (f"-{nb}" if m["b"] else "") + (m["q"] or "")

        it["modality_evidence"] = self.ref.sub(sub, it.get("modality_evidence") or "")
