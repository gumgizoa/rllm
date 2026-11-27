# Mid-Workflow Changes

## Overview

The user requests changes at a gate: the reply to a completion message starts with "Request Changes:"
and lists what to change. Every stage executes in its fixed order; stages are never added or skipped.
This document describes how to apply a change request so that the artifacts stay consistent.

Never ask the user to confirm anything in chat. When applying a change needs a decision from the user
(for example two ways to resolve it), write the question to a question file following
`common/question-format-guide.md` and end your turn.

---

## Types of Changes

### 1. Changes to the Current Stage

**Scenario**: The user requests changes to the artifacts of the stage you just completed.

**Example**: "Request Changes: functional-design.md: the timeout must default to 60 seconds"

**Handling**:

1. Apply each requested change to the artifacts of the current stage
2. Check the other artifacts of the stage for statements the change makes wrong, and fix them
3. Log the change request (see Logging below)
4. Present the stage's completion message again and wait for approval

### 2. Changes That Affect an Earlier Stage

**Scenario**: The requested change contradicts an artifact of a stage that is already approved.

**Example**: At Functional Design, the user's correction changes a method signature recorded in
`application-design.md`.

**Handling**:

1. Apply the change to the current stage's artifacts
2. Update the earlier artifact so that it agrees (here `application-design.md`); keep its format
3. If the change shows that `codebase-analysis.md` is wrong, update it as described in
   `inception/reverse-engineering.md` (Keeping the Analysis Current)
4. Log the change request with every artifact you changed
5. Present the current stage's completion message again; do not re-run the earlier stage

### 3. Changing Stage Depth

**Scenario**: The user asks for more or less detail in a stage.

**Where depths are recorded**:

- Application Design and Functional Design: the Design Depths section of
  `aidlc-docs/inception/requirements/requirements.md`
- Requirements Analysis: the intent analysis at the top of `requirements.md`

**Handling**:

1. Update the recorded depth and its reason
2. Apply the new depth to the current stage's artifacts (or to the stage when it runs)
3. Log the change request
4. Present the completion message of the current stage again

A depth can be changed for the current stage or a later one; artifacts of completed stages keep
their depth unless the user asks to change them (then handle it as type 2).

---

## Archiving

If a change replaces most of an artifact, keep the previous version next to it as
`[name].backup-[YYYYMMDDTHHMMSSZ].md` in the same `aidlc-docs/` directory before rewriting it. Never
archive or modify `audit.md`; only append to it.

---

## Change Request Decision Tree

```text
"Request Changes:" received at a gate
    |
    ├─ Does it change only the current stage's artifacts?
    |   └─ Yes: apply, fix consistency within the stage, log, present again
    |
    ├─ Does it contradict an approved earlier artifact?
    |   └─ Yes: apply here, update the earlier artifact, log both, present again
    |
    ├─ Does it change a stage depth?
    |   └─ Yes: update the recorded depth, apply it, log, present again
    |
    └─ Is it unclear how to apply?
        └─ Yes: write a question file and end the turn
```

**Text alternative**: A change request is applied to the current stage, to an earlier artifact that
it contradicts, or to a recorded depth; each case is logged and the current stage is presented again.
If it is unclear how to apply it, ask in a question file.

---

## Logging

Append to `aidlc-docs/audit.md`:

```markdown
## Change Request - [Stage Name]
**Timestamp**: [ISO timestamp]
**User Input**: "[Complete raw change request]"
**Action Taken**: [What was changed]
**Artifacts Affected**: [List of files changed]

---
```

---

## Best Practices

1. **Apply exactly what was requested**: do not add unrequested changes
2. **Keep artifacts consistent**: a change in one artifact is reflected in every artifact that states the same thing
3. **Questions only in question files**: never ask for confirmation in chat
4. **Log thoroughly**: every change request and every affected file
5. **Present again**: after applying changes, the stage's completion message is shown again for approval
