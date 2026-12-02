# Acceptance (UAT feedback)

**Purpose**: Handle acceptance feedback that arrives after you called the finish tool

After the workflow is complete, the change may be checked by acceptance tests that you
cannot see. If they fail, the user replies with a message that starts with
"Request Changes: acceptance tests failed" followed by feedback (it may be only a pass/fail verdict,
the names of failing checks, or error output) and the number of the acceptance round.

Acceptance has no stages, gates or questions. You fix the code, record the round in its acceptance
file and call the finish tool to submit. The workflow documents stay as they were approved.

## MANDATORY: Files During Acceptance

- Under `aidlc-docs/`, write ONLY the acceptance file of the current round:
  `aidlc-docs/construction/acceptance/acceptance-round-[N].md`, where [N] is the round number the
  feedback gives (1 for the first feedback)
- Do NOT modify any other file under `aidlc-docs/`: not the requirements, designs, plans or build and
  test summary, not `audit.md` or `aidlc-state.md`, and not the acceptance files of earlier rounds.
  Where the feedback changes an earlier decision, record the change in the acceptance file instead
- Changes to other files under `aidlc-docs/` are rolled back
- Acceptance messages are not logged in `audit.md`
- Change the repository code as needed (modify existing files in place)

## Step 1: Analyse the Feedback

- Read the feedback, the requirements, the approved designs and the acceptance files of earlier
  rounds; where they disagree, the latest acceptance file holds
- Find the cause of each failing check
- When the documents leave a detail open, choose the option most consistent with them and record it
  as a decision change; never ask questions

## Step 2: Fix the Code and Test

- Fix the code
- Build and run your tests and the existing tests of the modules you changed (see
  `construction/build-and-test.md` for which tests); fix the failures

## Step 3: Write the Acceptance File

Write `aidlc-docs/construction/acceptance/acceptance-round-[N].md` with these sections:

```markdown
# Acceptance Round [N]

## Feedback Analysis
[each failing check of the feedback and its cause]

## Decision Changes
[each earlier decision this round changes: the document and section, the earlier decision, the new
decision and why; or None]

## Code Changes
[each file changed and what changed]

## Test Results
[the exact test commands run and their results]
```

## Step 4: Submit

- Call the finish tool with a short summary of the fix. Only the finish tool submits the round: a turn
  that ends with a message submits nothing
- A round is submitted only when its acceptance file exists and the code changed since the last
  acceptance run
- If the acceptance tests fail again, the next feedback starts round [N+1]
