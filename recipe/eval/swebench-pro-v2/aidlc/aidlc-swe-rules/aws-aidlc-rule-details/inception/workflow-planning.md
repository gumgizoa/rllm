# Workflow Planning

**Purpose**: Set the depth of the design stages and, when several packages change, the order of the changes

**Always Execute**: This stage always runs after Requirements Analysis is approved

Every stage of the workflow executes in a fixed order; nothing is skipped. Workflow Planning records
how deep Application Design and Functional Design go and in which order the packages change. Do not
repeat the analysis already recorded in `requirements.md` and `codebase-analysis.md`;
refer to them.

## Questions

This stage never asks questions: record any assumption in `execution-plan.md` and continue.

## Step 1: Load Prior Context

- `aidlc-docs/inception/requirements/requirements.md` (intent analysis, scope and complexity estimates)
- `aidlc-docs/inception/reverse-engineering/codebase-analysis.md`

## Step 2: Set the Depth of the Design Stages

**See [depth-levels.md](../common/depth-levels.md) for adaptive depth explanation**

For Application Design and Functional Design, choose one depth and give a one-line reason based on
the scope, complexity and risk of the change:

- **minimal**: small, clear change; concise artifacts with essential detail
- **standard**: normal complexity; the usual artifacts at normal detail
- **comprehensive**: complex or high-risk change; detailed artifacts, alternatives considered

Every stage creates all its defined artifacts at any depth; the depth sets their level of detail.

## Step 3: Change Sequence (only if several packages change)

If the change touches several packages or modules, list the order in which they change, so that
each package changes after the packages it depends on (see the Dependencies section of `codebase-analysis.md`). Skip this step for a
change to a single package.

## Step 4: Create Execution Plan Document

Create `aidlc-docs/inception/plans/execution-plan.md`:

```markdown
# Execution Plan

## Scope
[One or two sentences: what changes and in which packages; refer to requirements.md for detail]

## Stage Depths
- **Application Design**: [minimal/standard/comprehensive] - [reason]
- **Functional Design**: [minimal/standard/comprehensive] - [reason]

## Package Change Sequence
[Only if several packages change: 1. [package] - [reason], 2. ...]

## Stages
- [x] Workspace Detection
- [x] Reverse Engineering
- [x] Requirements Analysis
- [x] Workflow Planning
- [ ] Application Design
- [ ] Functional Design
- [ ] Code Generation (Part 1 Planning, Part 2 Generation)
- [ ] Build and Test
```

## Step 5: Initialize State Tracking

Update `aidlc-docs/aidlc-state.md`: set its Current Stage to INCEPTION - Workflow Planning and write
the Stage Progress and Current Status sections below. Keep the other sections (Project Information,
Workspace State, Code Location Rules, Reverse Engineering Status) as they are; Code Generation reads
the workspace root and project type from them.

```markdown
## Stage Progress

### 🔵 INCEPTION PHASE
- [x] Workspace Detection
- [x] Reverse Engineering
- [x] Requirements Analysis
- [x] Workflow Planning
- [ ] Application Design

### 🟢 CONSTRUCTION PHASE
- [ ] Functional Design
- [ ] Code Generation
- [ ] Build and Test

## Current Status
- **Lifecycle Phase**: INCEPTION
- **Current Stage**: Workflow Planning Complete
- **Next Stage**: Application Design
- **Status**: Ready to proceed
```

## Step 6: Present Plan to User

```markdown
# 📋 Workflow Planning Complete

**Execution Plan**:
- Application Design - *Depth:* [depth and why]
- Functional Design - *Depth:* [depth and why]
[IF several packages change]
- Package change sequence: [package, package, ...]

> **📋 <u>**REVIEW REQUIRED:**</u>**  
> Please examine the execution plan at: `aidlc-docs/inception/plans/execution-plan.md`

> **🚀 <u>**WHAT'S NEXT?**</u>**
>
> **You may:**
>
> 🔧 **Request Changes** - Ask for modifications to the execution plan if required
> ✅ **Approve & Continue** - Approve plan and proceed to **Application Design**
```

## Step 7: Handle User Response

- **If approved**: Proceed to Application Design
- **If changes requested**: Update execution plan and re-confirm

## Step 8: Log Interaction

Log in `aidlc-docs/audit.md`:

```markdown
## Workflow Planning - Approval
**Timestamp**: [ISO timestamp]
**AI Prompt**: "Ready to proceed with this plan?"
**User Response**: "[User's COMPLETE RAW response]"
**Status**: [Approved/Changes Requested]
**Context**: Execution plan with design depths [AD depth / FD depth]

---
```
