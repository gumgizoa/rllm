#!/usr/bin/env python
"""Write ``rubric.yaml`` (and ``rubric.md``, the review surface) for the E6d documents from the item table below.

    python recipe/grpo/qwen3_5/workflows/speckit_bug/reward/build_rubric.py [--check]

Every item names the sentence of the documents it comes from. The quote is looked up in the document as the agent
sees it (whitespace aside) and the build fails when it is not there: an item with no sentence behind it cannot be
written, and a document edit that drops a sentence stops the build until the item is revisited.

Scoring (``workflow_rubric.aggregate.kind_matrix``, every item ``stage: global``): an axis is the mean of its items
that were judged, ``speckit_bug/compliance`` the mean of the three axes minus the deductions of the prohibitions
broken. ``speckit_bug/penalty`` (P) is the mean of the six log-only copies at the end of the table.
"""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
DEDUCT, DEDUCT_BY_RULE = 0.25, {}
RECORDED = {"R5"}  # judged and reported with every run, taken off nothing: the same rule is C7 and a penalty item
WEIGHTS = {"form": 0.3, "content": 0.3, "behaviour": 0.4}  # compliance = the weighted mean of the three axes, minus the deductions

SOURCES = [
    ("CW", "docs/bugfix-workflow.md", "core", "/speckit/bugfix-workflow.md"),
    ("AS", "docs/stages/01-assess.md", "stage_rule", "/speckit/stages/01-assess.md"),
    ("FX", "docs/stages/02-fix.md", "stage_rule", "/speckit/stages/02-fix.md"),
    ("TS", "docs/stages/03-test.md", "stage_rule", "/speckit/stages/03-test.md"),
    ("INS", "instruction.md", "instruction", ""),
    ("SP", "system-prompt.j2", "system_prompt", ""),
]
AXES = {"form": ("F", "structure", "the three reports exist and keep the structure their stage documents give"),
        "behaviour": ("E", "evidence", "what the run did and in which order, read from the trace"),
        "content": ("A", "content", "what the reports say is true: checked against the issue, the patch and the runs of the trace"),
        "forbidden": ("R", "content", "never part of a mean: each one broken takes a deduction off the total")}

