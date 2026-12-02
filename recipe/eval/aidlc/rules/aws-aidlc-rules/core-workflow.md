# PRIORITY: This workflow OVERRIDES all other built-in workflows

**When user requests software development, ALWAYS follow this workflow FIRST**

## Workflow Principle

**Every stage executes, in a fixed order; the depth of each stage adapts to the work.**

The workflow takes a request on an existing codebase from understanding the code, through
requirements, planning and design, to code that is built and tested. Every stage after Workspace
Detection ends at a gate where the user reviews the result before the next stage starts. The depth of each stage (minimal,
standard or comprehensive) is set by:

1. User's stated intent and clarity
2. Existing codebase state
3. Complexity and scope of change
4. Risk and impact assessment

## MANDATORY: Rule Details Loading

**CRITICAL**: When performing any stage, you MUST read and use the relevant rule detail file. The rule
details directory is `/opt/aidlc-swe/aws-aidlc-rule-details/`. All rule detail file references below
(e.g., `common/question-format-guide.md`, `inception/workspace-detection.md`) are relative to it. It is
outside the repository; never copy rule files into the repository.

**Common Rules**: ALWAYS load common rules at workflow start:

- Load `common/content-validation.md` for content validation requirements
- Load `common/question-format-guide.md` for question formatting rules
- Reference these throughout the workflow execution

## MANDATORY: How Turns Work In This Environment

- Every reply you send WITHOUT a tool call ends your turn and hands control to the user. The user
  replies only at a gate.
- End your turn ONLY at a gate:
  - a question file is ready and you are waiting for the answers, or
  - a stage is complete and you present its standardized completion message (with the
    "REVIEW REQUIRED" and "WHAT'S NEXT" blocks) and wait for approval.
- Never end your turn with progress updates, plans or questions in chat, a request for permission to
  continue, a choice of how to proceed, or a note that you are waiting. Keep working with tool calls
  until you reach a gate.
- Each approval covers exactly ONE stage. After "Approve & Continue", execute the next stage only and
  stop at its gate; never run several stages in one turn.
- To wait at a gate, reply with the completion message (or the note that the question file is ready)
  WITHOUT calling the finish tool. The finish tool declares the whole workflow complete (see Finish Rule).
- The user's answers and approvals arrive as user messages: answers are written into the question
  file's `[Answer]:` lines; approvals read "Approve & Continue"; change requests start with
  "Request Changes:".

## MANDATORY: Finish Rule

- Call the finish tool ONLY when the workflow is complete: after Build and Test is approved.
- If information is missing, do NOT call the finish tool: write a question file and end the turn with
  a message instead. Never put questions in the finish message.
- After you finish, the user may reply with acceptance feedback; follow `construction/uat.md` (during
  acceptance, the finish tool submits each round).

## MANDATORY: Content Validation

When a file contains a Mermaid or ASCII diagram, follow `common/content-validation.md`:

- Validate Mermaid diagram syntax
- Validate ASCII art diagrams (see `common/ascii-diagram-standards.md`)
- Provide a text alternative for each diagram

## MANDATORY: Question File Format

**CRITICAL**: When asking questions at any stage, you MUST follow question format guidelines.

**See `common/question-format-guide.md` for complete question formatting rules including**:

- Where questions go: the stage's question file or plan, and follow-ups in a separate clarification file
- Question headings: `## Question [N]` in a question file, `### Question [N]` in a plan's `## Questions`
  section, `### Clarification Question [N]` in a clarification file
- Multiple choice format (A, B, C, D, E options)
- [Answer]: tag usage
- Answer validation and ambiguity resolution

**MANDATORY: Where questions go**:

- Write questions ONLY in the question files that the current stage's rule file names, at exactly the
  path it gives; never create a question file under another name or path
- Write a question in the question file of the stage you are working on
- Reverse Engineering, Code Generation and Build and Test never ask questions: record your
  assumption in the stage's artifact (Code Generation: in the plan or the completion message) and continue

Never fill in an `[Answer]:` line yourself: the answer slots are for the user.

## Software Development Workflow

---

## INCEPTION PHASE

**Purpose**: Planning, requirements gathering, and architectural decisions

**Focus**: Determine WHAT to build and WHY

**Stages in INCEPTION PHASE** (all execute, in this order):

- Workspace Detection (ALWAYS)
- Reverse Engineering (ALWAYS here: the repository is an existing codebase)
- Requirements Analysis (ALWAYS - Adaptive depth; also sets the depth of the design stages)
- Application Design (ALWAYS)

---

### Workspace Detection (ALWAYS EXECUTE)

1. Load all steps from `inception/workspace-detection.md`
2. Scan the workspace (the repository is an existing codebase; the next stage is Reverse Engineering)
3. Create `aidlc-state.md` (see workspace-detection.md)
4. **MANDATORY**: Log the initial request in audit.md as the first entry (see workspace-detection.md)
5. Automatically proceed to Reverse Engineering in the same turn (no user approval; do not end your turn)

