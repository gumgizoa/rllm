# Build and Test

**Purpose**: Build the change and RUN tests, recording what was actually run

This stage runs the build and the tests and records the commands actually run in ONE artifact.

## Questions

This stage never asks questions: record any assumption in `build-and-test-summary.md` and continue.

## Prerequisites

- Code Generation must be approved
- All code artifacts must be generated

---

## Step 1: Analyze Testing Requirements

Determine, for the files you changed:

- **Build / compile / type-check commands** of the project (e.g. `go build ./...`, `tsc`, `python -m compileall`)
- **Your own tests**: the unit tests you wrote during Code Generation
- **Existing tests of the modules you changed**: the test files that cover those packages/modules
  (regression check)

Use the project's own test runner and configuration (see the Build and Test section of `codebase-analysis.md`).

---

## Step 2: Build

- Run the build / compile / type-check commands for the changed packages
- Fix compilation and type errors in the code you changed

## Step 3: Run Tests

- Run your own new tests
- Run the existing tests of the modules you changed
- When a test fails: decide whether the code or the test is wrong, fix it, and run the tests again
- Do not delete or weaken existing tests to make them pass
- Keep runs focused (specific packages or files); do not run the whole repository's test suite when it
  is large

## Step 4: Create Build and Test Summary

Create `aidlc-docs/construction/build-and-test/build-and-test-summary.md`:

```markdown
# Build and Test Summary

## Build
- **Command**: `[exact command run]`
- **Result**: [Success/Failed - key output]

## Tests Run
| Command | Scope | Result |
| --- | --- | --- |
| `[exact command run]` | [own tests / existing tests of module X] | [N passed, M failed] |

## Failures and Fixes
- [Failing test or error] - [cause] - [fix applied] - [result after rerun]

## Final Status
- **Build Status**: [Success/Failed]
- **Test Status**: [All run tests pass / failures remaining with reasons]
```

Record only commands you actually ran, with their real results.

---

## Step 5: Update State Tracking

Update `aidlc-docs/aidlc-state.md`:

- Mark Build and Test stage as complete
- Update current status

---

## Step 6: Present Results to User

Present completion message in this structure:

  1. **Completion Announcement** (mandatory): Always start with this:

     ```markdown
     # 🔨 Build and Test Complete
     ```

  2. **AI Summary** (optional): Provide structured bullet-point summary of build and test results
     - Format: "Build and test has completed with the following results:"
     - List build status
     - List the test commands run and their results
     - DO NOT include workflow instructions ("please review", "let me know", "proceed to next phase", "before we proceed")
     - Keep factual and content-focused
  3. **Formatted Workflow Message** (mandatory): Always end with this exact format:

     ```markdown
     > **📋 <u>**REVIEW REQUIRED:**</u>**  
     > Please examine the build and test summary at: `aidlc-docs/construction/build-and-test/build-and-test-summary.md`



     > **🚀 <u>**WHAT'S NEXT?**</u>**
     >
     > **You may:**
     >
     > 🔧 **Request Changes** - Ask for modifications to the code or the tests based on your review
     > ✅ **Approve & Continue** - Approve build and test results and complete the workflow

     ---
     ```

---

## Step 7: Log Interaction

**MANDATORY**: Log the stage completion in `aidlc-docs/audit.md`:

```markdown
## Build and Test Stage
**Timestamp**: [ISO timestamp]
**Build Status**: [Success/Failed]
**Test Status**: [Pass/Fail]
**Files Generated**:
- build-and-test-summary.md

---
```

## Step 8: After Approval

- Log the user's approval in `aidlc-docs/audit.md`
- Mark the workflow complete in `aidlc-docs/aidlc-state.md`
- Call the finish tool with a short summary of the change