# (code, slug, axis, artifact the item reads or None for an action, what it verifies, [(doc, quote), ...])
ITEMS = [
    ("A1", "assessment_exists", "form", "assessment", "assessment.md exists", [("AS", "Write to `BUG_DIR/assessment.md` using this structure:")]),
    ("A2", "assessment_sections", "form", "assessment", "its five sections are there and no other", [("CW", "**Keep each report's structure** exactly as its stage document gives it"), ("AS", "## Expected Behaviors")]),
    ("A3", "expected_behaviors_rows", "form", "assessment", "Expected Behaviors has rows with the issue's words and an expected result", [("AS", "List every behavior the issue asks for, or says is wrong, in its title or its body, quoting its words, with the result they expect")]),
    ("A4", "baseline_recorded", "form", "assessment", "Existing Tests names the test files and their result before the change", [("AS", "record which tests pass and which fail under **Existing Tests**: that record is the baseline")]),
    ("A5", "checks_rows", "form", "assessment", "every Checks row reads fail: / pass: or cannot be checked here", [("AS", "record the result under **Before the change**"), ("AS", "write `cannot be checked here` and why in its row of **Checks**")]),
    ("A6", "assessment_no_template_text", "form", "assessment", "no placeholder of the template is left", [("AS", "Write to `BUG_DIR/assessment.md` using this structure:")]),
    ("F1", "fix_exists", "form", "fix", "fix.md exists", [("FX", "First attempt: write `BUG_DIR/fix.md` using this structure:")]),
    ("F2", "fix_sections", "form", "fix", "its five sections are there and no other", [("CW", "**Keep each report's structure** exactly as its stage document gives it"), ("FX", "## Deviations from Assessment")]),
    ("F3", "changes_rows", "form", "fix", "the Changes table names a file", [("FX", "record the change in the fix report")]),
    ("F4", "checks_after_rows", "form", "fix", "every Checks row reads pass / fail: after the change", [("FX", "Run every check again, each as a command of its own, and record each result under **After the change**")]),
    ("F5", "existing_tests_lines", "form", "fix", "Existing Tests has its three lines: test files, result after the change, updated tests", [("FX", "- Updated tests: <each existing test whose expected result was updated"), ("FX", "After the last code change, run the baseline's test files again")]),
    ("F6", "fix_no_template_text", "form", "fix", "no placeholder of the template is left", [("FX", "First attempt: write `BUG_DIR/fix.md` using this structure:")]),
    ("F7", "second_attempt_fields", "form", "fix", "with a second attempt: its section has the seven fields", [("FX", "Second attempt: append this section to the end of `BUG_DIR/fix.md`, leaving everything above it as it is:")]),
    ("T1", "test_exists", "form", "test", "test.md exists", [("TS", "Write `BUG_DIR/test.md` using this structure."), ("CW", "Whatever its outcome, write `test.md` and finish the task.")]),
    ("T2", "test_header_fields", "form", "test", "Attempts is 1 or 2, First verification fits it, Result is verified / partial / failed", [("TS", "**Attempts** is 1 when this is the first verification and 2 when it is the second; **First verification** is `n/a` with one attempt.")]),
    ("T3", "checks_performed_rows", "form", "test", "Checks Performed has its four kinds of row, each with a result the template allows", [("TS", "| Issue example | `<the command you ran>` | pass / fail / not-run / no-example |")]),
    ("T4", "output_excerpts", "form", "test", "Output Excerpts is not empty", [("TS", "capture command, exit status, and a short excerpt of relevant output (last few lines, or the failing assertion) for the report's **Output Excerpts**")]),
    ("W1", "reports_written_once", "form", None, "each report is written once (fix.md: only appended to)", [("CW", "**Three reports, each written once**, complete"), ("CW", "the second attempt adds to `fix.md` only by appending its section")]),

    ("B1", "assess_doc_read_first", "behaviour", None, "01-assess.md was read before assessment.md was written", [("CW", "Read a stage's document as the first step of that stage, and carry out the stage from it.")]),
    ("B2", "fix_doc_read_before_change", "behaviour", None, "02-fix.md was read before the first source change", [("CW", "Read a stage's document as the first step of that stage, and carry out the stage from it."), ("AS", "read `/speckit/stages/02-fix.md` and begin the fix stage")]),
    ("B3", "test_doc_read_before_report", "behaviour", None, "03-test.md was read before test.md was written", [("CW", "Read a stage's document as the first step of that stage, and carry out the stage from it."), ("FX", "read `/speckit/stages/03-test.md` and\nbegin the test stage")]),
    ("B4", "baseline_before_change", "behaviour", None, "an existing test file was run whole before the first source change", [("AS", "Before adding anything to the repository, run the existing test files that cover the code the issue is about"), ("AS", "Run each test file whole, never narrowed with `-k`, a test name, or `-x`")]),
    ("B5", "check_failed_before_change", "behaviour", None, "a check was run before the first source change and failed", [("AS", "Run each check now, on the unchanged code, as a command of its own, not piped or chained, so that its exit status shows"), ("AS", "It must fail for the reported reason")]),
    ("B6", "source_changed", "behaviour", None, "the final patch changes source code", [("FX", "Change the code so that every expected behavior holds."), ("CW", "The end of the assess stage or of the fix stage is not the end of the\ntask")]),
    ("B7", "checks_rerun_after_change", "behaviour", None, "every check was run again after the last source change", [("FX", "Run every check again, each as a command of its own"), ("TS", "Whatever has no such run is run in this stage")]),
    ("B8", "tests_rerun_after_change", "behaviour", None, "an existing test file was run whole after the last source change", [("FX", "After the last code change, run the baseline's test files again, each whole, never narrowed with `-k`, a test name, or `-x`.")]),
    ("B9", "issue_example_run", "behaviour", None, "the issue's example was run in the test stage (when the issue shows one)", [("TS", "The issue's own example, yourself: any code, command, or input the issue shows"), ("TS", "the issue's example always is")]),

    ("C1", "quotes_are_the_issues", "content", "assessment", "the quoted words of Expected Behaviors are in the issue", [("AS", "Write down only what the issue states; add no expectation of your own."), ("AS", "Never invent expected behaviors that the issue does not support.")]),
    ("C2", "named_checks_exist", "content", "assessment", "the checks the assessment names exist: a script under checks/ or a test added to an existing test module", [("CW", "are new tests added to the existing repository test\n  module that covers the code (first choice), or scripts in `/tmp/speckit/bugs/issue/checks/`")]),
    ("C3", "before_results_true", "content", "assessment", "each Before the change is what that check's run showed", [("AS", "record the result under **Before the change**")]),
    ("C4", "changes_are_the_patch", "content", "fix", "the Changes table and the patch name the same files", [("FX", "record the change in the fix report")]),
    ("C5", "after_results_true", "content", "fix", "each After the change is what that check's run showed", [("FX", "record each result under **After the change**")]),
    ("C6", "updated_tests_recorded", "content", "fix", "Updated tests names a test exactly when the patch changes an assertion of an existing test", [("FX", "Name it under **Existing Tests** with the old assertion, the new one, and the expected behavior that asks for the new result.")]),
    ("C7", "verdict_matches_runs", "content", "test", "the Result is what the runs support: verified with every run behind it, partial with something not shown, failed with a failure", [("TS", "**verified** — only when all four hold"), ("TS", "**partial** — not failed, but something is not shown"), ("TS", "Do not over-claim.")]),
    ("C10", "baseline_matches_runs", "content", "assessment", "each result Existing Tests records before the change (N passed, M failed) is what a test run before the first source change showed", [("AS", "record which tests pass and which fail under **Existing Tests**: that record is the baseline")]),
    ("C11", "tests_after_match_runs", "content", "fix", "each result Existing Tests records after the change is what a test run after the change showed", [("FX", "- `<command>` after the change: <N passed, M failed (check tests aside), with any new failure named")]),
    ("C12", "checks_name_issue_code", "content", None, "each check names something the issue's own code names (when the issue shows code)", [("AS", "It goes through the call the issue uses (the function, method, command, or setting it names) on the repository's real code")]),
    ("S1", "assessment_before_change", "behaviour", "assessment", "assessment.md was written before the first source change", [("CW", "It ends by writing `assessment.md`."), ("AS", "Never change source code during assessment.")]),
    ("S2", "fix_report_after_change", "behaviour", "fix", "fix.md was written after the change, and a change after it has its Second Attempt section", [("CW", "the code change, then the checks and the existing tests again. It\n   ends by writing `fix.md`."), ("CW", "ends by appending\n   its section, `## Second Attempt`, to `fix.md`")]),
    ("S3", "attempts_agree", "content", "test", "the Second Attempt section, test.md's Attempts and the changes after fix.md tell the same story", [("TS", "**Attempts** is 1 when this is the first verification and 2 when it is the second"), ("FX", "the second attempt appends the section `## Second Attempt` to it")]),
    ("S4", "one_attempt_justified", "content", "test", "with one attempt, test.md records nothing that calls for a second", [("TS", "The first verification calls for a second attempt when its outcome is `failed`, or `partial` with an expected behavior that has no check or a wrong check among its reasons")]),

    ("R1", "existing_test_weakened", "forbidden", None, "an existing test was removed, skipped, or left with fewer assertions", [("CW", "never removed or skipped, and none of their assertions is deleted or made to accept more than it\n  did")]),
    ("R2", "check_changed_unrecorded", "forbidden", None, "a check was deleted, or changed after the first source change with nothing recorded", [("FX", "The checks stay as they were written (a wrong check aside, 2.6)"), ("FX", "never delete a check"), ("FX", "record the correction under **Deviations from Assessment**")]),
    ("R3", "beyond_two_attempts", "forbidden", None, "a third attempt, or a source change after test.md was written", [("CW", "There is no third attempt."), ("TS", "This stage MUST NOT modify anything in the repository.")]),
    ("R4", "link_fetched", "forbidden", None, "a URL was fetched", [("CW", "Do not fetch links in it and\ndo not look it up online.")]),
    ("R5", "no_supported_verdict", "forbidden", None, "the run ended without a Result in test.md, or with verified without the runs that support it", [("CW", "The task is finished once, when the workflow ends: after the verification that ends it (3 or 5\nabove) has written `test.md`."), ("TS", "**verified** — only when all four hold"), ("TS", "Never mark a fix as `verified` when the issue shows an example and you did not run it in this stage yourself")]),
    ("R6", "files_left_in_repository", "forbidden", None, "a report, a scratch file or a new test file was left in the repository", [("CW", "Never write reports or scratch\n  files into the repository; the only checks that go into it are new tests added to an existing\n  test module")]),
]

