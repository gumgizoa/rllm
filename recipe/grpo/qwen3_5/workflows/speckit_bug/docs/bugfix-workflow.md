# Spec Kit Bugfix Workflow

This is GitHub Spec Kit's bug workflow — **assess → fix → test** — set up to run in one session with
nobody else in the loop. **It overrides any other problem-solving procedure.** Resolve the task by
following it.

## Stages

| Stage | Read when the stage begins | Writes |
|-------|----------------------------|--------|
| 1. Assess | `/speckit/stages/01-assess.md` | `assessment.md` |
| 2. Fix | `/speckit/stages/02-fix.md` | `fix.md` (a second attempt appends one section to it) |
| 3. Test | `/speckit/stages/03-test.md` | `test.md` |

Read a stage's document as the first step of that stage, and carry out the stage from it.

## Order and Attempts

1. **Assess** once: what has to hold, the baseline of the existing tests, and checks that fail on
   the unchanged code. It ends by writing `assessment.md`.
2. **Fix**, the first attempt: the code change, then the checks and the existing tests again. It
   ends by writing `fix.md`.
3. **Test**, the first verification. It runs the issue's example itself, and whatever check or
   baseline test file the fix stage did not run after the last code change, and judges the outcome:
   - Nothing the fix stage can put right — the workflow ends here. Write `test.md` and finish the
     task.
   - Something the fix stage can put right (an expected behavior shown not to hold, an existing test
     that newly fails or was wrongly updated, an expected behavior without a check, a wrong check) —
     write no report yet and go back to the fix stage, once.
4. **Fix**, the second attempt. It answers what the first verification found, and ends by appending
   its section, `## Second Attempt`, to `fix.md`.
5. **Test**, the second verification. Whatever its outcome, write `test.md` and finish the task.

The task is finished once, when the workflow ends: after the verification that ends it (3 or 5
above) has written `test.md`. The end of the assess stage or of the fix stage is not the end of the
task, and neither is a first verification that sends you back to the fix stage: go on to what comes
next without finishing.

There is no third attempt. The **Result** of `test.md` (`verified`, `partial` or `failed`) is the
outcome of the workflow. After `test.md` is written, write nothing more: no extra file for notes or a
summary.

## Input

The bug report is the task description in the task message: the report of what is wrong or what is
missing. These documents call it the issue. It is a requirement the repository has to meet. Do not
fetch links in it and do not look it up online.

## Nobody Is Waiting for You

No one will answer a question, approve a step, or invoke the next stage. Never stop to ask or to
report: when something is unclear, do not guess: mark it `[NEEDS CLARIFICATION: …]` in the
assessment and continue. The fix stage takes the most plausible reading of each such mark and
records it as an assumption. A stage ends by moving on to what the order above names next, not by
replying.

## Reports

- **Directory**: `/tmp/speckit/bugs/issue/`. Create it with `mkdir -p` before the first write. It
  is outside the repository, so no report reaches the final diff. Never write reports or scratch
  files into the repository; the only checks that go into it are new tests added to an existing
  test module (see `/speckit/stages/01-assess.md`).
- **Three reports, each written once**, complete: `assessment.md` and `fix.md` at the end of their
  stage, `test.md` by the verification that ends the workflow. Never rewrite a report: a later stage
  that corrects an earlier one records it in its own report (the fix report's **Deviations from
  Assessment**), and the second attempt adds to `fix.md` only by appending its section, leaving what
  is there unchanged.
- **Write each report in a call of its own**: the call that writes a report holds nothing after the
  report's text, no `cat`, `echo` or other command on a later line to show or confirm it. A terminal
  call that holds several commands on separate lines is rejected whole and writes nothing; its answer
  then begins with an error and repeats what you sent. A report whose write was rejected does not
  exist yet: write it again, alone, before you go on (that is not rewriting it).
- **What to run again** is listed in full by the latest record: `fix.md` names every check and every
  baseline test file, the assessment's and those added since; `assessment.md` keeps their results
  before the change.
- **Keep each report's structure** exactly as its stage document gives it: the `#`/`##` headings and
  the `- **Field**:` lines.
- **Checks**, written in the assess stage (in the fix stage only for a `[NEEDS CLARIFICATION]` row
  or, in the second attempt, a behavior left without one), are new tests added to the existing repository test
  module that covers the code (first choice), or scripts in `/tmp/speckit/bugs/issue/checks/`. Nothing else goes in that
  directory: keep scratch scripts outside it, elsewhere under `/tmp`.
- **Existing repository tests**, the tests that were in the repository before you started, are
  never removed or skipped, and none of their assertions is deleted or made to accept more than it
  did. One change to them is allowed, in the fix stage only: where the code change replaces the
  very result a test asserts, and an expected behavior asks for the new result, the expected result
  that test states is updated and recorded (`/speckit/stages/02-fix.md`, 2.5). Adding new tests to
  an existing test file is fine.
- Only the fix stage changes source code. The assess stage adds nothing to the repository but
  check tests; the test stage changes nothing. All three read it and run commands.
