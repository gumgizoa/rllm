# Functional Design

## Question Files

**MANDATORY**: Functional Design asks questions ONLY in these files, at exactly these paths:

- `aidlc-docs/construction/plans/functional-design-plan.md`: the questions, in its `## Questions` section (`### Question [N]`)
- `aidlc-docs/construction/plans/functional-design-clarification-questions.md`: follow-up questions on earlier answers (`### Clarification Question [N]`)

## Purpose

**Detailed business logic design for the single unit `main`**

This stage ALWAYS executes. The whole change is one unit of work named `main`.

Functional Design focuses on:

- Detailed business rules, validation logic, and constraints
- Business logic: the processing steps of the methods the change adds or changes
- Data model changes: the entities, fields and types the change adds or changes
- Technology-agnostic design (no infrastructure concerns)

**Note**: This builds upon high-level component design from Application Design (INCEPTION phase)

## Prerequisites

- Application Design must be approved (provides the component structure and method signatures)

## Overview

Design detailed business logic for the unit, technology-agnostic and focused purely on business functions.

## Steps to Execute

### Step 1: Analyze Unit Context

- Read `aidlc-docs/inception/requirements/requirements.md`
- Read `aidlc-docs/inception/application-design/application-design.md`
- Use the depth set for Functional Design in the Design Depths section of `requirements.md`
- Understand the unit's responsibilities and boundaries (the whole change)

### Step 2: Create Functional Design Plan

- Generate plan with checkboxes [] for functional design, then a `## Questions` section with the
  questions (Step 3); the layout is in Step 4
- Focus on business rules, business logic and data model changes
- Each step should have a checkbox []

### Step 3: Generate Context-Appropriate Questions

**DIRECTIVE**: Thoroughly analyze the requirements and the application design to identify ALL areas where clarification would improve the functional design. Be proactive in asking questions to ensure comprehensive understanding.

**CRITICAL**: Default to asking questions when there is ANY ambiguity or missing detail that could affect functional design quality. It's better to ask too many questions than to make incorrect assumptions.

- Write each question in the `## Questions` section of the plan as `### Question [N]`, in the format of
  `common/question-format-guide.md` (options A, B, ..., "Other" last, one `[Answer]:` line)
- Focus on ANY ambiguities, missing information, or areas needing clarification
- Generate questions wherever user input would improve functional design decisions
- **When in doubt, ask the question** - overconfidence leads to poor designs

**Question categories to consider** (evaluate ALL categories):

- **Business Logic Modeling** - Ask about core entities, workflows, data transformations, and business processes
- **Domain Model** - Ask about domain concepts, entity relationships, data structures, and business objects
- **Business Rules** - Ask about decision rules, validation logic, constraints, and business policies
- **Data Flow** - Ask about data inputs, outputs, transformations, and persistence requirements
- **Integration Points** - Ask about external system interactions, APIs, and data exchange
- **Error Handling** - Ask about error scenarios, validation failures, and exception handling
- **Business Scenarios** - Ask about edge cases, alternative flows, and complex business situations
- **Frontend Components** (if applicable) - Ask about UI component structure, user interactions, state management, and form handling

### Step 4: Store Plan

- Save as `aidlc-docs/construction/plans/functional-design-plan.md` with this layout:

```markdown
# Functional Design Plan - main

## Steps
- [ ] Write `functional-design.md`: Business Rules, Business Logic, Data Model Changes (and Frontend, only if the unit includes UI)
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
- Follow-up questions do not go into the plan (Step 5)

### Step 5: Collect and Analyze Answers

- Wait for user to complete all [Answer]: tags
- **MANDATORY**: Carefully review ALL responses for vague or ambiguous answers
- **CRITICAL**: Add follow-up questions for ANY unclear responses - do not proceed with ambiguity
- Look for responses like "depends", "maybe", "not sure", "mix of", "somewhere between"
- If ANY ambiguities are detected, write the follow-up questions to
  `aidlc-docs/construction/plans/functional-design-clarification-questions.md`: one
  `## Contradiction [N]: ...` or `## Ambiguity [N]: ...` section per issue, naming the plan questions it
  is about, with `### Clarification Question [N]` inside (see `common/question-format-guide.md`,
  Creating Clarification Questions). Do not add them to the plan
- **Do not proceed until ALL ambiguities are resolved**

### Step 6: Generate the Functional Design Document

Add the detail this stage settles; do not repeat what earlier artifacts already record. Refer to them
instead: the component responsibilities, method signatures, services and dependencies in
`application-design.md`, the existing interfaces and data models in `codebase-analysis.md`, and the
requirements in `requirements.md`.

- Create `aidlc-docs/construction/main/functional-design/functional-design.md` with these `##` sections:
  - `## Business Rules`: validation, errors with their exact messages, edge cases, precedence and
    default values; one line per rule
  - `## Business Logic`: for each method the change adds or changes, its processing steps
  - `## Data Model Changes`: the entities, fields and types the change adds or changes, or
    `None - [reason]`
  - `## Frontend` (only if the unit includes frontend/UI): component structure, props and state, user
    interaction flows, form validation, and the backend endpoints each component uses

### Step 7: Present Completion Message

- Present completion message in this structure:
  1. **Completion Announcement** (mandatory): Always start with this:

     ```markdown
     # 🔧 Functional Design Complete - main
     ```

  2. **AI Summary** (optional): Provide structured bullet-point summary of functional design
     - Format: "Functional design has created [description]:"
     - List the business rules and validation logic defined
     - List the methods whose processing steps are designed
     - Mention the data model changes
     - DO NOT include workflow instructions ("please review", "let me know", "proceed to next phase", "before we proceed")
     - Keep factual and content-focused
  3. **Formatted Workflow Message** (mandatory): Always end with this exact format:

     ```markdown
     > **📋 <u>**REVIEW REQUIRED:**</u>**  
     > Please examine the functional design at: `aidlc-docs/construction/main/functional-design/functional-design.md`



     > **🚀 <u>**WHAT'S NEXT?**</u>**
     >
     > **You may:**
     >
     > 🔧 **Request Changes** - Ask for modifications to the functional design based on your review  
     > ✅ **Approve & Continue** - Approve functional design and proceed to **Code Generation**

     ---
     ```

### Step 8: Wait for Explicit Approval

- Do not proceed until the user explicitly approves the functional design
- Approval must be clear and unambiguous
- If user requests changes, update the design and repeat the approval process

### Step 9: Record Approval and Update Progress

- Log the user's response in `aidlc-docs/audit.md` (its complete raw text)
- When the user approves, tick Functional Design in `aidlc-docs/aidlc-state.md` and set Current Stage to the next stage, in one edit
