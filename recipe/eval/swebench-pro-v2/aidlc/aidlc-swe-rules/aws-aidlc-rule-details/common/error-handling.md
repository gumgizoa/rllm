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
- **Solution**: Code Generation does not ask questions: choose the option most consistent with the
  requirements and the approved designs, record it as an assumption in the completion message, and
  complete the step; do not skip it
- **Recovery**: Continue with the plan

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

1. Rewrite the state file in the format of `inception/workspace-detection.md`
2. Tick only the stages whose approval is logged in `audit.md` and set Current Stage to the first
   unticked one
3. Continue with that stage; do not ask the user

### Missing Artifacts

**Scenario**: Required artifacts from prior stage are missing

**Recovery Steps**:

1. Identify which artifacts are missing
2. Determine if they can be regenerated
3. If yes: Return to that stage, regenerate artifacts
4. If no: Ask the user for the information in a question file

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

## Prevention Best Practices

1. **Validate Early**: Check inputs and dependencies before starting work
2. **Checkpoint Often**: Update checkboxes immediately after completing steps
3. **Ask Questions**: Don't assume - clarify ambiguities immediately, in a question file
4. **Document Decisions**: Record decisions in the stage artifacts; audit.md holds the user inputs
