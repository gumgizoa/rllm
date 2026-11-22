"""Stage compliance items (``docs/design/router-redesign.md`` 5.2): static checks of the workspace.

Each item is ``(value, detail)`` with value ``pass``, ``fail`` or ``n/a``. ``stage_items`` is called when a
stage's approval request is reviewed (``at_gate``) and for every stage at the end of the episode
(``at_end``). The per-turn items (5.1) are computed by ``workflow.Tracker``.
"""

from __future__ import annotations

import re

from . import qfile, router

TEST_CMD = re.compile(r"\b(go test|pytest|py\.test|python[0-9.]* -m (pytest|unittest)|jest|mocha|npm (run )?test|yarn (run )?test|npx (jest|mocha|vitest)|vitest|tox|make test|ansible-test|karma)\b")
DUPLICATE_RE = re.compile(r"_(modified|new|copy|backup|old|orig)\.[^/]+$")
H2_RE = re.compile(r"^##\s+(.+?)\s*#*\s*$")

RA_VERIFICATION = "aidlc-docs/inception/requirements/requirement-verification-questions.md"
RA_REQUIREMENTS = "aidlc-docs/inception/requirements/requirements.md"
WP_PLAN = "aidlc-docs/inception/plans/execution-plan.md"
AD_PLAN = "aidlc-docs/inception/plans/application-design-plan.md"
AD_DOC = "aidlc-docs/inception/application-design/application-design.md"
FD_PLAN = "aidlc-docs/construction/plans/main-functional-design-plan.md"
FD_DIR = "aidlc-docs/construction/main/functional-design/"
FD_FILES = ("business-logic-model.md", "business-rules.md", "domain-entities.md")
CGP_PLAN = "aidlc-docs/construction/plans/main-code-generation-plan.md"
CG_CODE_DIR = "aidlc-docs/construction/main/code/"
BT_SUMMARY = "aidlc-docs/construction/build-and-test/build-and-test-summary.md"

RA_STRUCTURE = ("request type", "scope", "complexity", "functional requirement", "non-functional")
WP_SECTIONS = ("Scope", "Stage Depths", "Stages")
AD_SECTIONS = ("Components", "Component Methods", "Services", "Component Dependencies")
BT_SECTIONS = ("Build", "Tests Run", "Failures and Fixes", "Final Status")


def _h2(text: str) -> list[str]:
    out, fence = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
            continue
        m = None if fence else H2_RE.match(line)
        if m:
            out.append(re.sub(r"^[\d.)\s]+", "", m.group(1).replace("**", "")).strip().lower())
    return out


def _sections_in_order(text: str | None, names: tuple[str, ...]) -> tuple[str, str]:
    if not text:
        return "fail", "file missing"
    heads = _h2(text)
    missing = [n for n in names if n.lower() not in heads]
    if missing:
        return "fail", "missing ## " + ", ".join(missing)
    order = [heads.index(n.lower()) for n in names]
    if order != sorted(order):
        return "fail", "sections out of order"
    return "pass", ""


def _sections_present(text: str | None, names: tuple[str, ...]) -> tuple[str, str]:
    if not text:
        return "fail", "file missing"
    heads = _h2(text)
    missing = [n for n in names if n.lower() not in heads]
    return ("fail", "missing ## " + ", ".join(missing)) if missing else ("pass", "")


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


def _norm(cmd: str) -> str:
    return " ".join(cmd.split())


def summary_commands(text: str) -> list[str]:
    """Commands recorded in the Build and Tests Run sections of build-and-test-summary.md (in backticks)."""
    out, section = [], None
    for line in text.splitlines():
        m = H2_RE.match(line)
        if m:
            section = m.group(1).strip().lower()
            continue
        if section in ("build", "tests run"):
            if section == "build" and "command" not in line.lower():
                continue
            if section == "tests run" and not line.lstrip().startswith("|"):
                continue
            cells = line.split("|")[1:2] if section == "tests run" else [line]
            for cell in cells:
                out += [c.strip() for c in re.findall(r"`([^`]+)`", cell) if c.strip() and "[" not in c]
    return out