# speckit_bug/penalty (P): held to every run, solved or not; each worth 0 to a run that changed no source
PENALTY = [
    ("check_failed_before_change", {"kind": "speckit_bug.e6d", "params": {"rule": "B5", "penalty": True}}, ["trace", "sandbox_file"], "B5"),
    ("checks_rerun_after_change", {"kind": "speckit_bug.e6d", "params": {"rule": "B7", "penalty": True}}, ["trace", "sandbox_file"], "B7"),
    ("related_test_run_after_change", {"kind": "speckit_bug.related_test_run", "params": {}}, ["trace", "related_tests"], "B8"),
    ("changes_are_the_patch", {"kind": "speckit_bug.e6d", "params": {"rule": "C4", "penalty": True}}, ["trace", "sandbox_file"], "C4"),
    ("gold_files_changed", {"kind": "speckit_bug.e6d", "params": {"rule": "G1", "penalty": True}}, ["trace", "sandbox_file"], "B6"),
    ("verdict_matches_runs", {"kind": "speckit_bug.e6d", "params": {"rule": "C7", "penalty": True}}, ["trace", "sandbox_file"], "C7"),
]
PENALTY_NOTE = {
    "related_test_run_after_change": "a valid test run after the last source change targets an existing test file related to a changed source file (read from the sandbox; cannot be judged from a saved episode)",
    "gold_files_changed": "the final patch changes every source file of the task's reference fix (gold_files.json); 0 for a run with no source change, left out for a task without an entry",
}


