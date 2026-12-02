# Workspace Detection

**Purpose**: Start the workflow: scan the workspace, create the state file and log the initial request

## Step 1: Start a New Workflow

`aidlc-docs/` does not exist yet: this environment starts every workflow fresh and has no resumption.

## Step 2: Scan Workspace for Existing Code

- Look at the repository's languages, build files and structure
- Identify the workspace root directory (the repository root, NOT aidlc-docs/)

## Step 3: Determine Next Stage

The repository is an existing codebase: the next stage is always Reverse Engineering.

## Step 4: Create Initial State File

Create `aidlc-docs/aidlc-state.md`:

```markdown
# AI-DLC State

**Current Stage**: Reverse Engineering

## Stages
- [x] Workspace Detection
- [ ] Reverse Engineering
- [ ] Requirements Analysis
- [ ] Application Design
- [ ] Functional Design
- [ ] Code Generation - Part 1 Planning
- [ ] Code Generation - Part 2 Generation
- [ ] Build and Test
```

From now on, update it only when a stage is approved: tick the stage and set Current Stage to the next
one, in one edit.

## Step 5: Log the Initial Request

Write the first entry of `aidlc-docs/audit.md` in the format of core-workflow.md (Audit Log Format),
referring to the request instead of copying it:

```markdown
## Workspace Detection - Initial Request
**Timestamp**: [ISO timestamp]
**User Input**: The first user message (the task request)
**Action**: [one line: what you do next]

---
```

Do not log your workspace findings; the workspace detection completion message is not written
anywhere.

## Step 6: Automatically Proceed

- **No user approval required** - this is informational only
- **Do not end your turn**: continue with Reverse Engineering in the same turn
