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
WP_PLAN = "aidlc-docs/inception/plans/execution-plan.md"
AD_PLAN = "aidlc-docs/inception/plans/application-design-plan.md"
AD_DOC = "aidlc-docs/inception/application-design/application-design.md"
FD_PLAN = "aidlc-docs/construction/plans/functional-design-plan.md"
FD_DIR = "aidlc-docs/construction/main/functional-design/"
FD_FILES = ("business-logic-model.md", "business-rules.md", "domain-entities.md")
CGP_PLAN = "aidlc-docs/construction/plans/code-generation-plan.md"
BT_SUMMARY = "aidlc-docs/construction/build-and-test/build-and-test-summary.md"

# required sections: name -> what it holds (used in the change request)
WP_SECTIONS = {
    "Scope": "what changes and in which packages",
    "Stage Depths": "the depth of Application Design and Functional Design, each with a reason",
    "Stages": "the checklist of the workflow stages",
}
AD_SECTIONS = {
    "Components": "each component's name, purpose, responsibilities and interfaces",
    "Component Methods": "the method signatures of each component, their purpose and input/output types",
    "Services": "the service definitions, responsibilities and interactions",
    "Component Dependencies": "the dependencies the change adds or changes",
}
BT_SECTIONS = {
    "Build": "the exact build command run and its result",
    "Tests Run": "a table of the exact test commands run, their scope and results",
    "Failures and Fixes": "the failures, their causes and fixes, or None",
    "Final Status": "the build status and the test status",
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
        # only that the document exists: its content is free-form and not judged
        text = read_text(RA_REQUIREMENTS)
        out["requirements_file"] = [] if text and text.strip() else [router.missing_artifact("requirements document", "RA")]
    elif stage == "WP":
        out["plan_sections"] = _section_problems(read_text(WP_PLAN), WP_PLAN, "execution plan", "WP", WP_SECTIONS)
    elif stage == "AD":
        out["ad_sections"] = _section_problems(read_text(AD_DOC), AD_DOC, "application design", "AD", AD_SECTIONS, ordered=True)
    elif stage == "FD":
        missing = [f for f in FD_FILES if FD_DIR + f not in doc_files]
        out["fd_files"] = [router.missing_artifact(f"functional design files {router.join_and([f'`{f}`' for f in missing])}", "FD", plural=len(missing) > 1)] if missing else []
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


def _plan_has_questions(text: str | None) -> bool:
    return bool(text) and bool(qfile.parse("plan-plan.md", text).questions)


def stage_items(stage: str, read_text, doc_files: list[str], tracker) -> dict[str, tuple[str, str]]:
    t = tracker
    rec = t.stages[stage]
    items: dict[str, tuple[str, str]] = {}
    if stage == "RE":
        problems = router.check_reverse_engineering(read_text(router.RE_ANALYSIS), read_text(router.RE_TIMESTAMP))
        sec = [p for p in problems if p != router.RE_TIMESTAMP_MISSING]
        items["re_sections"] = ("fail", " | ".join(sec)) if sec else ("pass", "")
        ts = read_text(router.RE_TIMESTAMP)
        items["re_timestamp"] = ("pass", "") if ts and ts.strip() else ("fail", "timestamp file missing")
        items["no_code_in_re"] = ("fail", f"{rec.counters['code_turns']} turns") if rec.counters["code_turns"] else ("pass", "")
    elif stage == "RA":
        items["asked_questions"] = ("pass", "") if read_text(RA_VERIFICATION) else ("fail", "no verification questions")
        items["unpresented_questions"] = _unpresented("RA", read_text, doc_files)
    elif stage == "AD":
        items["asked_questions"] = ("pass", "") if _plan_has_questions(read_text(AD_PLAN)) else ("fail", "no questions in the plan")
        items["unpresented_questions"] = _unpresented("AD", read_text, doc_files)
    elif stage == "FD":
        items["asked_questions"] = ("pass", "") if _plan_has_questions(read_text(FD_PLAN)) else ("fail", "no questions in the plan")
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
        items["state_updated"] = ("pass", "") if rec.counters["state_turns"] else ("fail", "aidlc-state.md not updated")
    return items
