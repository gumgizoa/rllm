# AI-DLC SWE: changes from AI-DLC v1.0.1

- Base: `awslabs/aidlc-workflows` tag `v1.0.1` (`aidlc-rules/`), copied verbatim and then edited.
- Every change below is one of the refinements of the benchmark design (`docs/design.md` section 6), or a
  consequence of running the workflow in OpenHands SDK. The principles referred to are
  P1 (minimise simulator bias), P2 (interaction maps to atoms), P3 (automatic scoring),
  P4 (protect the budget).
- In the container the rule details live at `/opt/aidlc-swe/aws-aidlc-rule-details/` (outside the
  repository); `aws-aidlc-rules/core-workflow.md` is appended to the agent's system prompt
  (`AgentContext.system_message_suffix`), the OpenHands equivalent of `CLAUDE.md` / `AGENTS.md`.

## Removed

| File or rule                                                                                                              | Why                                                                                                                                   |
| ------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| `inception/user-stories.md`                                                                                               | P1: the spec has no persona information                                                                                               |
| `inception/units-generation.md`                                                                                           | A task is one pull request; the whole change is the single unit `main`                                                                |
| `construction/nfr-requirements.md`, `nfr-design.md`, `infrastructure-design.md`                                           | P1: no basis in the spec; not applicable                                                                                              |
| `operations/operations.md`                                                                                                | Placeholder stage                                                                                                                     |
| `extensions/` (security, resiliency, property-based testing) and their opt-in questions                                   | P1: no basis in the spec                                                                                                              |
| `common/welcome-message.md`                                                                                               | In OpenHands a reply without a tool call ends the turn, so "display the welcome message, then proceed" cannot happen in one turn (P4) |
| `reverse-engineering.md`: `business-overview.md`, `code-quality-assessment.md`, business-transaction interaction diagrams | P4: nine artifacts on a large repository cost too much budget                                                                         |

## Changed

Each entry gives the file, the change and why.

- `aws-aidlc-rules/core-workflow.md`
  - **Change**: Rewritten around the fixed stage list: Workspace Detection, Reverse Engineering, Requirements Analysis, Workflow Planning, Application Design (always), Functional Design (always, unit `main`), Code Generation (two approvals), Build and Test. Rule-details path fixed. Extension loading and welcome message dropped
  - **Why**: Design section 6
- `core-workflow.md`
  - **Change**: New "How Turns Work In This Environment": a reply without a tool call ends the turn; end the turn only at a gate
  - **Why**: OpenHands semantics; otherwise every progress message becomes a gate
- `core-workflow.md`
  - **Change**: New "Finish Rule": call the finish tool only after Build and Test is approved; when information is missing write a question file instead of finishing
  - **Why**: The SDK's FinishTool description says the opposite (finish when information is missing, questions in the finish message); the tool itself is shared with C1 and is not changed
- `core-workflow.md`
  - **Change**: "Never fill in an `[Answer]:` line yourself"
  - **Why**: P3: the Gate Router treats agent-filled slots as a violation
- `core-workflow.md`
  - **Change**: "Each approval covers exactly ONE stage" and "wait at a gate WITHOUT calling the finish tool"
  - **Why**: Iteration 1: agents ran several stages in one turn after one approval, and ended most gate turns with the finish tool
- `inception/workspace-detection.md`
  - **Change**: The completion message is written to `audit.md` and the stage proceeds without ending the turn
  - **Why**: No gate at G0
- `inception/reverse-engineering.md`
  - **Change**: Request-scoped analysis: packages related to the request in depth, everything else one line each (up to the final run: six artifacts plus the timestamp file; now one `codebase-analysis.md`, see below)
  - **Why**: P4
- `inception/requirements-analysis.md`
  - **Change**: Step 5.1 (extension opt-in) removed; "Add User Stories" option removed; next stage is always Workflow Planning. The condition for writing a question file keeps v1's wording
  - **Why**: P1; C2 then shows whether the agent asks at all
- `inception/workflow-planning.md`
  - **Change**: Stage determination replaced by the fixed stage list (reduced further after the final run, see below)
  - **Why**: Removed stages
- `inception/application-design.md`
  - **Change**: Always executes; inputs are `requirements.md` and the reverse-engineering artifacts (no `stories.md`); next stage Functional Design
  - **Why**: P2: guaranteed recovery point for `application_design` atoms
- `construction/functional-design.md`
  - **Change**: Always executes; prerequisite "Units Generation complete" removed; inputs are `requirements.md` and the Application Design artifacts; `{unit-name}` is `main`
  - **Why**: P2: guaranteed recovery point for `functional_design` atoms
