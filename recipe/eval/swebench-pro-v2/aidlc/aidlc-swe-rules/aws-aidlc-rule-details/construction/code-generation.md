# Code Generation - Detailed Steps

## Question Files

**MANDATORY**: Code Generation (Part 1, Part 2 and acceptance rework) asks questions ONLY in this file,
at exactly this path:

- `aidlc-docs/construction/plans/code-generation-questions.md`: the questions (`## Question [N]`). A
  follow-up on an earlier answer is a new question with the next number in the same file

## Overview

This stage generates code for the single unit of work `main` (the whole change) through two integrated parts, each with its own approval:

- **Part 1 - Planning**: Create detailed code generation plan with explicit steps
- **Part 2 - Generation**: Execute approved plan to generate code, tests, and artifacts

**Note**: For brownfield projects, "generate" means modify existing files when appropriate, not create duplicates.

## Prerequisites

- Functional Design must be approved
- All design artifacts must be available (Application Design, Functional Design)
- Unit is ready for code generation

---

## PART 1: PLANNING

### Step 1: Analyze Unit Context

- [ ] Read `aidlc-docs/inception/requirements/requirements.md`
- [ ] Read the Application Design and Functional Design artifacts
- [ ] Identify unit dependencies and interfaces
- [ ] Validate unit is ready for code generation

### Step 2: Create Detailed Unit Code Generation Plan

- [ ] Read workspace root and project type from `aidlc-docs/aidlc-state.md`
- [ ] Determine code location (see Critical Rules for structure patterns)
- [ ] Review the Existing Files, Conventions and Build and Test sections of `codebase-analysis.md`
- [ ] If several packages change, order the steps by the Package Change Sequence in `aidlc-docs/inception/plans/execution-plan.md`
- [ ] Document exact paths (never aidlc-docs/)
- [ ] Create explicit steps for unit generation:
  - Business Logic Generation
  - Business Logic Unit Testing
  - API Layer Generation (if applicable)
  - API Layer Unit Testing (if applicable)
  - Repository Layer Generation (if applicable)
  - Repository Layer Unit Testing (if applicable)
  - Frontend Components Generation (if applicable)
  - Frontend Components Unit Testing (if applicable)
  - Configuration and schema updates (if applicable)
  - Wiring into existing entry points (if applicable)
  - Code Summary (one markdown file in `aidlc-docs/construction/main/code/`)
  - Only steps that apply to this change; one layer may be one step
- [ ] Number each step sequentially
- [ ] Include requirement traceability (which requirement each step implements)
- [ ] Write each step as one list item that starts with an empty checkbox: `- [ ] Step N: ...` (format in Step 4)

### Step 3: Include Unit Generation Context

- [ ] For this unit, include:
  - Requirements implemented
  - Dependencies on other components/services
  - Expected interfaces and contracts
  - Database entities owned by this unit
  - Service boundaries and responsibilities

### Step 4: Create Unit Plan Document

- [ ] Save complete plan as `aidlc-docs/construction/plans/code-generation-plan.md` in this format:

```markdown
# Code Generation Plan - main

## Unit Context
- **Requirements**: [requirement ids this unit implements]
- **Dependencies and Interfaces**: [components, services and contracts the change relies on]

## Steps
- [ ] Step 1: [what the step does] - `[exact file path]` ([create/modify]) - [requirement ids]
  - [details of the step, if needed: indented items without checkboxes]
- [ ] Step 2: [what the step does] - `[exact file path]` ([create/modify]) - [requirement ids]
- [ ] Step N: Code Summary - `aidlc-docs/construction/main/code/[name].md` (create)
```

- [ ] Every step is one `- [ ] Step N:` list item in the Steps section; only steps have checkboxes (no
  checkbox in a heading, no status words such as "DONE" in place of the checkbox)
- [ ] Ensure plan is executable step-by-step
- [ ] Emphasize that this plan is the single source of truth for Code Generation

### Step 5: Summarize Unit Plan

- [ ] Provide summary of the unit code generation plan to the user
- [ ] Highlight unit generation approach
- [ ] Explain step sequence and requirement coverage
- [ ] Note total number of steps and estimated scope

### Step 6: Log Approval Prompt

- [ ] Before asking for approval, log the prompt with timestamp in `aidlc-docs/audit.md`
- [ ] Include reference to the complete unit code generation plan
- [ ] Use ISO 8601 timestamp format

### Step 7: Present Plan Completion Message and Wait for Explicit Approval

- [ ] Present the plan completion message in this structure, then end your turn:

```markdown
# 📝 Code Generation Plan Complete - main

[AI-generated summary of the plan: files to modify, files to create, number of steps]

> **📋 <u>**REVIEW REQUIRED:**</u>**  
> Please examine the code generation plan at: `aidlc-docs/construction/plans/code-generation-plan.md`

> **🚀 <u>**WHAT'S NEXT?**</u>**
>
> **You may:**
>
> 🔧 **Request Changes** - Ask for modifications to the code generation plan based on your review  
> ✅ **Continue to Next Stage** - Approve the plan and proceed to **Code Generation Part 2 (Generation)**

---
```

- [ ] Do not change any repository file before the plan is approved
- [ ] Do not proceed until the user explicitly approves the unit code generation plan
- [ ] Approval must cover the entire plan and generation sequence
- [ ] If user requests changes, update the plan and repeat approval process

### Step 8: Record Approval Response

