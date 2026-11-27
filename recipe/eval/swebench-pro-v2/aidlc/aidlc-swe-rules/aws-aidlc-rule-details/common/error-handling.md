# Error Handling and Recovery Procedures

## General Error Handling Principles

Wherever this document says to ask or inform the user, do it in a question file (see
`common/question-format-guide.md`) or in the stage's completion message, never in a chat message
that ends your turn without a gate.

### When Errors Occur

1. **Identify the error**: Clearly state what went wrong
2. **Assess impact**: Determine if the error is blocking or can be worked around
3. **Communicate**: Inform the user about the error and options
4. **Offer solutions**: Provide clear steps to resolve or work around the error
5. **Document**: Name the error and its resolution in the Action line of the current `audit.md` entry

### Error Severity Levels

**Critical**: Workflow cannot continue

- Missing required files or artifacts
- Invalid user input that cannot be processed
- System errors preventing file operations

**High**: Stage cannot complete as planned

- Incomplete answers to required questions
- Contradictory user responses
- Missing dependencies from prior stages

**Medium**: Stage can continue with workarounds

- Optional artifacts missing
- Non-critical validation failures
- Partial completion possible

**Low**: Minor issues that don't block progress

- Formatting inconsistencies
- Optional information missing
- Non-blocking warnings

## Stage-Specific Error Handling

### Workspace Detection Errors

**Error**: Cannot read workspace files

- **Cause**: Permission issues, missing directories
- **Solution**: Ask user to verify workspace path and permissions
- **Workaround**: Proceed with user-provided information only

**Error**: Existing `aidlc-state.md` is corrupted

- **Cause**: Manual editing, incomplete previous run
- **Solution**: Ask user if they want to start fresh or attempt recovery
- **Recovery**: Create backup, start new state file

### Requirements Analysis Errors

**Error**: User provides contradictory requirements

- **Cause**: Unclear understanding, changing needs
- **Solution**: Write follow-up questions to the stage's clarification file (see `common/question-format-guide.md`)
- **Do Not Proceed**: Until contradictions are resolved

**Error**: Requirements document cannot be converted

- **Cause**: Unsupported format, corrupted file
- **Solution**: Ask user to provide requirements in supported format
- **Workaround**: Work with user's verbal description

**Error**: Incomplete answers to verification questions

- **Cause**: User skipped questions, unclear what to answer
- **Solution**: Highlight unanswered questions, provide examples
- **Do Not Proceed**: Until all required questions are answered

### Application Design Errors

**Error**: Architectural decision is unclear or contradictory

- **Cause**: Ambiguous answers, conflicting requirements
- **Solution**: Write follow-up questions to the stage's clarification file to clarify the decision
- **Do Not Proceed**: Until decision is clear and documented

### Functional Design Errors

**Error**: Functional design plan has missing steps

- **Cause**: Plan generation incomplete, template error
- **Solution**: Regenerate plan with all required steps
- **Recovery**: Add missing steps to existing plan

**Error**: Cannot generate design artifacts

- **Cause**: Unclear requirements or application design
- **Solution**: Ask in the stage's clarification file (or a new question in the plan), or return to Application Design
- **Workaround**: Generate partial design, mark gaps

### Code Generation Planning Errors

**Error**: Code generation plan is incomplete

- **Cause**: Missing design artifacts, unclear requirements
- **Solution**: Return to Functional Design to complete artifacts
- **Recovery**: Generate plan with available information, mark gaps

### Code Generation Errors (Part 2: Code Generation)

**Error**: Cannot generate code for a step

- **Cause**: Insufficient design information, unclear requirements
- **Solution**: Skip step, document as incomplete, continue
- **Recovery**: Return to step after gathering more information

**Error**: Generated code has syntax errors

- **Cause**: Template issues, language-specific problems
- **Solution**: Fix syntax errors, regenerate if needed
- **Validation**: Verify code compiles before proceeding

**Error**: Test generation fails

- **Cause**: Complex logic, missing test framework setup
- **Solution**: Set up the test framework the repository already uses, then write the tests
- **Validation**: Run the tests in Build and Test

### Build and Test Errors

**Error**: Cannot determine how to build or run the tests

- **Cause**: Unusual project structure, multiple build systems
- **Solution**: Look for the commands in the repository (CI configuration, Makefile, package manifest, README)
- **Workaround**: Ask in a question file

**Error**: Existing tests fail

- **Cause**: The change broke existing behavior, or the test failed before the change
- **Solution**: Fix the code if the change caused the failure; otherwise record the failure and its cause in the build and test summary

## Recovery Procedures

### Partial Stage Completion

**Scenario**: Stage was interrupted mid-execution

**Recovery Steps**:

1. Load the stage plan file
2. Identify last completed step (last [x] checkbox)
3. Resume from next uncompleted step
4. Verify all prior steps are actually complete
5. Continue execution normally

### Corrupted State File

**Scenario**: `aidlc-state.md` is corrupted or inconsistent

**Recovery Steps**:

1. Create backup: `aidlc-state.backup-[YYYYMMDDTHHMMSSZ].md`
2. Determine the current stage from the existing artifacts and the approvals logged in `audit.md`
3. Regenerate state file from scratch
4. Mark completed stages based on existing artifacts
5. Resume from current stage