- `construction/code-generation.md`
  - **Change**: Single unit; story references replaced by requirement traceability; deployment-artifact step (and its mention in the completion summary) dropped; new fixed Part 1 completion message `# 📝 Code Generation Plan Complete - main` with the review blocks; no repository change before plan approval
  - **Why**: P3: the plan approval (G7) needs a machine-checkable message
- `construction/build-and-test.md`
  - **Change**: Five instruction documents replaced by one `build-and-test-summary.md` that records commands actually run and their results; the agent must run its own tests and the existing tests of the modules it changed; after approval, call the finish tool
  - **Why**: v1 never requires running anything
- `common/process-overview.md`
  - **Change**: Rewritten for the AI-DLC SWE stage list and gates
  - **Why**: Loaded at workflow start
- `common/terminology.md`, `session-continuity.md`, `depth-levels.md`, `error-handling.md`, `workflow-changes.md`
  - **Change**: Content about removed stages, units, stage skipping/adding, architecture choice (monolith/microservices), operations and deployment deleted; the remaining stage lists and examples use the current stages. `error-handling.md` gains Build and Test errors; `workflow-changes.md` drops pausing
  - **Why**: After the final run (2026-11-19). Before, a note at the top told the agent to ignore references to removed stages; the text stayed in context and could still point to non-existent stages
- `common/overconfidence-prevention.md`
  - **Change**: Reduced to the guidance (principles, guidelines, red flags); the history of how v1 changed its question rules (problem statement, root cause, old vs new approach, per-stage changes including removed stages) deleted
  - **Why**: After the final run (2026-11-19): history, not instructions
- `inception/reverse-engineering.md`
  - **Change**: One artifact `codebase-analysis.md` with fixed `##` sections (Package Map, Technology Stack, Related Packages, Considered and Excluded, Existing Files, Interfaces and Data Models, Dependencies, Conventions, Build and Test) instead of six documents. One diagram, the Package Diagram (Mermaid, the related packages and their dependencies; may be `None - [reason]` when one package changes), instead of v1's architecture and component diagrams (2026-11-20: diagrams stay part of the analysis, scoped to the related packages). Discovery maps every top-level directory (one line each) and analyzes the related packages in depth; the related and the excluded packages are recorded with reasons. Conventions (errors, validation, naming, tests) and exact test commands are new. Package Map, Technology Stack, Related Packages, Existing Files and Build and Test always have content; the other sections may say `None - [reason]`. Later stages update the analysis when they find it wrong and log a `Codebase Analysis Update` entry in `audit.md`. The Gate Router checks at G1 that every section (ten) is present (heading matched loosely; a top-level heading wins over a sub-heading with the same words) and that the five content sections are not empty or template-only (`router.check_reverse_engineering`); the rule does not mention the check, the change request reads as the user's review
  - **Why**: After the final run (2026-11-19): RE used the most context of any stage; a request-scoped analysis whose scope is unchecked can mislead later stages unnoticed, so the whole repository stays visible (Package Map) and the scope is recorded and checked rather than widened
- `inception/reverse-engineering.md` (earlier edit)
  - **Change**: AWS infrastructure items deleted: CDK stacks, deployment model, networking (VPC), infrastructure packages and services; "Brazil" build type replaced by common build systems
  - **Why**: After the final run (2026-11-19): no basis in the tasks
- `inception/application-design.md` (after the final run)
  - **Change**: One `application-design.md` with the sections Components, Component Methods, Services and Component Dependencies, each with v1's content items, instead of four documents plus a consolidated `application-design.md` that repeated them. Component Dependencies covers only the dependencies the change adds or changes (existing ones are in `codebase-analysis.md`). The plan's checklist is two items (write the document, validate); the questions are unchanged
  - **Why**: After the final run (2026-11-20): the final run wrote about 34K characters per rollout here; the consolidated document repeated the other four, and the same flow appeared in components, methods, services and the consolidation
- `construction/functional-design.md` (after the final run)
  - **Change**: Same three documents, same content and the technology-agnostic directive; Step 6 adds: do not repeat what `application-design.md`, `codebase-analysis.md` and `requirements.md` already record, refer to them
  - **Why**: After the final run (2026-11-20): the business logic model and rules restated the signatures and orchestration of Application Design
