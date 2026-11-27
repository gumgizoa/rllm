# Acceptance (UAT feedback)

**Purpose**: Handle acceptance feedback that arrives after you called the finish tool

After the workflow is complete, the change may be checked by acceptance tests that you
cannot see. If they fail, the user replies with a message that starts with
"Request Changes: acceptance tests failed" followed by feedback (it may be only a pass/fail verdict,
the names of failing checks, or error output).

## Step 1: Log the Feedback

- Log the complete raw feedback in `aidlc-docs/audit.md` (stage: Acceptance)
- In `aidlc-docs/aidlc-state.md`, untick Code Generation - Part 2 Generation and Build and Test and set Current Stage
  to Code Generation - Part 2 Generation, in one edit (both need approval again)

## Step 2: Return to Code Generation Part 2

- Analyse the feedback against the requirements and the approved designs
- Fix the code (modify existing files in place)
- If the feedback reveals a requirement or design gap you cannot resolve from the requirements, write
  the questions in the Code Generation question file
  `aidlc-docs/construction/plans/code-generation-questions.md` (see `common/question-format-guide.md`)
  and end your turn
- Present the Code Generation completion message (code-generation.md Step 13) and wait for approval

## Step 3: Build and Test Again

- After Code Generation is approved, run Build and Test again (build-and-test.md) and append the new
  runs to `build-and-test-summary.md`
- After Build and Test is approved, call the finish tool again
