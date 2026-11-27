# Workspace Detection

**Purpose**: Determine workspace state and check for existing AI-DLC projects

## Step 1: Check for Existing AI-DLC Project

Check if `aidlc-docs/aidlc-state.md` exists:

- **If exists**: Resume from last phase (load context from previous phases)
- **If not exists**: Continue with new project assessment

## Step 2: Scan Workspace for Existing Code

**Determine if workspace has existing code:**

- Scan workspace for source code files (.java, .py, .js, .ts, .jsx, .tsx, .kt, .kts, .scala, .groovy, .go, .rs, .rb, .php, .c, .h, .cpp, .hpp, .cc, .cs, .fs, etc.)
- Check for build files (pom.xml, package.json, build.gradle, etc.)
- Look for project structure indicators
- Identify workspace root directory (NOT aidlc-docs/)

## Step 3: Determine Next Phase

**IF workspace is empty (no existing code)**:

- Set flag: `brownfield = false`
- Next phase: Requirements Analysis

**IF workspace has existing code**:

- Set flag: `brownfield = true`
- Check for existing reverse engineering artifacts in `aidlc-docs/inception/reverse-engineering/`
- **IF reverse engineering artifacts exist**:
  - Check if artifacts are stale (compare artifact timestamps against codebase's last significant modification)
  - **IF artifacts are current**: Load them, skip to Requirements Analysis
  - **IF artifacts are stale**: Next phase is Reverse Engineering (rerun to refresh artifacts)
  - **IF user explicitly requests rerun**: Next phase is Reverse Engineering regardless of staleness
- **IF no reverse engineering artifacts**: Next phase is Reverse Engineering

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
- **Do not end your turn**: continue with the next stage in the same turn
- Automatically proceed to next phase:
  - **Brownfield**: Reverse Engineering (if no existing artifacts) or Requirements Analysis (if artifacts exist)
  - **Greenfield**: Requirements Analysis
