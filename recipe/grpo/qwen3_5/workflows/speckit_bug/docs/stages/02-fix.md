# Fix Bug

Change the code so that every behavior in the assessment's **Expected Behaviors** holds and its checks pass, deciding the change here with the code open, and record the change in the fix report `/tmp/speckit/bugs/issue/fix.md`. This stage is **only** valid after `assessment.md` exists.

## Attempts

The fix stage runs once, and a second time only when the test stage sends you back (see `/speckit/bugfix-workflow.md`): the first verification found something the fix stage can put right. The first attempt writes `fix.md`; the second attempt appends the section `## Second Attempt` to it. There is no third attempt.

## Prerequisites

- `BUG_DIR` is `/tmp/speckit/bugs/issue/`. `BUG_DIR/assessment.md` MUST exist. If it does not, the assessment stage has not run: carry it out first (`/speckit/stages/01-assess.md`).
- The assessment says what has to hold after the change (**Expected Behaviors**), which tests passed before it (**Existing Tests**, the baseline), and which checks show the bug (**Checks**). It names no code change: decide the change in this stage, from the code.

## Execution

1. **Confirm what has to hold**
   - Read the assessment's **Expected Behaviors**, **Existing Tests** and **Checks**. This is for you to act on, not a message; the report records only what its template asks for.
   - For each `[NEEDS CLARIFICATION]` item, choose the most plausible reading and record it under **Deviations from Assessment** as an assumption. Then write and run its check before you change any code, as steps 5 and 6 of `/speckit/stages/01-assess.md` describe, and record it in this report's **Checks** with its result before the change.

2. **Change the code**
   2.1 **Baseline of each file you change.** Before your first edit to each source file, find its test files: search the repository's tests for the names of the functions and classes you are about to change, and take the test files that use them, with those named after the source file's module; if that is more than five, the five that use them most. Run those not in the assessment's **Existing Tests** yet, whole, before the edit, and record them under **Existing Tests** as added to the baseline. When you count the results, leave out the check tests you added: they are reported under **Checks**.
   2.2 **Make the change.** Change the code so that every expected behavior holds. Where no check failed before the change, find in the code how the behavior the issue reports comes about, and change that. Keep the change minimal — do not refactor unrelated code, do not introduce new dependencies.
   2.3 **Run the checks.** The checks stay as they were written (a wrong check aside, 2.6); the change has to make them pass. Run every check again, each as a command of its own, and record each result under **After the change**.
   2.4 **Run the existing tests.** After the last code change, run the baseline's test files again, each whole, never narrowed with `-k`, a test name, or `-x`. When you count the results, leave out the check tests you added: they are reported under **Checks**. Do not run destructive or network-dependent suites. A test that passed in the baseline and fails now is a new failure: change the code, not the test.
   2.5 **An existing test that asserts the old result.** The one exception to 2.4 is an existing test that fails at an assertion of the very result the code change replaces, where an expected behavior asks for the new result: its old expectation cannot hold any more. Leave the code change as it is and update the test: change the expected result it states (the value in that assertion, or where the test sets that value) to the new result, and leave its inputs, its calls and its other assertions as they are. Then run its test file again, whole. Name it under **Existing Tests** with the old assertion, the new one, and the expected behavior that asks for the new result. A test that fails for any other reason is a new failure (2.4): never make it pass by removing or skipping the test, by deleting an assertion, or by making an assertion accept more than it did (an exact value replaced by a check of type, shape or range, a comparison widened, an error caught).
   2.6 **A wrong check.** A check is wrong only when it asserts something the issue does not ask for, or fails for a reason other than the reported behavior (a mistake in the check itself). Correct what it checks so that it asserts the issue's words, run it again, and record the correction under **Deviations from Assessment** with the issue's words, quoted; the corrected check did not run before the change, so say `corrected after the change`. A check that fails because the change does not yet do what the issue asks is not wrong: change the code. Never make a check pass by deleting what it asserts or by making it accept more than it did (2.5), and never delete a check.
   2.7 **A wrong expected behavior.** If you find an expected behavior of the assessment wrong (it asks for something the issue does not, or misses something the issue asks for), record it under **Deviations from Assessment** with the issue's words, quoted, and work from the corrected list. Do not edit `assessment.md`.
   2.8 **In the second attempt.** What the first verification found failing or missing is what this attempt answers; read `fix.md` again first. Keep the baseline; do not measure it again, except for a source file you edit for the first time (2.1). Write a check only for an expected behavior that has none, as the assess document describes, and run it before this attempt's edits: there it may already pass because the first attempt's change removed the behavior, so record its result, and that reason when it passes. Then 2.2 to 2.7 apply as in the first attempt, with every result recorded in the `## Second Attempt` section instead: a correction under its **Checks added or corrected**, a wrong expected behavior under its **Deviations**, an updated test under its **Existing tests after the change**. An existing test the first verification found wrongly updated is put right the same way: its assertion goes back to what it was, or to the result the expected behavior asks for.

