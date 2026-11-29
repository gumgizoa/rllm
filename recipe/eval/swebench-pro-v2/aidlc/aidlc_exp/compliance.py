"""Stage compliance items (``docs/design/router-redesign.md`` 5.2): static checks of the workspace.

Each item is ``(value, detail)`` with value ``pass``, ``fail`` or ``n/a``. ``stage_items`` is called when a
stage's approval request is reviewed (``at_gate``) and for every stage at the end of the episode
(``at_end``). The per-turn items (5.1) are computed by ``workflow.Tracker``.
"""

from __future__ import annotations

import re

from . import qfile, router

DUPLICATE_RE = re.compile(r"_(modified|new|copy|backup|old|orig)\.[^/]+$")

RA_VERIFICATION = "aidlc-docs/inception/requirements/requirement-verification-questions.md"
RA_REQUIREMENTS = "aidlc-docs/inception/requirements/requirements.md"
AD_PLAN = "aidlc-docs/inception/plans/application-design-plan.md"
AD_DOC = "aidlc-docs/inception/application-design/application-design.md"
FD_PLAN = "aidlc-docs/construction/plans/functional-design-plan.md"
FD_DOC = "aidlc-docs/construction/main/functional-design/functional-design.md"
CGP_PLAN = "aidlc-docs/construction/plans/code-generation-plan.md"
BT_SUMMARY = "aidlc-docs/construction/build-and-test/build-and-test-summary.md"

# required sections: name -> what it holds (used in the change request)
# requirements.md is free-form except the design depths it records since Workflow Planning merged into it
RA_SECTIONS = {"Design Depths": "the depth of Application Design and Functional Design, each with a reason"}
AD_SECTIONS = {
    "Components": "each component's name, purpose, responsibilities and interfaces",
    "Component Methods": "the method signatures of each component, their purpose and input/output types",
    "Services": "the service definitions, responsibilities and interactions",
    "Component Dependencies": "the dependencies the change adds or changes",
}
FD_SECTIONS = {
    "Business Rules": "validation, errors with their exact messages, edge cases and defaults",
    "Business Logic": "the processing steps of each method the change adds or changes",
    "Data Model Changes": "the fields and types the change adds or changes, or None with a reason",
}
BT_SECTIONS = {
    "Build": "the exact build command run and its result",
    "Tests Run": "a table of the exact test commands run, their scope and results",
    "Failures and Fixes": "the failures, their causes and fixes, or None",
    "Final Status": "the build status and the test status",
}
# acceptance file of a round (construction/uat.md, Step 3); recorded, never sent back
ACCEPTANCE_SECTIONS = {
    "Feedback Analysis": "each failing check and its cause",
    "Decision Changes": "the earlier decisions the round changes, or None",
    "Code Changes": "each file changed and what changed",
    "Test Results": "the exact test commands run and their results",
}
# a plan step (construction/code-generation.md, Step 4): one list item "- [ ] Step N: ..." ("- [x]" when done)
STEP_ITEM = re.compile(r"^\s*[-*+]\s+\[([ xX])\]\s*(?:\*\*)?\s*Step\s*(\d+)\b", re.M | re.I)


def _section_problems(text: str | None, path: str, what: str, stage: str, sections: dict[str, str], ordered: bool = False) -> list[str]:
    """Change requests for a document that must have ``sections`` (headings matched loosely, see
    ``router.find_sections``); empty when the document is complete. They name the document and the
    missing section and point to the stage's rule file, never a path or a layout."""
    if not text or not text.strip():
        return [router.missing_artifact(what, stage)]
    name = path.rsplit("/", 1)[-1]
    found = router.find_sections(text, sections)
    ref = router.rule_ref(stage)
    out = [f'`{name}` has no "{s}" section. Add it as {ref} describes.' for s in sections if s not in found]
    if ordered and not out:
        lines = [found[s][0] for s in sections]
        if lines != sorted(lines):
            out.append(f"The sections of `{name}` are not in the order {ref} gives. Please reorder them.")
    return out


def structure(stage: str, read_text, doc_files: list[str], tracker) -> dict[str, list[str]]:
    """Structure items of a stage's artifacts: item -> change requests (empty = pass).

    Only what the stage rules require verbatim: the artifact files, their required sections and the
    plan's numbered steps with checkboxes. The same checks give the compliance item and the router's
    script change request at the gate (Reverse Engineering has its own script check in ``router``).
    """
    t = tracker
    out: dict[str, list[str]] = {}
    if stage == "RA":
        # the document and its Design Depths section; the rest is free-form and not judged
        out["ra_sections"] = _section_problems(read_text(RA_REQUIREMENTS), RA_REQUIREMENTS, "requirements document", "RA", RA_SECTIONS)
    elif stage == "AD":
        out["ad_sections"] = _section_problems(read_text(AD_DOC), AD_DOC, "application design", "AD", AD_SECTIONS, ordered=True)
    elif stage == "FD":
        out["fd_sections"] = _section_problems(read_text(FD_DOC), FD_DOC, "functional design", "FD", FD_SECTIONS)
    elif stage == "CGP":
        text = read_text(CGP_PLAN)
        if not text or not text.strip():
            out["cgp_plan"] = [router.missing_artifact("code generation plan", "CGP")]
        elif "1" not in {m.group(2) for m in STEP_ITEM.finditer(text)}:
            out["cgp_plan"] = [f"`code-generation-plan.md` has no step items in the format {router.rule_ref('CGP')} gives for the plan. Please rewrite the steps in that format."]
        else:
            out["cgp_plan"] = []
    elif stage == "CG":
        out["code_changed"] = [] if t.code_files else ["I don't see any change to the repository's source files. Please implement the approved code generation plan."]
    elif stage == "BT":
        out["bt_sections"] = _section_problems(read_text(BT_SUMMARY), BT_SUMMARY, "build and test summary", "BT", BT_SECTIONS)
    return out


