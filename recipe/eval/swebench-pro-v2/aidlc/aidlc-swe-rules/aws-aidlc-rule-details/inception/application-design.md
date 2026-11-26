# Application Design - Detailed Steps

## Question Files

**MANDATORY**: Application Design asks questions ONLY in these files, at exactly these paths:

- `aidlc-docs/inception/plans/application-design-plan.md`: the questions, in its `## Questions` section (`### Question [N]`)
- `aidlc-docs/inception/plans/application-design-clarification-questions.md`: follow-up questions on earlier answers (`### Clarification Question [N]`)

## Purpose

**High-level component identification and service layer design**

Application Design focuses on:

- Identifying main functional components and their responsibilities
- Defining component interfaces (not detailed business logic)
- Designing service layer for orchestration
- Establishing component dependencies and communication patterns

**Note**: Detailed business logic design happens later in Functional Design (CONSTRUCTION phase)

This stage ALWAYS executes.

## Prerequisites

- Workspace Detection must be complete
- Requirements Analysis complete (provides functional context)
- Workflow Planning approved

## Step-by-Step Execution

### 1. Analyze Context

- Read `aidlc-docs/inception/requirements/requirements.md` and `aidlc-docs/inception/reverse-engineering/codebase-analysis.md`
- Identify key business capabilities and functional areas
- Use the depth set for Application Design in `aidlc-docs/inception/plans/execution-plan.md`

### 2. Create Application Design Plan

- Generate a short plan: the design steps with checkboxes [] (Step 3), then a `## Questions` section
  with the questions (Step 4); the layout is in Step 5

### 3. Include the Design Steps in the Plan

- **ALWAYS** include these steps in the design plan:
  - [ ] Write `application-design.md`: Components, Component Methods, Services, Component Dependencies
  - [ ] Validate design completeness and consistency

### 4. Generate Context-Appropriate Questions

**DIRECTIVE**: Analyze the requirements to generate questions relevant to THIS specific application design. Use the categories below as guidance. Evaluate each category and, when in doubt about applicability, ask the question rather than skipping it — overconfidence leads to poor outcomes (see overconfidence-prevention.md).

- Write each question in the `## Questions` section of the plan as `### Question [N]`, in the format of
  `common/question-format-guide.md` (options A, B, ..., "Other" last, one `[Answer]:` line)
- Focus on ANY ambiguities, missing information, or areas needing clarification
- Generate questions wherever user input would improve design decisions
- **When in doubt, ask the question** - overconfidence leads to poor designs

**Question categories to evaluate** (consider ALL categories):

- **Component Identification** - Ask about component boundaries, organization, and grouping strategies
- **Component Methods** - Ask about method signatures, input/output expectations, and interface contracts (detailed business rules come later)
- **Service Layer Design** - Ask about service orchestration, boundaries, and coordination patterns
- **Component Dependencies** - Ask about communication patterns, dependency management, and coupling concerns
- **Design Patterns** - Ask about architectural style preferences, pattern choices, and design constraints

### 5. Store Application Design Plan

- Save as `aidlc-docs/inception/plans/application-design-plan.md` with this layout:

```markdown
# Application Design Plan

## Steps
- [ ] Write `application-design.md`: Components, Component Methods, Services, Component Dependencies
- [ ] Validate design completeness and consistency

## Questions

### Question 1
[Clear, specific question text]

A) [First meaningful option]

B) [Second meaningful option]

C) Other (please describe after [Answer]: tag below)

[Answer]: 
```

- Include all [Answer]: tags for user input
- Ensure plan covers all design aspects
- Follow-up questions do not go into the plan (Step 9)

### 6. Request User Input

- Ask user to fill [Answer]: tags directly in the plan document
- Emphasize importance of design decisions
- Provide clear instructions on completing the [Answer]: tags

### 7. Collect Answers

- Wait for user to provide answers to all questions using [Answer]: tags in the document
- Do not proceed until ALL [Answer]: tags are completed
- Review the document to ensure no [Answer]: tags are left blank

### 8. ANALYZE ANSWERS (MANDATORY)

Before proceeding, you MUST carefully review all user answers for:

- **Vague or ambiguous responses**: "mix of", "somewhere between", "not sure", "depends"
- **Undefined criteria or terms**: References to concepts without clear definitions
- **Contradictory answers**: Responses that conflict with each other
- **Missing design details**: Answers that lack specific guidance
- **Answers that combine options**: Responses that merge different approaches without clear decision rules

### 9. MANDATORY Follow-up Questions

If the analysis in step 8 reveals ANY ambiguous answers, you MUST:

- Write specific follow-up questions to `aidlc-docs/inception/plans/application-design-clarification-questions.md`:
  one `## Contradiction [N]: ...` or `## Ambiguity [N]: ...` section per issue, naming the plan questions
  it is about, with `### Clarification Question [N]` inside (see `common/question-format-guide.md`,
  Creating Clarification Questions). Do not add them to the plan
- DO NOT proceed to approval until all ambiguities are resolved
- Examples of required follow-ups:
  - "You mentioned 'mix of A and B' - what specific criteria should determine when to use A vs B?"
  - "You said 'somewhere between A and B' - can you define the exact middle ground approach?"
  - "You indicated 'not sure' - what additional information would help you decide?"
  - "You mentioned 'depends on complexity' - how do you define complexity levels?"

### 10. Generate Application Design Artifact

- Execute the approved plan to generate the design artifact
- Create `aidlc-docs/inception/application-design/application-design.md` with these `##` sections,
  in this order:
  - `## Components`:
    - Component name and purpose
    - Component responsibilities
    - Component interfaces
  - `## Component Methods`:
    - Method signatures for each component
    - High-level purpose of each method
    - Input/output types
    - Note: Detailed business rules will be defined in Functional Design (CONSTRUCTION phase)
  - `## Services`:
    - Service definitions
    - Service responsibilities
    - Service interactions and orchestration
  - `## Component Dependencies` (only the dependencies the change adds or changes; existing ones are
    in the Dependencies section of `codebase-analysis.md`):
    - Dependency matrix showing relationships
    - Communication patterns between components
    - Data flow diagrams

### 11. Log Approval

- Log approval prompt with timestamp in `aidlc-docs/audit.md`
- Include complete approval prompt text
- Use ISO 8601 timestamp format

### 12. Present Completion Message

```markdown
# 🏗️ Application Design Complete

[AI-generated summary of application design artifacts created in bullet points]

> **📋 <u>**REVIEW REQUIRED:**</u>**  
> Please examine the application design at: `aidlc-docs/inception/application-design/application-design.md`

> **🚀 <u>**WHAT'S NEXT?**</u>**
>
> **You may:**
>
> 🔧 **Request Changes** - Ask for modifications to the application design if required
> ✅ **Approve & Continue** - Approve design and proceed to **Functional Design**
```

### 13. Wait for Explicit Approval

- Do not proceed until the user explicitly approves the application design
- Approval must be clear and unambiguous
- If user requests changes, update the design and repeat the approval process

### 14. Record Approval Response

- Log the user's approval response with timestamp in `aidlc-docs/audit.md`
- Include the exact user response text
- Mark the approval status clearly

### 15. Update Progress

- Mark Application Design stage complete in `aidlc-docs/aidlc-state.md`
- Update the "Current Status" section
- Prepare for transition to next stage
