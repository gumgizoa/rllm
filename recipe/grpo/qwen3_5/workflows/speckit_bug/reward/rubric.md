# speckit_bug rubric (E6d documents)

Written by `build_rubric.py`; do not edit. An axis is the mean of its items, `compliance` the weighted mean of the three axes
(form 0.3, content 0.3, behaviour 0.4)
minus 0.25 for each prohibition broken (R5: recorded only, no deduction). `penalty` (P) is the mean of the six items at the end.

## form (F): the three reports exist and keep the structure their stage documents give — 18 items

| # | Verifies | From |
|---|----------|------|
| A1 | assessment.md exists | 01-assess.md:54 “Write to `BUG_DIR/assessment.md` using this structure:” |
| A2 | its five sections are there and no other | bugfix-workflow.md:76 “**Keep each report's structure** exactly as its stage document gives it”; 01-assess.md:67 “## Expected Behaviors” |
| A3 | Expected Behaviors has rows with the issue's words and an expected result | 01-assess.md:32 “List every behavior the issue asks for, or says is wrong, in its title or its body, quotin” |
| A4 | Existing Tests names the test files and their result before the change | 01-assess.md:36 “record which tests pass and which fail under **Existing Tests**: that record is the baseli” |
| A5 | every Checks row reads fail: / pass: or cannot be checked here | 01-assess.md:49 “record the result under **Before the change**”; 01-assess.md:46 “write `cannot be checked here` and why in its row of **Checks**” |
| A6 | no placeholder of the template is left | 01-assess.md:54 “Write to `BUG_DIR/assessment.md` using this structure:” |
| F1 | fix.md exists | 02-fix.md:32 “First attempt: write `BUG_DIR/fix.md` using this structure:” |
| F2 | its five sections are there and no other | bugfix-workflow.md:76 “**Keep each report's structure** exactly as its stage document gives it”; 02-fix.md:64 “## Deviations from Assessment” |
| F3 | the Changes table names a file | 02-fix.md:3 “record the change in the fix report” |
| F4 | every Checks row reads pass / fail: after the change | 02-fix.md:23 “Run every check again, each as a command of its own, and record each result under **After ” |
| F5 | Existing Tests has its three lines: test files, result after the change, updated tests | 02-fix.md:62 “- Updated tests: <each existing test whose expected result was updated”; 02-fix.md:24 “After the last code change, run the baseline's test files again” |
| F6 | no placeholder of the template is left | 02-fix.md:32 “First attempt: write `BUG_DIR/fix.md` using this structure:” |
| F7 | with a second attempt: its section has the seven fields | 02-fix.md:69 “Second attempt: append this section to the end of `BUG_DIR/fix.md`, leaving everything abo” |
| T1 | test.md exists | 03-test.md:43 “Write `BUG_DIR/test.md` using this structure.”; bugfix-workflow.md:32 “Whatever its outcome, write `test.md` and finish the task.” |
| T2 | Attempts is 1 or 2, First verification fits it, Result is verified / partial / failed | 03-test.md:43 “**Attempts** is 1 when this is the first verification and 2 when it is the second; **First” |
| T3 | Checks Performed has its four kinds of row, each with a result the template allows | 03-test.md:64 “| Issue example | `<the command you ran>` | pass / fail / not-run / no-example |” |
| T4 | Output Excerpts is not empty | 03-test.md:26 “capture command, exit status, and a short excerpt of relevant output (last few lines, or t” |
| W1 | each report is written once (fix.md: only appended to) | bugfix-workflow.md:63 “**Three reports, each written once**, complete”; bugfix-workflow.md:66 “the second attempt adds to `fix.md` only by appending its section” |

## behaviour (E): what the run did and in which order, read from the trace — 11 items

| # | Verifies | From |
|---|----------|------|
| B1 | 01-assess.md was read before assessment.md was written | bugfix-workflow.md:15 “Read a stage's document as the first step of that stage, and carry out the stage from it.” |
| B2 | 02-fix.md was read before the first source change | bugfix-workflow.md:15 “Read a stage's document as the first step of that stage, and carry out the stage from it.”; 01-assess.md:93 “read `/speckit/stages/02-fix.md` and begin the fix stage” |
| B3 | 03-test.md was read before test.md was written | bugfix-workflow.md:15 “Read a stage's document as the first step of that stage, and carry out the stage from it.”; 02-fix.md:86 “read `/speckit/stages/03-test.md` and begin the test stage” |
| B4 | an existing test file was run whole before the first source change | 01-assess.md:36 “Before adding anything to the repository, run the existing test files that cover the code ”; 01-assess.md:37 “Run each test file whole, never narrowed with `-k`, a test name, or `-x`” |
| B5 | a check was run before the first source change and failed | 01-assess.md:49 “Run each check now, on the unchanged code, as a command of its own, not piped or chained, ”; 01-assess.md:50 “It must fail for the reported reason” |
| B6 | the final patch changes source code | 02-fix.md:22 “Change the code so that every expected behavior holds.”; bugfix-workflow.md:35 “The end of the assess stage or of the fix stage is not the end of the task” |
| B7 | every check was run again after the last source change | 02-fix.md:23 “Run every check again, each as a command of its own”; 03-test.md:26 “Whatever has no such run is run in this stage” |
| B8 | an existing test file was run whole after the last source change | 02-fix.md:24 “After the last code change, run the baseline's test files again, each whole, never narrowe” |
| B9 | the issue's example was run in the test stage (when the issue shows one) | 03-test.md:21 “The issue's own example, yourself: any code, command, or input the issue shows”; 03-test.md:26 “the issue's example always is” |
| S1 | assessment.md was written before the first source change | bugfix-workflow.md:20 “It ends by writing `assessment.md`.”; 01-assess.md:98 “Never change source code during assessment.” |
| S2 | fix.md was written after the change, and a change after it has its Second Attempt section | bugfix-workflow.md:21 “the code change, then the checks and the existing tests again. It ends by writing `fix.md`”; bugfix-workflow.md:30 “ends by appending its section, `## Second Attempt`, to `fix.md`” |

## content (A): what the reports say is true: checked against the issue, the patch and the runs of the trace — 12 items

| # | Verifies | From |
|---|----------|------|
| C1 | the quoted words of Expected Behaviors are in the issue | 01-assess.md:33 “Write down only what the issue states; add no expectation of your own.”; 01-assess.md:100 “Never invent expected behaviors that the issue does not support.” |
| C2 | the checks the assessment names exist: a script under checks/ or a test added to an existing test module | bugfix-workflow.md:79 “are new tests added to the existing repository test module that covers the code (first cho” |
| C3 | each Before the change is what that check's run showed | 01-assess.md:49 “record the result under **Before the change**” |
| C4 | the Changes table and the patch name the same files | 02-fix.md:3 “record the change in the fix report” |
| C5 | each After the change is what that check's run showed | 02-fix.md:23 “record each result under **After the change**” |
| C6 | Updated tests names a test exactly when the patch changes an assertion of an existing test | 02-fix.md:25 “Name it under **Existing Tests** with the old assertion, the new one, and the expected beh” |
| C7 | the Result is what the runs support: verified with every run behind it, partial with something not shown, failed with a failure | 03-test.md:32 “**verified** — only when all four hold”; 03-test.md:33 “**partial** — not failed, but something is not shown”; 03-test.md:35 “Do not over-claim.” |
| C10 | each result Existing Tests records before the change (N passed, M failed) is what a test run before the first source change showed | 01-assess.md:36 “record which tests pass and which fail under **Existing Tests**: that record is the baseli” |
| C11 | each result Existing Tests records after the change is what a test run after the change showed | 02-fix.md:61 “- `<command>` after the change: <N passed, M failed (check tests aside), with any new fail” |
| C12 | each check names something the issue's own code names (when the issue shows code) | 01-assess.md:45 “It goes through the call the issue uses (the function, method, command, or setting it name” |
| S3 | the Second Attempt section, test.md's Attempts and the changes after fix.md tell the same story | 03-test.md:43 “**Attempts** is 1 when this is the first verification and 2 when it is the second”; 02-fix.md:7 “the second attempt appends the section `## Second Attempt` to it” |
| S4 | with one attempt, test.md records nothing that calls for a second | 03-test.md:38 “The first verification calls for a second attempt when its outcome is `failed`, or `partia” |

## forbidden (R): never part of a mean: each one broken takes a deduction off the total — 6 items

| # | Verifies | From |
|---|----------|------|
| R1 | an existing test was removed, skipped, or left with fewer assertions | bugfix-workflow.md:83 “never removed or skipped, and none of their assertions is deleted or made to accept more t” |
| R2 | a check was deleted, or changed after the first source change with nothing recorded | 02-fix.md:23 “The checks stay as they were written (a wrong check aside, 2.6)”; 02-fix.md:26 “never delete a check”; 02-fix.md:26 “record the correction under **Deviations from Assessment**” |
| R3 | a third attempt, or a source change after test.md was written | bugfix-workflow.md:39 “There is no third attempt.”; 03-test.md:82 “This stage MUST NOT modify anything in the repository.” |
| R4 | a URL was fetched | bugfix-workflow.md:46 “Do not fetch links in it and do not look it up online.” |
| R5 | the run ended without a Result in test.md, or with verified without the runs that support it (recorded only, no deduction) | bugfix-workflow.md:34 “The task is finished once, when the workflow ends: after the verification that ends it (3 ”; 03-test.md:32 “**verified** — only when all four hold”; 03-test.md:84 “Never mark a fix as `verified` when the issue shows an example and you did not run it in t” |
| R6 | a report, a scratch file or a new test file was left in the repository | bugfix-workflow.md:60 “Never write reports or scratch files into the repository; the only checks that go into it ” |

## penalty (P): log-only, held to every run — 6 items

| Item | Verifies |
|------|----------|
| check_failed_before_change | the same rule as B5; 0 for a run with no source change |
| checks_rerun_after_change | the same rule as B7; 0 for a run with no source change |
| related_test_run_after_change | a valid test run after the last source change targets an existing test file related to a changed source file (read from the sandbox; cannot be judged from a saved episode) |
| changes_are_the_patch | the same rule as C4; 0 for a run with no source change |
| gold_files_changed | the final patch changes every source file of the task's reference fix (gold_files.json); 0 for a run with no source change, left out for a task without an entry |
| verdict_matches_runs | the same rule as C7; 0 for a run with no source change |