- `inception/workflow-planning.md`
  - **Change**: Reduced to what still decides something: the depth of Application Design and Functional Design (with a reason) and, only if several packages change, the package change sequence. `execution-plan.md` holds a one-line scope, the two depths, the sequence and the stage checklist. Deleted: scope and impact analysis, component relationship mapping, risk assessment (recorded already in `requirements.md` and the reverse engineering artifacts, or settled again by Application Design, Functional Design and the Code Generation plan), the Mermaid workflow visualization (identical in every run, the stages are fixed) and the content-validation load for it. The completion message keeps its heading (`Workflow Planning Complete`, matched by the Gate Router). `application-design.md` and `functional-design.md` now use the depth from `execution-plan.md` (Application Design used to judge its own scope and complexity again)
  - **Why**: After the final run (2026-11-19): with fixed stages the analysis no longer selects stages; it repeated earlier stages at the cost of context and a document
- `common/workflow-changes.md` (2026-11-20)
  - **Change**: Rewritten for this workflow: change requests arrive at a gate as "Request Changes:"; apply them to the current stage, update an earlier artifact the change contradicts (do not re-run its stage), record depth changes where depths live (`execution-plan.md` for Application Design and Functional Design, `requirements.md` for Requirements Analysis), present the stage again. No confirmation questions in chat (a question file instead); backups keep the `.md` extension. Restart and stage-management procedures deleted
  - **Why**: The old text asked the user to confirm in chat (a Gate Router violation), changed the Requirements Analysis depth in `execution-plan.md` (which no longer records it) and wrote backups without the `.md` extension
- `common/error-handling.md` (2026-11-20)
  - **Change**: Asking the user means a question file or the completion message; restart and start-over procedures point to `workflow-changes.md`; backups keep the `.md` extension
  - **Why**: Same reasons as `workflow-changes.md`
- `common/question-format-guide.md`, `inception/requirements-analysis.md`, `inception/application-design.md`, `construction/functional-design.md` (2026-11-20)
  - **Change**: Question files are defined as three kinds, one kind per file: a question file (`## Question N`), a plan (`### Question N` in a `## Questions` section; AD and FD show the plan layout) and a clarification file per stage (`*-clarification-questions.md`: `### Clarification Question N` inside `## Contradiction N: ...` or `## Ambiguity N: ...` sections, with "Other" as the last option). A question heading sits one level below the heading that contains it; numbers are whole and unique within the file. Follow-ups go to the clarification file, not into the plan or the question file. A table lists the files per stage. `core-workflow.md`, `process-overview.md`, `overconfidence-prevention.md` and `error-handling.md` refer to it. The Gate Router checks the same layout (`qfile.py`)
  - **Why**: The heading format was only shown in examples, so plans used headings such as `### Design Question N`, and v1's clarification template (`### Clarification Question N`) failed the format check; 41 of 76 malformed question files in the final run had no `## Question N` heading. v1's clarification options had no "Other"
- `construction/code-generation.md` (project structure)
  - **Change**: Multi-unit layouts (microservices, monolith) deleted
  - **Why**: After the final run (2026-11-19): one unit
- Agent-facing rule files
  - **Change**: No wording that describes the workflow as derived from v1 or explains why something differs from v1 (the "AI-DLC SWE" labels and "v1 wrote ..." notes). `core-workflow.md` opens with a short "Workflow Principle": every stage executes in a fixed order, depth adapts to the work; it no longer says the workflow implements one pull request. The provenance stays in this file
  - **Why**: After the final run (2026-11-19): the agent needs the workflow, not its history
- `aws-aidlc-rules/core-workflow.md`, `common/content-validation.md` (2026-11-26)
  - **Change**: Content validation applies to files that contain a Mermaid or ASCII diagram, not to every file: "Before creating ANY file" (core-workflow Content Validation and Key Principles, the heading of `content-validation.md`) replaced; the general checklist (code blocks, special-character escaping, markdown syntax, parsing compatibility) and the "inform the user" failure step deleted; a diagram that cannot be made valid is replaced by its text alternative. The example shows the Package Diagram instead of the deleted workflow visualization. The file is still loaded at workflow start
  - **Why**: The run of 2026-11-24 read the file at start in 211 of 212 rollouts; the "ANY file" wording only prompted re-reads (16 rollouts) and checks on documents without diagrams. The general items name no method and no target in this experiment (no parser in the container, documents are not parsed), and "inform the user" invites a chat message outside a gate
- `aws-aidlc-rules/core-workflow.md`, `common/content-validation.md` (2026-11-26, markdownlint)
  - **Change**: Formatting only, no wording changed: blank lines around headings, lists and code fences; one top-level heading (the second line "When user requests software development, ALWAYS follow this workflow FIRST" is bold text, the workflow, INCEPTION and CONSTRUCTION headings are level 2 and every stage below them level 3, Build and Test and Acceptance included); no trailing colon in headings
  - **Why**: The files pass markdownlint with the root configuration of `awslabs/aidlc-workflows` (upstream disables these checks for its rule files, `aidlc-rules/.markdownlint-cli2.yaml`). The heading levels now show the stage hierarchy consistently (Build and Test was a level higher than the other Construction stages)
