# AI-DLC Terminology Glossary

## Core Terminology

### Phase vs Stage

**Phase**: One of the two high-level lifecycle phases in AI-DLC

- 🔵 **INCEPTION PHASE** - Planning & Architecture (WHAT and WHY)
- 🟢 **CONSTRUCTION PHASE** - Design, Implementation & Test (HOW)

**Stage**: An individual workflow activity within a phase

- Examples: Requirements Analysis stage, Code Generation stage
- Each stage has specific prerequisites, steps, and outputs
- Every stage executes, in a fixed order

**Usage Examples**:

- ✅ "The CONSTRUCTION phase contains 3 stages"
- ✅ "The Code Generation stage has two parts"
- ✅ "We're in the INCEPTION phase, executing the Requirements Analysis stage"
- ❌ "The Requirements Analysis phase" (should be "stage")
- ❌ "The CONSTRUCTION stage" (should be "phase")

## Two-Phase Lifecycle

### INCEPTION PHASE

**Purpose**: Planning and architectural decisions  
**Focus**: Determine WHAT to build and WHY  
**Location**: `inception/` directory

**Stages**:

- Workspace Detection
- Reverse Engineering
- Requirements Analysis (adaptive depth; also sets the depth of the design stages)
- Application Design

**Outputs**: Reverse engineering artifacts, requirements (with the design depths), component design

### CONSTRUCTION PHASE

**Purpose**: Detailed design and implementation  
**Focus**: Determine HOW to build it  
**Location**: `construction/` directory

**Stages**:

- Functional Design
- Code Generation - includes Part 1: Planning and Part 2: Generation
- Build and Test

**Outputs**: Functional design, code, tests, build and test summary

---

## Workflow Stages

- **Workspace Detection**: Initial analysis of workspace state
- **Reverse Engineering**: Analyzing the parts of the existing codebase related to the request
- **Requirements Analysis**: Gathering requirements (depth varies based on complexity) and setting the depth of the design stages and the order of package changes
- **Application Design**: Designing components, methods, interfaces, and services
- **Functional Design**: Business logic, business rules, validation, and error handling
- **Code Generation**: Single stage with two parts - Part 1 (Planning) creates a detailed implementation plan, Part 2 (Generation) generates code based on the plan and prior artifacts
- **Build and Test**: Building the code and running the tests

## Application Design Terms

- **Component**: A functional unit with specific responsibilities
- **Method**: A function or operation within a component with defined business rules
- **Business Rule**: Logic that governs method behavior and validation
- **Service**: Orchestration layer that coordinates business logic across components
- **Component Dependency**: Relationship and communication pattern between components

## Code Organization Terms

### Unit of Work

The scope of construction work. The whole change is one unit of work named `main`.

### Module

A logical grouping of functionality within the codebase, such as a package or directory.

**Usage**: "The authentication module"

### Component

A reusable building block within a module. Components are classes, functions, or packages that provide specific functionality.

**Usage**: "The EmailValidator component validates email addresses"

## Stage Terminology

### Planning vs Generation

- **Planning**: Creating a plan with questions and checkboxes for execution
- **Generation**: Executing the plan to create artifacts

Example (internal sub-steps within a single stage, not separate stages):

- Code Generation Part 1 (Planning) → Code Generation Part 2 (Generation)

### Depth Levels

- **Minimal**: Quick, focused execution for simple changes
- **Standard**: Normal depth with standard artifacts for typical projects
- **Comprehensive**: Full depth with all artifacts for complex/high-risk projects

## Artifact Types

### Plans

Documents with checkboxes and questions that guide execution.

- Located in the `plans/` directory of each phase
- Examples: `application-design-plan.md`, `code-generation-plan.md`

### Artifacts

Generated outputs from executing plans.

- Located in various `aidlc-docs/` subdirectories
- Examples: `requirements.md`, `application-design.md`, `functional-design.md`

### State Files

Files tracking workflow progress and status.

- `aidlc-state.md`: Overall workflow state
- `audit.md`: Audit trail of every user input (verbatim), one entry per user message

## Common Abbreviations

- **AI-DLC**: AI-Driven Development Life Cycle
- **API**: Application Programming Interface
