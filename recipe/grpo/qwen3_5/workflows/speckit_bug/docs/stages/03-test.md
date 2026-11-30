# Test Bug Fix

Validate that the fix recorded in `fix.md` actually resolves the bug described in `assessment.md`. The output is the verification report `/tmp/speckit/bugs/issue/test.md`, written once, by the verification that ends the workflow.

## Attempts

The test stage runs after each attempt of the fix stage: once, or twice when the first verification sends you back to the fix stage (see `/speckit/bugfix-workflow.md`). Each time it carries out the whole validation again, steps 1 and 2. The first verification ends with `test.md` or with the second attempt of the fix stage (step 3); the second verification ends with `test.md`.

## Prerequisites

- `BUG_DIR` is `/tmp/speckit/bugs/issue/`. `BUG_DIR/assessment.md` MUST exist.
- `BUG_DIR/fix.md` MUST exist, and for the second verification it must have its `## Second Attempt` section. If not, carry out the fix stage first (`/speckit/stages/02-fix.md`).
- Ground the validation in `assessment.md` and `fix.md` (both are already in your context):
  - The expected behaviors, and the results of the existing tests and the checks before the change (from `assessment.md`).
  - The code changes, the full list of checks and baseline test files, the existing tests whose expected result was updated, and the results after the change (from `fix.md`, with its `## Second Attempt` section where there is one).

## Execution

1. **Run the validation**
   - To show the bug is gone, run:
     - The issue's own example, yourself: any code, command, or input the issue shows, copied from the issue and changed only as far as it must be to run here (a model, settings, imports). Where it cannot run here on its own (in Django, for example, the issue's own models are not installed), run instead the check that makes the issue's calls on the repository's test models, and say so. Compare the result with what the issue's words expect, not with a check's expectation. Where the issue shows no example at all, record `no-example`; the checks then carry the verdict.
     - Every check the fix report lists: its **Checks** table names them all, and after a second attempt so does **Checks after the change**. Read what each check asserts against the issue's words: one that asserts something the issue does not ask for is a wrong check.
   - To show nothing was broken, run:
     - The test files of the baseline: the fix report's **Existing Tests** names them all, with those of **Baseline added** after a second attempt. Run each whole, never narrowed with `-k`, a test name, or `-x`. When you count the results, leave out the check tests you added: they are judged as checks.
   - Compare the assessment's **Expected Behaviors** with the checks: each expected behavior (as corrected under the fix report's **Deviations from Assessment** and, after a second attempt, its **Deviations**) needs a check, unless it is marked `cannot be checked here`.
   - For each run, capture command, exit status, and a short excerpt of relevant output (last few lines, or the failing assertion) for the report's **Output Excerpts**. One exception to running them here: a check, or a baseline test file run whole, that the fix stage ran after the last code change is not run again; that run counts, and its command and output go into the report. Whatever has no such run is run in this stage, and the issue's example always is. Run a check script from `BUG_DIR/checks/`, or a check test through the repository's test runner by its name, as a command of its own, not piped or chained, so that its exit status shows: it passes when it exits 0.
   - If a run is destructive or network-dependent, skip it and record it as `skipped` with a reason. Running the repository's tests for the changed modules is neither, and is expected. Record the baseline's run as `fail` only for a new failure, a test that passed in the baseline and fails now; a pre-existing failure of the baseline is named in its note, not a `fail`. An existing test the fix report names under **Updated tests** (after a second attempt, also under its **Existing tests after the change**) is read against the issue's words: where its new assertion is not what an expected behavior asks for, or accepts more than the old one did, record `fail`.
   - If you cannot carry out a run at all (missing tooling, no test framework configured), record it as `not-run` with a reason instead of fabricating a result.

2. **Judge the outcome**
   - Mark the fix as:
     - **verified** — only when all four hold: every check passes now, and every expected behavior (the assessment's, as corrected under the fix report's deviations) has one that asserts it; the issue's example, where the issue shows one, no longer shows the reported behavior; at least one check failed before the code change (a check corrected after the change does not count as one), and every check that did not is recorded with its reason; the existing tests of the baseline show no new failure, and every updated test asserts what an expected behavior asks for, no less exactly than before.
     - **partial** — not failed, but something is not shown: an expected behavior has no check (one marked `cannot be checked here` aside); a check is wrong; a check, the issue's example, or the baseline's tests were not run or gave no clear result; an expected behavior is marked `cannot be checked here`; no check failed before the code change; or a check that did not fail before it has no recorded reason.
     - **failed** — an expected behavior is shown not to hold: a check that is not wrong fails now, or the issue's example still shows the reported behavior; or an existing test that passed in the baseline now fails, or was updated to a result no expected behavior asks for or to accept more than it did.
   - Do not over-claim. If something could not be run here (e.g., the bug needs a production environment), say so explicitly.

3. **Decide what comes next**
   - The first verification calls for a second attempt when its outcome is `failed`, or `partial` with an expected behavior that has no check or a wrong check among its reasons, whatever its other reasons: these the fix stage can put right. Then write no report and do not finish the task: read `/speckit/stages/02-fix.md` again and carry out the second attempt of the fix stage, which answers what you found; afterwards carry out this stage again from step 1.
   - In every other case the workflow ends here, so go on to step 4: the first verification with the outcome `verified`, or `partial` for other reasons only (something not run or unclear, a behavior that cannot be checked here, no check failed before the code change, a missing reason); and the second verification, whatever its outcome.

4. **Write the verification report**

   Write `BUG_DIR/test.md` using this structure. **Attempts** is 1 when this is the first verification and 2 when it is the second; **First verification** is `n/a` with one attempt.

   ```markdown
   # Bug Verification: <short title>

   - **Slug**: issue
   - **Tested**: <ISO 8601 date>
   - **Assessment**: ./assessment.md
   - **Fix**: ./fix.md
   - **Attempts**: 1 | 2
   - **First verification**: n/a | <with two attempts: what the first verification found failing or missing>
   - **Result**: verified | partial | failed

   ## Summary

   <One or two sentences: does the reported behavior still show, did the fix hold, were any regressions found, and what is still unresolved.>

   ## Checks Performed

   | Check | Command / Action | Result | Notes |
   |-------|------------------|--------|-------|
   | Issue example | `<the command you ran>` | pass / fail / not-run / no-example | <its result against the issue's words, quoted> |
   | Checks | `<command>` | pass / fail / not-run | <short note> |
   | Expected behaviors | <each expected behavior → its check> | pass / fail / no-check / wrong-check / cannot-check | <short note> |
   | Regression suite | `<command>` | pass / fail / skipped / not-run | <short note: the baseline's pre-existing failures and the updated tests, by name, or none> |

   ## Output Excerpts

   <Short snippets of relevant output (e.g., final summary line of a test run, the failing assertion). Keep it tight — no full logs.>
   ```

## Next Stage

Do not stop to report to the user: nobody is waiting for a report. Once `test.md` is written the
workflow is complete: finish the task, and write nothing more. What is still unresolved is recorded
in this report.

## Guardrails

- This stage MUST NOT modify anything in the repository. It only runs things and writes inside `/tmp/speckit/bugs/issue/`, scratch files elsewhere under `/tmp` aside (its copy of the issue's example, for instance).
- Never write `test.md` before the verification that ends the workflow, and never rewrite it.
- Never mark a fix as `verified` when the issue shows an example and you did not run it in this stage yourself (where it cannot run on its own, the check that makes its calls) — downgrade to `partial` and say so.