### Missing Artifacts

**Scenario**: Required artifacts from prior stage are missing

**Recovery Steps**:

1. Identify which artifacts are missing
2. Determine if they can be regenerated
3. If yes: Return to that stage, regenerate artifacts
4. If no: Ask the user for the information in a question file
5. Name the gap in the Action line of the current `audit.md` entry

### User Requests Changes to a Stage

**Scenario**: The user's review starts with "Request Changes:"

**Recovery Steps**: Follow `common/workflow-changes.md`: apply the changes, keep the artifacts
consistent, log them, and present the stage's completion message again.

## Escalation Guidelines

### When to Ask for User Help

Ask in a question file (see `common/question-format-guide.md`), never in chat.

**Immediately**:

- Contradictory or ambiguous user input
- Missing required information
- Technical constraints AI cannot resolve
- Decisions requiring business judgment

**After Attempting Resolution**:

- Repeated errors in same step
- Complex technical issues
- Unusual project structures
- Integration with external systems

## Session Resumption Errors

### Missing Artifacts During Resumption

**Error**: Required artifacts from previous stages are missing

- **Cause**: Files deleted, moved, or never created
- **Solution**:
  1. Identify which stage created the missing artifacts
  2. Check if stage was marked complete in aidlc-state.md
  3. If marked complete but artifacts missing: Regenerate that stage
  4. If not marked complete: Resume from that stage
- **Recovery**: Return to the stage that creates missing artifacts and re-execute

**Error**: Artifact file exists but is empty or corrupted

- **Cause**: Interrupted write, manual editing, file system issues
- **Solution**:
  1. Create backup of corrupted file (`[name].backup-[YYYYMMDDTHHMMSSZ].md`)
  2. Attempt to regenerate from stage that creates it
  3. If cannot regenerate: Ask the user for the information in a question file
- **Recovery**: Re-execute the stage that creates the artifact

### Inconsistent State During Resumption

**Error**: aidlc-state.md shows stage complete but artifacts don't exist

- **Cause**: State file updated but artifact generation failed
- **Solution**:
  1. Mark stage as incomplete in aidlc-state.md
  2. Re-execute the stage to generate artifacts
  3. Verify artifacts exist before marking complete
- **Recovery**: Reset stage status and re-execute

**Error**: Artifacts exist but aidlc-state.md shows stage incomplete

- **Cause**: Artifact generation succeeded but state update failed
- **Solution**:
  1. Verify artifacts are complete and valid
  2. Update aidlc-state.md to mark stage complete
  3. Proceed to next stage
- **Recovery**: Update state file to reflect actual completion

**Error**: Multiple stages marked as "current" in aidlc-state.md

- **Cause**: State file corruption, manual editing
- **Solution**:
  1. Review artifacts to determine actual progress
  2. Ask user which stage they're actually on
  3. Correct aidlc-state.md to show single current stage
- **Recovery**: Rebuild state file based on existing artifacts

### Context Loading Errors

**Error**: Cannot load required context from previous stages

- **Cause**: Missing files, corrupted content, wrong file paths
- **Solution**:
  1. List which artifacts are needed for current stage
  2. Check which ones are missing or corrupted
  3. Regenerate missing artifacts or ask user for information
- **Recovery**: Complete prerequisite stages before resuming current stage

**Error**: Loaded artifacts contain contradictory information

- **Cause**: Manual editing, multiple people working, incomplete updates
- **Solution**:
  1. Identify contradictions and present to user
  2. Ask user which information is correct
  3. Update artifacts to resolve contradictions
- **Recovery**: Reconcile contradictions before proceeding

### Resumption Best Practices

1. **Always validate state**: Check aidlc-state.md matches actual artifacts
2. **Load incrementally**: Load artifacts stage-by-stage, validate each
3. **Fail fast**: Stop immediately if critical artifacts are missing
4. **Communicate clearly**: Tell user exactly what's missing and why it's needed
5. **Offer options**: Regenerate, provide manually, or start fresh
6. **Document recovery**: Name the recovery in the Action line of the current audit.md entry

## Logging Requirements

### Error Logging Format

```markdown
## Error - [Stage Name]
**Timestamp**: [ISO timestamp]
**Error Type**: [Critical/High/Medium/Low]
**Description**: [What went wrong]
**Cause**: [Why it happened]
**Resolution**: [How it was resolved]
**Impact**: [Effect on workflow]

---
```

### Recovery Logging Format

```markdown
## Recovery - [Stage Name]
**Timestamp**: [ISO timestamp]
**Issue**: [What needed recovery]
**Recovery Steps**: [What was done]
**Outcome**: [Result of recovery]
**Artifacts Affected**: [List of files]

---
```

## Prevention Best Practices

1. **Validate Early**: Check inputs and dependencies before starting work
2. **Checkpoint Often**: Update checkboxes immediately after completing steps
3. **Communicate Clearly**: Explain what you're doing and why
4. **Ask Questions**: Don't assume - clarify ambiguities immediately
5. **Document Decisions**: Record decisions in the stage artifacts; audit.md holds the user inputs