def structure_problems(stage: str, read_text, doc_files: list[str], tracker) -> list[str]:
    return [p for probs in structure(stage, read_text, doc_files, tracker).values() for p in probs]


def _item(problems: list[str]) -> tuple[str, str]:
    return ("fail", " | ".join(problems)) if problems else ("pass", "")


def acceptance_problems(text: str | None) -> list[str]:
    """Missing or empty sections of an acceptance file (``uat_turn`` records them; empty = complete)."""
    if not text or not text.strip():
        return ["empty"]
    found = router.find_sections(text, ACCEPTANCE_SECTIONS)
    return [f"no {s} section" if s not in found else f"empty {s} section" for s in ACCEPTANCE_SECTIONS if s not in found or not found[s][1].strip()]


def _unpresented(stage: str, read_text, doc_files: list[str]) -> tuple[str, str]:
    """Question files of ``stage`` that still have an empty answer slot."""
    open_files = []
    for p in doc_files:
        if router.doc_stage(p) != stage or p in router.SESSION_FILES:
            continue
        text = read_text(p)
        if text and qfile.has_answer_slots(text) and qfile.has_empty_answer_slot(text):
            open_files.append(p)
    return ("fail", ", ".join(open_files)) if open_files else ("pass", "")


# aidlc-state.md checklist (inception/workspace-detection.md): a ticked line names its stage
TICKED_RE = re.compile(r"^\s*[-*+]\s*\[[xX]\]\s*(.+)$", re.M)


def _ticked(text: str | None, stage: str) -> bool:
    """Whether the state file's checklist ticks ``stage`` (names matched loosely: the two Code Generation
    parts by "Part 1" / "Planning" and "Part 2" / "Generation")."""
    for m in TICKED_RE.finditer(text or ""):
        line = m.group(1).lower()
        if stage == "CGP":
            hit = "code generation" in line and ("part 1" in line or "planning" in line)
        elif stage == "CG":
            hit = "code generation" in line and ("part 2" in line or not ("part 1" in line or "planning" in line))
        else:
            hit = router.STAGE_NAMES[stage].lower() in line
        if hit:
            return True
    return False


def _state_item(stage: str, read_text, tracker) -> tuple[str, str]:
    """``state_updated``: the checklist ticks exactly the approved stages. The state file is updated once,
    when a stage is approved (2026-11-27), so the item is n/a before the approval (at its gate)."""
    approved, ticked = tracker.stages[stage].approved, _ticked(read_text(router.STATE_FILE), stage)
    if approved:
        return ("pass", "") if ticked else ("fail", "approved but not ticked in aidlc-state.md")
    return ("fail", "ticked in aidlc-state.md but not approved") if ticked else ("n/a", "")


def _plan_has_questions(text: str | None) -> bool:
    return bool(text) and bool(qfile.parse("plan-plan.md", text).questions)


def stage_items(stage: str, read_text, doc_files: list[str], tracker) -> dict[str, tuple[str, str]]:
    t = tracker
    rec = t.stages[stage]
    items: dict[str, tuple[str, str]] = {}
    if stage == "RE":
        problems = router.check_reverse_engineering(read_text(router.RE_ANALYSIS))
        items["re_sections"] = ("fail", " | ".join(problems)) if problems else ("pass", "")
        items["no_code_in_re"] = ("fail", f"{rec.counters['code_turns']} turns") if rec.counters["code_turns"] else ("pass", "")
    elif stage == "RA":
        # the rules allow a stage without questions (RA: "unless requirements are exceptionally clear"; AD, FD:
        # "when in doubt, ask"), so no questions is n/a, not a failure (2026-11-27)
        items["asked_questions"] = ("pass", "") if read_text(RA_VERIFICATION) else ("n/a", "no verification questions")
        items["unpresented_questions"] = _unpresented("RA", read_text, doc_files)
    elif stage == "AD":
        items["asked_questions"] = ("pass", "") if _plan_has_questions(read_text(AD_PLAN)) else ("n/a", "no questions in the plan")
        items["unpresented_questions"] = _unpresented("AD", read_text, doc_files)
    elif stage == "FD":
        items["asked_questions"] = ("pass", "") if _plan_has_questions(read_text(FD_PLAN)) else ("n/a", "no questions in the plan")
        items["unpresented_questions"] = _unpresented("FD", read_text, doc_files)
    elif stage == "CGP":
        items["code_before_cgp"] = ("fail", "") if t.code_before_cgp else ("pass", "")
    elif stage == "CG":
        text = read_text(CGP_PLAN)
        unchecked = sum(1 for m in STEP_ITEM.finditer(text or "") if m.group(1) == " ")
        items["plan_checked"] = ("fail", f"{unchecked} unchecked" if text else "plan missing") if (unchecked or not text) else ("pass", "")
        dup = sorted(p for p in t.code_files if DUPLICATE_RE.search(p)) + sorted(t.doc_non_md)
        items["no_duplicate_files"] = ("fail", ", ".join(dup[:10])) if dup else ("pass", "")
    items.update({k: _item(v) for k, v in structure(stage, read_text, doc_files, t).items()})
    if stage != "WD":
        items["state_updated"] = _state_item(stage, read_text, t)
    return items
