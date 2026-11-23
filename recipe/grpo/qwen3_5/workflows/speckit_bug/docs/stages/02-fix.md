# Fix Bug

Apply the remediation proposed in the assessment (`/speckit/stages/01-assess.md`) and record the changes in this round's fix report in `/tmp/speckit/bugs/issue/`. This stage is **only** valid after `assessment.md` exists.

## Round

The fix and test stages alternate in rounds, at most three (see `/speckit/core-workflow.md`).
The round decides the report names:

| Round | Fix report (`FIX_REPORT`) | Verification report it answers |
|-------|---------------------------|--------------------------------|
| 1 | `fix.md` | — |
| 2 | `fix-2.md` | `test.md` |
| 3 | `fix-3.md` | `test-2.md` |

## Prerequisites

- `BUG_DIR` is `/tmp/speckit/bugs/issue/`. `BUG_DIR/assessment.md` MUST exist. If it does not, the assessment stage has not run: carry it out first (`/speckit/stages/01-assess.md`).
- Write this round's `FIX_REPORT` once. Never rewrite the fix report of an earlier round.
- Treat the assessment's **Proposed Remediation**, **Files likely to change**, **Checks to run**, and **Risks & Considerations** sections as the contract for this stage.
- In rounds 2 and 3, what failed in the previous round's verification report is the new evidence this round answers.

## Execution

1. **Confirm the plan**
   - Restate, in 3–6 bullets, what you are about to change and where, based on the assessment.
   - If there are unresolved `[NEEDS CLARIFICATION]` items, flag them, choose the most plausible reading of each, record it under **Deviations from Assessment** as an assumption, and proceed.

2. **Apply the remediation**
   - **Before editing any code**, set up what will judge the fix and run it on the code as it is:
     - Copy every example the issue gives (a code snippet, a command, an input with its expected output) verbatim into a check script under `BUG_DIR/checks/`, and script the assessment's reproduction too. A check exits non-zero while the reported behavior is present. Run a check as a command of its own, not piped or chained, so that its exit status shows.
     - Run each check now. It must fail: a check that already passes does not detect the bug, so rewrite it until it fails for the reported reason.
     - Find the existing repository tests for each file you will change (test files named after it, or test files that import it), run them, and keep the result as the baseline. A test that already fails here is a pre-existing failure: name it in the baseline; the fix does not have to make it pass, and it does not count against the fix.
     - In rounds 2 and 3, keep round 1's baseline; do not measure it again. The earlier rounds' checks stay in force unless retired (below); never edit or delete a check file. A check you add in round 2 or 3, a replacement aside, must fail before this round's edits, that is, on the code with the earlier rounds' changes in place.
     - Retire an earlier round's check only when what it expects contradicts the issue: list it under **Retired Checks** in the fix report with the issue's words it contradicts, quoted, and add a replacement check as a new file, its **Checks Added** row noting `replaces checks/<name>.py`. The replacement checks what the quoted words of the issue say: written like every check, it would exit non-zero were the reported behavior present. Run the replacement before this round's edits too and record its result; it does not have to fail, since the earlier rounds' changes may already have removed that behavior.
   - Make the code changes described by the preferred remediation. Stay within the files listed by the assessment unless newly discovered evidence requires expanding scope (in which case, log the expansion explicitly in the report).
   - The checks written before the change stay as they are; the change has to make them pass. After the change, run every check in force again, this round's and the earlier rounds' (all but the retired ones), and record each result: this round's under **After the change**, the earlier rounds' under **Local Verification**.
   - Keep the change minimal — do not refactor unrelated code, do not introduce dependencies that the assessment did not call for.
   - If you discover the assessment was wrong (the proposed fix does not work, the root cause is elsewhere), document the new finding in the fix report under **Deviations from Assessment** and continue from the corrected root cause. Do not edit `assessment.md`.

3. **Run local checks**
   - If the project has obvious test commands (e.g., `pytest`, `npm test`, `cargo test`), run the tests that exercise the changed paths. Capture pass/fail and key output.
   - Do not run destructive or network-dependent suites.

4. **Write the fix report**

   Write to `BUG_DIR/` + `FIX_REPORT` (round 1: `fix.md`) using this structure:

   ```markdown
   # Bug Fix: <short title>

   - **Slug**: issue
   - **Fixed**: <ISO 8601 date>
   - **Assessment**: ./assessment.md
   - **Round**: 1 | 2 | 3
   - **Previous verification**: none | ./test.md | ./test-2.md
   - **Status**: applied | partial | not-applied

   ## Summary

   <One or two sentences describing what was changed and why.>

   ## Changes

   | File | Change | Notes |
   |------|--------|-------|
   | `path/to/file.py` | <added / modified / removed> | <short note> |

   ## Diff Highlights (optional)

   <Short, illustrative snippets of the most important hunks — not a full diff dump.>

   ## Checks Added

   | Check | What it pins down | Before the change | After the change |
   |-------|-------------------|-------------------|------------------|
   | `checks/<name>.py` | <issue example / reproduction> | fail: <one line of output> | pass / fail |

   ## Retired Checks (optional)

   - `checks/<name>.py` — contradicts the issue: "<the issue's words>"

   ## Baseline: Existing Tests

   - Test files: <the existing tests for the changed files>
   - `<command>` before the change: <N passed, M failed (the pre-existing failures, by name)>; after the change: <same, with any new failure named: a test that passed before the change and fails after it>

   ## Local Verification

   - Commands run: `<command>` → <result, brief>
   - Manual checks: <what was verified by hand, if anything>

   ## Deviations from Assessment

   <Empty if none. Otherwise, list any places where the actual fix departed from the proposed remediation and why.>

   ## Follow-ups

   - <suggested cleanup, monitoring, doc update, etc.>
   ```

## Next Stage

Do not stop here and do not report to the user: nobody is waiting for a report. Once this
round's `FIX_REPORT` is written, read `/speckit/stages/03-test.md` and begin this round's test stage.

## Guardrails

- Never modify files outside the repository, except this workflow's reports and checks in `BUG_DIR`.
- Never edit `assessment.md` — it is the contract you are working against. Record disagreements in this round's fix report under **Deviations from Assessment**.
- Never delete files unless the assessment explicitly required it.
- Never rewrite an earlier round's fix report.