- `core-workflow.md`, `common/question-format-guide.md`, `common/terminology.md`, the rule files of every stage, `construction/uat.md` (2026-11-26, question files)
  - **Change**: Each stage that asks questions names its question files in a "Question Files" section of its rule file, and questions go ONLY there, at exactly that path: Requirements Analysis `requirement-verification-questions.md` and `requirement-clarification-questions.md`; Application Design the plan's `## Questions` and `application-design-clarification-questions.md`; Functional Design the plan's `## Questions` and `functional-design-clarification-questions.md`; Code Generation (both parts and acceptance rework) `construction/plans/code-generation-questions.md`. Reverse Engineering, Workflow Planning and Build and Test never ask questions (an assumption is recorded in the stage's artifact). A question goes into the file of the stage being worked on. The guide's table and its `[stage-name]-questions.md` fallback are replaced by these rules. The plans under `construction/plans/` lose the `main-` prefix (`functional-design-plan.md`, `functional-design-clarification-questions.md`, `code-generation-plan.md`); the unit is still `main`. Turns must not end with a request for permission, a choice of how to proceed or a note that the agent is waiting. Formatting only, in the files touched: they pass markdownlint (blank lines, code fence languages, the completion message templates indented into their numbered lists, the Code Generation PART headings at level 2 with their steps at level 3)
  - **Why**: The fallback name and location were not fixed, so agents wrote question files the Gate Router could not tell from other documents (`questions.md` in several places, files without `[Answer]:` lines) and asked in chat or for permission instead; the Gate Router now checks the path and sends misplaced files back
- `construction/code-generation.md`, `construction/uat.md`, `core-workflow.md` (2026-11-27)
  - **Change**: The code summary is dropped: no "Code Summary" step in the plan, no Markdown file in `aidlc-docs/construction/main/code/`, no documentation line in the Code Generation completion message, no summary update in acceptance rework; the directory leaves the core-workflow layout. Code Generation's output is the code, reviewed through the code diff at its gate
  - **Why**: The summary is read by no later stage, by no reviewer (the user-simulator reviews the code diff) and by no grader; the run of 2026-11-24 spent about 2.2K to 2.5K tokens and 2 to 3 steps per rollout on it
- `inception/reverse-engineering.md`, `core-workflow.md` (2026-11-27, workflow diet)
  - **Change**: `codebase-analysis.md` keeps five sections: Related Packages (the considered and excluded packages as one line each inside it), Existing Files, Interfaces and Data Models, Conventions, Build and Test (with the languages and build system). Package Map, Technology Stack, Considered and Excluded, Dependencies and the Mermaid Package Diagram are no longer written; the discovery steps are unchanged, so the exploration is not narrowed. The timestamp file is dropped. `common/process-overview.md` and `common/session-continuity.md` are no longer loaded at workflow start
  - **Why**: Context budget (see `out/analysis-9b-diet/`): Reverse Engineering is the largest stage (about 56K tokens in the run of 2026-11-24); the dropped sections hold what no later stage uses (a map of the whole repository, a diagram, a dependency list), and the two common files repeat core-workflow and resumption guidance that this environment never needs. The effect on the resolve rate is to be tracked in the next runs
- `inception/requirements-analysis.md`, `core-workflow.md`, the common rules, `inception/application-design.md`, `construction/functional-design.md`, `construction/code-generation.md` (2026-11-27, workflow diet)
  - **Change**: Workflow Planning is merged into Requirements Analysis: `requirements.md` ends with `## Design Depths` (the depth of Application Design and Functional Design, each with a reason) and, if several packages change, `## Package Change Sequence`. `inception/workflow-planning.md` and `execution-plan.md` are gone; Application Design, Functional Design and Code Generation read the depths and the sequence from `requirements.md`. The Gate Router has no WP stage; gate G4 is left unused so that the other gate numbers stay comparable
  - **Why**: With fixed stages, Workflow Planning only set two depths and an optional order, at the cost of a gate, a document and its reviews (about 250 structure send-backs in the 9B run of 2026-11-26)
- `construction/functional-design.md` (2026-11-27, workflow diet)
  - **Change**: One document `functional-design.md` with `## Business Rules`, `## Business Logic`, `## Data Model Changes` and, only for UI, `## Frontend`, instead of `business-logic-model.md`, `business-rules.md`, `domain-entities.md` (and `frontend-components.md`)
  - **Why**: The three documents restated one another (about 22.6K characters together in the run of 2026-11-24); the sections follow what functional-design atoms hold (rules, errors and exact messages, edge cases, defaults, processing steps, data model changes)
- `core-workflow.md`, `inception/workspace-detection.md`, the rule files of every stage, `common/workflow-changes.md`, `common/error-handling.md`, `common/terminology.md` (2026-11-27, audit and state files)
  - **Change**: `audit.md` keeps the audit trail of user inputs only: one entry per user message (stage, timestamp, the complete raw input, one line on the action); no entries for the agent's own messages, approval prompts, workspace findings, codebase analysis updates or build results, and no AI Response or Context fields. `aidlc-state.md` is the current stage and the stage checklist, created by Workspace Detection and updated once per approval (tick and Current Stage in one edit); Project Information, Workspace State, Code Location Rules and the per-stage status sections are gone. The `state_updated` compliance item now checks that the checklist ticks exactly the approved stages
  - **Why**: In the run of 2026-11-24 the two files cost about 23K and 13K tokens per rollout (the final files about 7.9K and 0.7K): agent summaries were 52% of `audit.md`, and every edit echoes its snippet back (the file editor shows the edited lines with context; `insert` does the same). The user inputs, the core of the audit trail, stay verbatim, except the initial request: its entry refers to the first user message (the task instruction, about 3K characters, stays in the conversation) instead of copying it
- Rule files, consistency pass after the workflow diet (2026-11-27)
  - **Change**: Workspace Detection starts every workflow fresh (no resumption, no greenfield or stale-artifact branches) and always continues with Reverse Engineering, which always executes; `common/session-continuity.md` is deleted. The state file is ticked with "set Current Stage to the next stage"; acceptance rework unticks Code Generation Part 2 and Build and Test (their approvals are revoked). `common/error-handling.md` loses its resumption section and its error and recovery audit formats (audit.md holds user inputs only). The question format guide ends a question turn with one line naming the file, asks follow-ups on missing or unclear answers in the clarification file instead of in chat, and states that Code Generation's follow-ups are new questions in its question file. Every completion message offers "Approve & Continue" (Functional Design and Code Generation offered "Continue to Next Stage"). Functional Design wording follows its single document; the Code Generation plan summary goes into the plan completion message instead of a separate message; Requirements Analysis records its own depth in the intent summary; Code Generation is listed among the stages that ask questions (its follow-ups are new questions in its question file) and asks instead of skipping a step it cannot implement; a corrupted state file is rebuilt from the approvals in `audit.md` without asking the user; greenfield variants are dropped
  - **Why**: An independent review of the rule files found these contradictions with the diet (the state and audit rules, the removed timestamp file, chat messages that end a turn outside a gate) and leftovers of the original resumption design, which this environment never uses
- `construction/code-generation.md`, `common/question-format-guide.md`, `core-workflow.md`, `common/error-handling.md`, `common/overconfidence-prevention.md`, `common/process-overview.md` (2026-11-29, no Code Generation questions)
  - **Change**: Only Requirements Analysis, Application Design and Functional Design ask questions. Code Generation (both parts) and acceptance never ask: `code-generation-questions.md` is gone, and where the requirements and designs leave a detail open, Code Generation records its assumption (in the plan step, or in the code completion message, which lists the assumptions made) and completes the step
  - **Why**: The interaction with the user is limited to the requirements and design stages; after them the agent works from the approved documents. In the run of 2026-11-27 Code Generation questions were the first disclosure of 10 of the 138 hidden atoms recovered in C6; corrections at the Code Generation approval gate remain
- `construction/uat.md`, `core-workflow.md` (2026-11-29, acceptance)
  - **Change**: Acceptance no longer reopens the workflow. After failed acceptance tests the agent fixes the code, writes the round's acceptance file `aidlc-docs/construction/acceptance/acceptance-round-[N].md` (Feedback Analysis, Decision Changes, Code Changes, Test Results) and calls the finish tool to submit; there are no gates, questions or reviews. Every other file under `aidlc-docs/` stays as approved (changes are rolled back), and acceptance messages are not logged in `audit.md`. The finish tool submits each round; a turn that ends with a message submits nothing
  - **Why**: Reopening Code Generation and Build and Test edited approved documents without a new approval (Functional Design in 11 of 14 rounds in the run of 2026-11-27), rewrote the build and test summary, and brought the user-simulator back into acceptance, so the effect of the acceptance feedback could not be measured alone

## Added

| File                  | Content                                                                                                                                                                 |
| --------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `construction/uat.md` | What to do when the user replies to the finish with "Request Changes: acceptance tests failed": fix the code, write the round's acceptance file, finish again to submit |