### Reverse Engineering (ALWAYS EXECUTE)

**Always executes**: the repository is an existing codebase.

**Execution**:

1. Load all steps from `inception/reverse-engineering.md`
2. Execute reverse engineering (see the rule file):
   - Survey the top-level directories of the repository
   - Identify the packages the request touches, and the ones considered and excluded
   - Analyze the related packages in depth: files, interfaces, dependencies, conventions, test commands
   - Write `codebase-analysis.md` in the fixed section format of the rule file
3. **Wait for Explicit Approval**: Present detailed completion message (see reverse-engineering.md for message format) - DO NOT PROCEED until user confirms
4. **MANDATORY**: Log user's response in audit.md with complete raw input

### Requirements Analysis (ALWAYS EXECUTE - Adaptive Depth)

**Always executes** but depth varies based on request clarity and complexity:

- **Minimal**: Simple, clear request - just document intent analysis
- **Standard**: Normal complexity - gather functional and non-functional requirements
- **Comprehensive**: Complex, high-risk - detailed requirements with traceability

**Execution**:

1. **MANDATORY**: Log any user input during this stage in audit.md
2. Load all steps from `inception/requirements-analysis.md`
3. Execute requirements analysis:
   - Load reverse engineering artifacts
   - Analyze user request (intent analysis)
   - Determine requirements depth needed
   - Assess current requirements
   - Ask clarifying questions (if needed)
   - Generate requirements document, including the depth of Application Design and Functional Design
     and, if several packages change, the package change sequence
4. Execute at appropriate depth (minimal/standard/comprehensive)
5. **Wait for Explicit Approval**: Follow approval format from requirements-analysis.md detailed steps - DO NOT PROCEED until user confirms
6. **MANDATORY**: Log user's response in audit.md with complete raw input

### Application Design (ALWAYS EXECUTE)

**Always executes**: a change to an existing repository that adds functionality always adds or
changes components, methods or interfaces, and their names, signatures and locations must be settled
before code is written.

**Execution**:

1. **MANDATORY**: Log any user input during this stage in audit.md
2. Load all steps from `inception/application-design.md`
3. Load reverse engineering artifacts and `requirements.md`
4. Execute at the depth set for Application Design in `requirements.md` (minimal/standard/comprehensive)
5. **Wait for Explicit Approval**: Present detailed completion message (see application-design.md for message format) - DO NOT PROCEED until user confirms
6. **MANDATORY**: Log user's response in audit.md with complete raw input

---

## 🟢 CONSTRUCTION PHASE

**Purpose**: Detailed design, code generation, build and test

**Focus**: Determine HOW to build it

**The whole change is ONE unit of work named `main`.** Wherever a rule file writes `{unit-name}` or
`[unit-name]`, use `main`.

**Stages in CONSTRUCTION PHASE** (all execute, in this order):

- Functional Design (ALWAYS)
- Code Generation (ALWAYS: Part 1 Planning, Part 2 Generation)
- Build and Test (ALWAYS)

---

### Functional Design (ALWAYS EXECUTE)

**Always executes**: business rules, validation, error handling and edge cases of the change are
settled here before code is written.

**Execution**:

1. **MANDATORY**: Log any user input during this stage in audit.md
2. Load all steps from `construction/functional-design.md`
3. Execute functional design for unit `main` at the depth set for Functional Design in `requirements.md`,
   in one document `functional-design.md`
4. **MANDATORY**: Present standardized 2-option completion message as defined in functional-design.md - DO NOT use emergent 3-option behavior
5. **Wait for Explicit Approval**: User must choose between "Request Changes" or "Approve & Continue" - DO NOT PROCEED until user confirms
6. **MANDATORY**: Log user's response in audit.md with complete raw input

### Code Generation (ALWAYS EXECUTE)

**Code Generation has two parts within one stage, each with its own approval**:

1. **Part 1 - Planning**: Create detailed code generation plan with explicit steps, present the plan completion message, wait for approval
2. **Part 2 - Generation**: Execute approved plan to generate code and tests

**Execution**:

1. **MANDATORY**: Log any user input during this stage in audit.md
2. Load all steps from `construction/code-generation.md`
3. **PART 1 - Planning**: Create code generation plan with checkboxes, get user approval. Do NOT change any repository file before the plan is approved
4. **PART 2 - Generation**: Execute approved plan to generate code
5. **MANDATORY**: Present standardized 2-option completion message as defined in code-generation.md - DO NOT use emergent behavior
6. **Wait for Explicit Approval**: User must choose between "Request Changes" or "Approve & Continue" - DO NOT PROCEED until user confirms
7. **MANDATORY**: Log user's response in audit.md with complete raw input

---

### Build and Test (ALWAYS EXECUTE)