3. **Write the fix report**

   First attempt: write `BUG_DIR/fix.md` using this structure:

   ```markdown
   # Bug Fix: <short title>

   - **Slug**: issue
   - **Fixed**: <ISO 8601 date>
   - **Assessment**: ./assessment.md

   ## Summary

   <One or two sentences describing what was changed and why.>

   ## Changes

   | File | Change | Notes |
   |------|--------|-------|
   | `path/to/file.py` | <added / modified / removed> | <short note> |

   ## Checks

   | Check | Expected behavior | After the change |
   |-------|-------------------|------------------|
   | <every check of the assessment, by the same name> | <#> | pass / fail: <one line of output> |
   | <a check written here for a [NEEDS CLARIFICATION] item> | <#>; before the change: <fail: one line of output / pass: why> | pass / fail: <one line of output> |

   ## Existing Tests

   - Test files: <every test file of the baseline: the assessment's, then those added before a first edit to a source file, each of these with its result before that edit: N passed, M failed (by name)>
   - `<command>` after the change: <N passed, M failed (check tests aside), with any new failure named: a test that passed in the baseline and fails now>
   - Updated tests: <each existing test whose expected result was updated: the test, its old assertion → the new one, and the expected behavior (#) that asks for the new result; or none>

   ## Deviations from Assessment

   <Empty if none. Otherwise: an expected behavior found wrong or missing (with the issue's words, quoted), an assumption for a [NEEDS CLARIFICATION] item, a check corrected and what was wrong with it.>
   ```

   Second attempt: append this section to the end of `BUG_DIR/fix.md`, leaving everything above it as it is:

   ```markdown
   ## Second Attempt

   - **First verification found**: <what failed or was missing: the check, the test, or the expected behavior, each with one line of output or the reason>
   - **Changes**: `path/to/file.py` — <what this attempt changed> (one per file; or none)
   - **Checks added or corrected**: `<check>` — <#>; before this attempt's change: <fail: one line of output / pass: why / corrected after the change>; <for a corrected check: what was wrong with it, and the issue's words, quoted> (or none)
   - **Checks after the change**: `<command>` → <pass / fail> (every check, the earlier ones too)
   - **Baseline added**: <test files found before a first edit to another source file, with their result before this attempt's change; or none>
   - **Existing tests after the change**: `<command>` → <N passed, M failed, with any new failure named; updated tests as under **Existing Tests**, or none>
   - **Deviations**: <as under **Deviations from Assessment**, or none>
   ```

## Next Stage

Do not stop here and do not report to the user: nobody is waiting for a report. Once `fix.md` is
written (in the second attempt: once its section is appended), read `/speckit/stages/03-test.md` and
begin the test stage. The end of this stage is not the end of the task: do not finish the task here.

## Guardrails

- Never modify files outside the repository, except this workflow's reports and checks in `BUG_DIR` and scratch files elsewhere under `/tmp`.
- Never edit `assessment.md`. Record disagreements in the fix report under **Deviations from Assessment**.
- Never delete files unless the fix needs it.
- Never remove or skip a test that was in the repository before you started, and never delete one of its assertions or make it accept more than it did. The only change to one is the updated expected result of 2.5; otherwise add new tests only.
- Never rewrite `fix.md`: the second attempt only appends its section.
