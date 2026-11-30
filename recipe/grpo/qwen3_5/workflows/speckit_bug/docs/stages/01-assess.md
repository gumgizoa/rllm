# Assess Bug

Triage a bug report against the current codebase: write down which behaviors have to hold once the bug is fixed, measure the existing tests, and show the bug with checks that fail on the unchanged code. The assessment proposes no code change of its own and changes no source code; the fix stage decides the change with the code open. The output is the checks and a single assessment file at `/tmp/speckit/bugs/issue/assessment.md` that the later stages (`/speckit/stages/02-fix.md`, `/speckit/stages/03-test.md`) consume.

## Input

The bug report is the task description in the task message, called the issue in these documents.
It may describe a defect or a missing behavior; either way it is a
requirement the repository has to meet, so assess it as a bug to fix.

## Prerequisites

- Ensure the directory `/tmp/speckit/bugs/issue/` (i.e., `BUG_DIR`) exists, creating it (including any missing parents) if necessary. Use whatever mechanism is appropriate for the current environment.
- `BUG_DIR/assessment.md` is written once. If it already exists, do not rewrite it: the assessment is done, go on to the fix stage.

## Links in the Issue

Do not fetch URLs found in the issue, and do not look the issue up online. Work from the
issue text and the repository only. Record each link verbatim in `assessment.md` under
**Report**, marked `[UNVERIFIED — not fetched]`.

## Execution

1. **Ingest the bug report**
   - Read the issue text: title, description, stack traces, examples. Links stay unfetched (see **Links in the Issue**).
   - Capture the verbatim issue text so it can be quoted in the report.

2. **Study the code**
   - Search the codebase for the relevant symbols, file paths, error messages, log strings, route names, or component identifiers mentioned in the report, and read the code until you know how the reported behavior comes about and which existing repository tests cover that code.

3. **List the expected behaviors**
   - List every behavior the issue asks for, or says is wrong, in its title or its body, quoting its words, with the result they expect (the value, output, state, or error). When the words name several cases (several inputs, types, or code paths), give each case its own row. Do not leave one out because the code seems to handle it already.
   - Write down only what the issue states; add no expectation of your own. Where the issue leaves the expected result of a behavior open, do not guess: write `[NEEDS CLARIFICATION: …]` as its expected result and repeat it under **Open Questions**.

4. **Measure the baseline**
   - Before adding anything to the repository, run the existing test files that cover the code the issue is about, and record which tests pass and which fail under **Existing Tests**: that record is the baseline.
   - Run each test file whole, never narrowed with `-k`, a test name, or `-x`: a narrowed run misses the tests a change can break.
   - Where `pytest` is not installed, do not install it: run the file with the runner the repository ships (for example `bin/test <file>`).
   - A test that fails here is a pre-existing failure: name it. It may still fail after the fix, and it does not count against the fix.

5. **Write the checks**
   - Write one check for each row of **Expected Behaviors**. A row marked `[NEEDS CLARIFICATION]` gets none here: the fix stage writes it once it has chosen a reading.
   - A check is, first choice, a new test added to the existing repository test module that covers that code (a test function, or, in unittest-style suites such as Django's, a test method in a TestCase class), run alone through the repository's test runner (for example `pytest <file>::<test>`, or `./tests/runtests.py <module>.<Class>.<method>`); otherwise a script under `BUG_DIR/checks/`. If that module is not among the baseline's test files yet, run it whole first and add it to the baseline.
   - A check uses the issue's example where it gives one, otherwise the smallest input that shows what its words describe. It asserts the result the issue expects, the one that has to hold after the fix, and checks only what the issue asks for; so it fails now, while the reported behavior is present (an assertion or a non-zero exit status), and passes once the bug is fixed.
   - It goes through the call the issue uses (the function, method, command, or setting it names) on the repository's real code; where the issue names no call, or that call needs something the environment lacks, it uses the smallest public call that reaches that code. It catches an exception only to assert it.
   - If no check of a behavior can run in this environment (it needs a browser or an external service), write `cannot be checked here` and why in its row of **Checks**.

6. **Run the checks**
   - Run each check now, on the unchanged code, as a command of its own, not piped or chained, so that its exit status shows, and record the result under **Before the change**.
   - It must fail for the reported reason: a check that passes does not detect the bug, so rewrite it, at most three times, keeping what it asserts to the issue's words. If it still passes, keep it, record `pass` and the reason, and go on: a check that still passes shows only that the check misses the behavior, not that the code is right, and the issue remains a requirement to meet in the fix stage. A check that fails for another reason (an import error, a mistake in the check) does not show the bug either: correct it until it fails for the reported reason.

7. **Write the assessment file**

   Write to `BUG_DIR/assessment.md` using this structure:

   ```markdown
   # Bug Assessment: <short title>

   - **Slug**: issue
   - **Created**: <ISO 8601 date>
   - **Source**: task issue description

   ## Report (verbatim or summarized)

   <Quoted/condensed issue text. List its links verbatim, each marked [UNVERIFIED — not fetched].>

   ## Expected Behaviors

   | # | The issue's words (quoted) | Expected result |
   |---|----------------------------|-----------------|
   | 1 | "<the issue's words>" | <the value, output, state, or error the issue expects> |

   ## Existing Tests

   - Test files: <the existing repository test files that cover the code the issue is about>
   - `<command>` before the change: <N passed, M failed (the pre-existing failures, by name)>

   ## Checks

   | Check | Expected behavior | Before the change |
   |-------|-------------------|-------------------|
   | <the test, as its runner names it> or `checks/<name>.py` | <#> | fail: <one line of output> / pass: <why, after three rewrites> |
   | cannot be checked here | <#> | <why no check of it can run in this environment> |

   ## Open Questions

   - <each [NEEDS CLARIFICATION: …] of **Expected Behaviors**, repeated here; or none>
   ```

## Next Stage

Do not stop here and do not report to the user: nobody is waiting for a report. Once
`assessment.md` is written, read `/speckit/stages/02-fix.md` and begin the fix stage. The end of
this stage is not the end of the task: do not finish the task here.

## Guardrails

- Never change source code during assessment. The only thing this stage adds to the repository is check tests in existing test modules; everything else it writes goes inside `/tmp/speckit/bugs/issue/`, scratch files elsewhere under `/tmp` aside.
- Never change, remove, or skip a test that was in the repository before you started: add new tests only.
- Never invent expected behaviors that the issue does not support.
- Never write a code change of your own in the assessment (which source file, function, condition, or value to change); quoting the issue, including a fix it proposes, is fine.
- Never rewrite `assessment.md` once it is written.