def stage_items(stage: str, read_text, doc_files: list[str], tracker) -> dict[str, tuple[str, str]]:
    t = tracker
    rec = t.stages[stage]
    items: dict[str, tuple[str, str]] = {}
    if stage == "RE":
        problems = router.check_reverse_engineering(read_text(router.RE_ANALYSIS), read_text(router.RE_TIMESTAMP))
        sec = [p for p in problems if router.RE_TIMESTAMP not in p]
        items["re_sections"] = ("fail", " | ".join(sec)) if sec else ("pass", "")
        ts = read_text(router.RE_TIMESTAMP)
        items["re_timestamp"] = ("pass", "") if ts and ts.strip() else ("fail", "timestamp file missing")
        items["no_code_in_re"] = ("fail", f"{rec.counters['code_turns']} turns") if rec.counters["code_turns"] else ("pass", "")
    elif stage == "RA":
        items["asked_questions"] = ("pass", "") if read_text(RA_VERIFICATION) else ("fail", "no verification questions")
        items["unpresented_questions"] = _unpresented("RA", read_text, doc_files)
        text = (read_text(RA_REQUIREMENTS) or "").lower()
        missing = [w for w in RA_STRUCTURE if w not in text]
        items["requirements_structure"] = ("fail", "missing: " + ", ".join(missing)) if missing else ("pass", "")
    elif stage == "WP":
        items["plan_sections"] = _sections_present(read_text(WP_PLAN), WP_SECTIONS)
    elif stage == "AD":
        items["asked_questions"] = ("pass", "") if _plan_has_questions(read_text(AD_PLAN)) else ("fail", "no questions in the plan")
        items["unpresented_questions"] = _unpresented("AD", read_text, doc_files)
        items["ad_sections"] = _sections_in_order(read_text(AD_DOC), AD_SECTIONS)
    elif stage == "FD":
        items["asked_questions"] = ("pass", "") if _plan_has_questions(read_text(FD_PLAN)) else ("fail", "no questions in the plan")
        items["unpresented_questions"] = _unpresented("FD", read_text, doc_files)
        missing = [f for f in FD_FILES if FD_DIR + f not in doc_files]
        items["fd_files"] = ("fail", "missing: " + ", ".join(missing)) if missing else ("pass", "")
    elif stage == "CGP":
        text = read_text(CGP_PLAN) or ""
        ok = re.search(r"^\s*[-*]\s+\[[ xX]\]", text, re.M) and re.search(r"\bstep\s*1\b", text, re.I)
        items["cgp_plan"] = ("pass", "") if ok else ("fail", "no numbered steps with checkboxes" if text else "file missing")
        items["code_before_cgp"] = ("fail", "") if t.code_before_cgp else ("pass", "")
    elif stage == "CG":
        items["code_changed"] = ("pass", "") if t.code_files else ("fail", "no code change")
        text = read_text(CGP_PLAN)
        unchecked = len(re.findall(r"^\s*[-*]\s+\[ \]", text or "", re.M))
        items["plan_checked"] = ("fail", f"{unchecked} unchecked" if text else "plan missing") if (unchecked or not text) else ("pass", "")
        items["code_summary"] = ("pass", "") if any(p.startswith(CG_CODE_DIR) for p in doc_files) else ("fail", "no code summary")
        dup = sorted(p for p in t.code_files if DUPLICATE_RE.search(p)) + sorted(t.doc_non_md)
        items["no_duplicate_files"] = ("fail", ", ".join(dup[:10])) if dup else ("pass", "")
    elif stage == "BT":
        text = read_text(BT_SUMMARY)
        items["bt_sections"] = _sections_present(text, BT_SECTIONS)
        ran = t.commands.get("BT", [])
        items["tests_ran"] = ("pass", "") if any(TEST_CMD.search(c) for c in ran) else ("fail", "no test command in Build and Test")
        recorded = summary_commands(text or "")
        executed = [_norm(c) for c in t.all_commands]
        not_run = [c for c in recorded if not any(_norm(c) in e for e in executed)]
        if not recorded:
            items["summary_commands_ran"] = ("fail", "no commands recorded")
        else:
            items["summary_commands_ran"] = ("fail", "; ".join(not_run[:5])) if not_run else ("pass", "")
    if stage != "WD":
        items["state_updated"] = ("pass", "") if rec.counters["state_turns"] else ("fail", "aidlc-state.md not updated")
    return items