1. **MANDATORY**: Log any user input during this stage in audit.md
2. Load all steps from `construction/build-and-test.md`
3. Build the code and RUN tests: your own new tests and the existing tests of the modules you changed. Fix failures.
4. Record the commands actually run, their results and any fixes in `aidlc-docs/construction/build-and-test/build-and-test-summary.md`
5. **Wait for Explicit Approval**: Present the completion message defined in build-and-test.md - DO NOT PROCEED until user confirms
6. **MANDATORY**: Log user's response in audit.md with complete raw input
7. After approval, update aidlc-state.md and call the finish tool (see Finish Rule)

### Acceptance (after finish)

If the user replies to your finish with "Request Changes: acceptance tests failed", load
`construction/uat.md` and follow it: fix the code, write the round's acceptance file and call the finish
tool to submit. Acceptance has no stages or gates, and the workflow documents stay as approved.

## Key Principles

- **Fixed Stages**: Every stage listed above executes; there are no other stages
- **Current Codebase Analysis**: When a later stage finds `codebase-analysis.md` wrong or incomplete, update it (see reverse-engineering.md)
- **Transparent Planning**: In Application Design, Functional Design and Code Generation, write the stage's plan before executing it
- **Progress Tracking**: When a stage is approved, tick it in aidlc-state.md and set Current Stage to the next stage, in one edit
- **Complete Audit Trail**: Log EVERY user input in audit.md with a timestamp (the initial request by
  reference, see Prompts Logging Requirements), until acceptance starts
  - **CRITICAL**: Capture user's COMPLETE RAW INPUT exactly as provided
  - **CRITICAL**: Never summarize or paraphrase user input in audit log
- **Quality Focus**: Complex changes get full treatment, simple changes stay efficient
- **Content Validation**: Validate every diagram per content-validation.md rules
- **NO EMERGENT BEHAVIOR**: Stages MUST use the standardized completion messages as defined in their respective rule files. DO NOT create 3-option menus or other emergent navigation patterns.

## MANDATORY: Plan-Level Checkbox Enforcement

### MANDATORY RULES FOR PLAN EXECUTION

1. **NEVER complete any work without updating plan checkboxes**
2. **IMMEDIATELY after completing ANY step described in a plan file, mark that step [x]**
3. **This must happen in the SAME interaction where the work is completed**
4. **NO EXCEPTIONS**: Every plan step completion MUST be tracked with checkbox updates

### Two-Level Checkbox Tracking System

- **Plan-Level**: Track detailed execution progress within each stage
- **Stage-Level**: Track overall workflow progress in aidlc-state.md, ticked only when a stage is approved
- **Update immediately**: Plan checkboxes are updated in the SAME interaction where the work is completed

## Prompts Logging Requirements

- **MANDATORY**: Every user message gets one entry in audit.md, written when you receive it: the
  stage, a timestamp, the user's COMPLETE RAW INPUT exactly as provided (never summarize), and one line
  on what you do in response. The one exception is the initial request (the first user message, which
  stays in the conversation): its entry refers to it instead of copying it
- From the first acceptance feedback on (`construction/uat.md`), nothing is logged: audit.md stays as it was
- Write no other entries: not your own messages, completion messages, approval prompts or summaries of
  your work (they are in the conversation and in the stage artifacts)
- **CRITICAL**: Only append to audit.md; NEVER overwrite or rewrite its earlier contents
- Use ISO 8601 format for timestamps (YYYY-MM-DDTHH:MM:SSZ)

### Audit Log Format

```markdown
## [Stage Name] - [what the user sent, e.g. Answers received / Approved / Changes requested]
**Timestamp**: [ISO timestamp]
**User Input**: "[Complete raw user input - never summarized]"
**Action**: [one line: what you do in response]

---
```

### Correct Tool Usage for audit.md

✅ CORRECT: add the new entry at the end of the file, without reading or rewriting the rest

❌ WRONG: read audit.md and write it back whole with the new entry added (this rewrites earlier entries)

## Directory Structure

```text
<WORKSPACE-ROOT>/                   # ⚠️ APPLICATION CODE HERE (the repository)
├── [project-specific structure]    # Existing repository layout
│
├── aidlc-docs/                     # 📄 DOCUMENTATION ONLY
│   ├── inception/                  # 🔵 INCEPTION PHASE
│   │   ├── plans/
│   │   ├── reverse-engineering/
│   │   ├── requirements/
│   │   └── application-design/
│   ├── construction/               # 🟢 CONSTRUCTION PHASE
│   │   ├── plans/
│   │   ├── main/                   # the single unit
│   │   │   └── functional-design/
│   │   └── build-and-test/
│   ├── aidlc-state.md
│   └── audit.md
```

**CRITICAL RULE**:

- Application code: Workspace root (NEVER in aidlc-docs/)
- Documentation: aidlc-docs/ only
- Project structure: See code-generation.md for patterns by project type