- [ ] Log the user's approval response with timestamp in `aidlc-docs/audit.md`
- [ ] Include the exact user response text
- [ ] Mark the approval status clearly

### Step 9: Update Progress

- [ ] Mark Code Generation Part 1 (Planning) complete in `aidlc-state.md`
- [ ] Update the "Current Status" section
- [ ] Prepare for transition to Code Generation

---

## PART 2: GENERATION

### Step 10: Load Unit Code Generation Plan

- [ ] Read the complete plan from `aidlc-docs/construction/plans/code-generation-plan.md`
- [ ] Identify the next uncompleted step (first [ ] checkbox)
- [ ] Load the context for that step (unit, dependencies, requirements)

### Step 11: Execute Current Step

- [ ] Verify target directory from plan (never aidlc-docs/)
- [ ] Check if target file exists
- [ ] Generate exactly what the current step describes:
  - **If file exists**: Modify it in-place (never create `ClassName_modified.java`, `ClassName_new.java`, etc.)
  - **If file doesn't exist**: Create new file
- [ ] Write to correct locations:
  - **Application Code**: Workspace root per project structure
  - **Documentation**: `aidlc-docs/construction/main/code/` (markdown only)
  - **Build/Config Files**: Workspace root
- [ ] Follow the requirements and the approved designs
- [ ] Respect dependencies and interfaces

### Step 12: Update Progress

- [ ] Mark the completed step as [x] in the unit code generation plan (change its `- [ ]` to `- [x]`)
- [ ] Update `aidlc-docs/aidlc-state.md` current status
- [ ] Verify no duplicate files created (e.g., no `ClassName_modified.java` alongside `ClassName.java`)
- [ ] Save all generated artifacts

### Step 13: Continue or Complete Generation

- [ ] If more steps remain, return to Step 10
- [ ] If all steps complete, proceed to present completion message

### Step 14: Present Completion Message

- Present completion message in this structure:
  1. **Completion Announcement** (mandatory): Always start with this:

     ```markdown
     # 💻 Code Generation Complete - main
     ```

  2. **AI Summary** (optional): Provide structured bullet-point summary
     - **Brownfield**: Distinguish modified vs created files (e.g., "• Modified: `src/services/user-service.ts`", "• Created: `src/services/auth-service.ts`")
     - **Greenfield**: List created files with paths (e.g., "• Created: `src/services/user-service.ts`")
     - List tests and documentation with paths
     - Keep factual, no workflow instructions
  3. **Formatted Workflow Message** (mandatory): Always end with this exact format:

     ```markdown
     > **📋 <u>**REVIEW REQUIRED:**</u>**  
     > Please examine the generated code at:
     > - **Application Code**: `[actual-workspace-path]`
     > - **Documentation**: `aidlc-docs/construction/main/code/`



     > **🚀 <u>**WHAT'S NEXT?**</u>**
     >
     > **You may:**
     >
     > 🔧 **Request Changes** - Ask for modifications to the generated code based on your review  
     > ✅ **Continue to Next Stage** - Approve code generation and proceed to **Build & Test**

     ---
     ```

### Step 15: Wait for Explicit Approval

- Do not proceed until the user explicitly approves the generated code
- Approval must be clear and unambiguous
- If user requests changes, update the code and repeat the approval process

### Step 16: Record Approval and Update Progress

- Log approval in audit.md with timestamp
- Record the user's approval response with timestamp
- Mark Code Generation stage as complete for this unit in aidlc-state.md

---

## Critical Rules

### Code Location Rules

- **Application code**: Workspace root only (NEVER aidlc-docs/)
- **Documentation**: aidlc-docs/ only (markdown summaries)
- **Read workspace root** from aidlc-state.md before generating code

**Structure patterns by project type**:

- **Brownfield**: Use existing structure (e.g., `src/main/java/`, `lib/`, `pkg/`)
- **Greenfield**: `src/`, `tests/`, `config/` in workspace root

### Brownfield File Modification Rules

- Check if file exists before generating
- If exists: Modify in-place (never create copies like `ClassName_modified.java`)
- If doesn't exist: Create new file
- Verify no duplicate files after generation (Step 12)

### Planning Phase Rules

- Create explicit, numbered steps for all generation activities
- Include requirement traceability in the plan
- Document unit context and dependencies
- Get explicit user approval before generation

### Generation Phase Rules

- **NO HARDCODED LOGIC**: Only execute what's written in the unit plan
- **FOLLOW PLAN EXACTLY**: Do not deviate from the step sequence
- **UPDATE CHECKBOXES**: Mark [x] immediately after completing each step
- **REQUIREMENT TRACEABILITY**: Every requirement maps to a plan step
- **RESPECT DEPENDENCIES**: Only implement when unit dependencies are satisfied

### Automation Friendly Code Rules

When generating UI code (web, mobile, desktop), ensure elements are automation-friendly:

- Add `data-testid` attributes to interactive elements (buttons, inputs, links, forms)
- Use consistent naming: `{component}-{element-role}` (e.g., `login-form-submit-button`, `user-list-search-input`)
- Avoid dynamic or auto-generated IDs that change between renders
- Keep `data-testid` values stable across code changes (only change when element purpose changes)

## Completion Criteria

- Complete unit code generation plan created and approved
- All steps in unit code generation plan marked [x]
- All requirements implemented according to plan
- All code and tests generated (tests will be executed in Build & Test phase)
- Complete unit ready for build and verification
