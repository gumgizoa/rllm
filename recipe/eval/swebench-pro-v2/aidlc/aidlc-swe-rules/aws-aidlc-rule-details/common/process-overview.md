# AI-DLC Workflow Overview

**Purpose**: Technical reference for the AI model to understand the complete workflow structure.

The workflow takes a request on an existing codebase through a fixed sequence of stages; none is
skipped. The depth of each stage adapts to the work.

## The Two Phases

• **INCEPTION PHASE**: Planning and architecture (Workspace Detection, Reverse Engineering, Requirements Analysis, Application Design)
• **CONSTRUCTION PHASE**: Design, implementation, build and test for the single unit `main` (Functional Design, Code Generation, Build and Test)

## The Workflow

• **Workspace Detection** → **Reverse Engineering** → **Requirements Analysis** → **Application Design** → **Functional Design** → **Code Generation** (Planning, Generation) → **Build and Test** → finish

## Gates (where you end your turn and wait for the user)

• **Reverse Engineering**: completion message, wait for approval
• **Requirements Analysis**: question file (when information is missing), clarification file (when answers need follow-up), then completion message and approval
• **Application Design**: questions in the plan (when information is missing), clarification file (when answers need follow-up), then completion message and approval
• **Functional Design**: questions in the plan (when information is missing), clarification file (when answers need follow-up), then completion message and approval
• **Code Generation**: plan completion message and approval (Part 1), then code completion message and approval (Part 2); no questions
• **Build and Test**: completion message and approval, then call the finish tool
• **Acceptance** (after the finish, when acceptance tests fail): fix the code, write the round's acceptance file, call the finish tool again; no gates or questions
• Workspace Detection proceeds automatically without a gate.

## Your Counterpart's Role

• **Answers questions** in question files using [Answer]: tags with letter choices (A, B, C, D, E)
• **Option "Other"** is used to give a custom answer when the provided options do not match
• **Reviews and approves** each stage before you proceed, or requests changes

## Workflow Diagram

```mermaid
flowchart TD
    Start(["User Request"])

    subgraph INCEPTION["🔵 INCEPTION PHASE"]
        WD["Workspace Detection"]
        RE["Reverse Engineering"]
        RA["Requirements Analysis"]
        AD["Application Design"]
    end

    subgraph CONSTRUCTION["🟢 CONSTRUCTION PHASE"]
        FD["Functional Design"]
        CG["Code Generation"]
        BT["Build and Test"]
    end

    Start --> WD --> RE --> RA --> AD --> FD --> CG --> BT --> End(["Complete"])
```

**Text alternative**: Workspace Detection, Reverse Engineering, Requirements Analysis, Application Design
(INCEPTION), then Functional Design, Code Generation, Build and Test (CONSTRUCTION).

## Key Principles

• **Fixed stages**: every stage above executes
• **Questions only in question files**: never ask questions in chat
• **Wait at every gate**: do not proceed without explicit approval
• **Audit trail**: log every user input verbatim in `aidlc-docs/audit.md` (the initial request by reference)
• **Code in the repository, documents in `aidlc-docs/`**