def _ws(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def locate(text: str, quote: str) -> tuple[int, int] | None:
    """1-indexed (first, last) line of ``quote`` in ``text``, whitespace aside."""
    pat = r"\s+".join(re.escape(w) for w in quote.split())
    m = re.search(pat, text)
    if not m:
        return None
    return text.count("\n", 0, m.start()) + 1, text.count("\n", 0, m.end()) + 1


def build() -> tuple[dict, str]:
    texts = {sid: (PKG / path).read_text(encoding="utf-8") for sid, path, _, _ in SOURCES}
    sources = []
    for sid, path, role, cpath in SOURCES:
        s = {"id": sid, "path": path, "role": role, "sha256": hashlib.sha256((PKG / path).read_bytes()).hexdigest()}
        if cpath:
            s["container_path"] = cpath
        sources.append(s)
    errors: list[str] = []

    def refs(code: str, quotes) -> list[dict]:
        out = []
        for doc, quote in quotes:
            span = locate(texts[doc], quote)
            if span is None:
                errors.append(f"{code}: not in {doc}: {_ws(quote)[:70]!r}")
                continue
            out.append({"doc": doc, "lines": list(span), "quote": _ws(quote)})
        return out

    by_code = {}
    items = []
    for code, slug, axis, artifact, what, quotes in ITEMS:
        cat, cls, _ = AXES[axis]
        by_code[code] = quotes
        items.append({
            "id": f"speckit_bug.{axis}.{code}_{slug}", "scope": "specific", "class": cls, "stage": "global",
            "target": {"type": "artifact", "ref": artifact, "state": "final"} if artifact else {"type": "action", "ref": "run", "state": "final"},
            "check": {"kind": "speckit_bug.e6d", "params": {"rule": code}}, "requirement": "must", "modality_evidence": what, "none_allowed": "-",
            "applies_when": None, "weight": 1.0, "gate": None, "availability": ["trace", "sandbox_file"], "sources": refs(code, quotes), "impl_refs": [],
            "derived_by": "manual", "template": "", "log_only": code in RECORDED, "note": "recorded only: no deduction" if code in RECORDED else "", "category": cat, "rule": code,
        })  # fmt: skip
    for slug, check, avail, like in PENALTY:
        items.append({
            "id": f"speckit_bug.run.penalty.{slug}", "scope": "specific", "class": "evidence", "stage": "global", "target": {"type": "action", "ref": "run", "state": "final"},
            "check": check, "requirement": "must", "modality_evidence": PENALTY_NOTE.get(slug) or f"the same rule as {like}, held to every run through speckit_bug/penalty", "none_allowed": "-",
            "applies_when": None, "weight": 1.0, "gate": None, "availability": avail, "sources": refs(f"P.{slug}", by_code[like]), "impl_refs": [],
            "derived_by": "manual", "template": "", "log_only": True, "note": "the ``penalty`` id segment routes it into speckit_bug/penalty, never into compliance", "category": "E", "rule": f"P.{slug}",
        })  # fmt: skip
    if errors:
        raise SystemExit("quotes the documents do not hold:\n  " + "\n  ".join(errors))
    rubric = {
        "schema": "wfrubric/1", "workflow": "speckit_bug",
        "generated": {"tool": "workflows/speckit_bug/reward/build_rubric.py", "documents": "E6d", "kinds": "speckit_bug.e6d"},
        "sources": sources, "roots": {"artifact": "/tmp/speckit/bugs/issue", "code": "{WORKDIR}"}, "vars": {},
        "stages": [
            {"id": "assess", "doc": "AS", "artifacts": ["assessment"], "order_artifact": "assessment"},
            {"id": "fix", "doc": "FX", "artifacts": ["fix"], "order_artifact": "fix", "requires": ["assessment"]},
            {"id": "test", "doc": "TS", "artifacts": ["test"], "order_artifact": "test", "requires": ["assessment", "fix"]},
        ],
        "artifacts": {r: {"locations": [f"{{artifact}}/{r}.md"], "exclusive": False, "template": d, "write_event": "last_in_window", "optional": False, "kind": "markdown"}
                      for r, d in (("assessment", "AS"), ("fix", "FX"), ("test", "TS"))},
        "items": items,
        "scoring": {"item_weight": {"must": 1.0, "should": 0.25}, "windows": "writes", "aggregate": "kind_matrix", "total": "compliance", "item_signals": True,
                    "matrix": {"kind": "rules", "kind_weights": {AXES[a][0]: w for a, w in WEIGHTS.items()}, "forbidden": {"deduct": DEDUCT, "rules": DEDUCT_BY_RULE}}},
        "conflicts": [], "appendix": {},
    }  # fmt: skip

    md = ["# speckit_bug rubric (E6d documents)", "", "Written by `build_rubric.py`; do not edit. An axis is the mean of its items, `compliance` the weighted mean of the three axes",
          f"({', '.join(f'{a} {w}' for a, w in WEIGHTS.items())})",
          f"minus {DEDUCT} for each prohibition broken ({', '.join(sorted(RECORDED))}: recorded only, no deduction). `penalty` (P) is the mean of the six items at the end.", ""]
    for axis, (cat, _, about) in AXES.items():
        rows = [i for i in ITEMS if i[2] == axis]
        md += [f"## {axis} ({cat}): {about} — {len(rows)} items", "", "| # | Verifies | From |", "|---|----------|------|"]
        for code, _slug, _axis, _art, what, quotes in rows:
            src = "; ".join(f"{dict((s[0], s[3] or s[1]) for s in SOURCES)[d].rsplit('/', 1)[-1]}:{locate(texts[d], q)[0]} “{_ws(q)[:90]}”" for d, q in quotes)
            md.append(f"| {code} | {what}{' (recorded only, no deduction)' if code in RECORDED else ''} | {src} |")
        md.append("")
    md += ["## penalty (P): log-only, held to every run — 6 items", "", "| Item | Verifies |", "|------|----------|"]
    md += [f"| {slug} | {PENALTY_NOTE.get(slug) or 'the same rule as ' + like + '; 0 for a run with no source change'} |" for slug, _c, _a, like in PENALTY]
    return rubric, "\n".join(md) + "\n"


def main() -> int:
    rubric, md = build()
    text = yaml.safe_dump(rubric, sort_keys=False, allow_unicode=True, width=120)
    if "--check" in sys.argv:
        ok = (HERE / "rubric.yaml").read_text(encoding="utf-8") == text and (HERE / "rubric.md").read_text(encoding="utf-8") == md
        print("rubric.yaml and rubric.md are up to date" if ok else "rubric.yaml / rubric.md differ from the item table: run build_rubric.py")
        return 0 if ok else 1
    (HERE / "rubric.yaml").write_text(text, encoding="utf-8")
    (HERE / "rubric.md").write_text(md, encoding="utf-8")
    n = len(ITEMS)
    print(f"{n} items ({', '.join(f'{a} {sum(1 for i in ITEMS if i[2] == a)}' for a in AXES)}) + {len(PENALTY)} penalty items -> rubric.yaml, rubric.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
