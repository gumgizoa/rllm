# AI-DLC SWE: changes from AI-DLC v1.0.1

- Base: `awslabs/aidlc-workflows` tag `v1.0.1` (`aidlc-rules/`), copied verbatim and then edited.
- Every change below is one of the refinements of the experiment design document (section 6), or a
  consequence of running the workflow in OpenHands SDK. The principles referred to are
  P1 (minimise simulator bias), P2 (interaction maps to atoms), P3 (automatic scoring),
  P4 (protect the budget).
- In the container the rule details live at `/opt/aidlc-swe/aws-aidlc-rule-details/` (outside the
  repository); `aws-aidlc-rules/core-workflow.md` is appended to the agent's system prompt
  (`AgentContext.system_message_suffix`), the OpenHands equivalent of `CLAUDE.md` / `AGENTS.md`.

## Removed

| File or rule | Why |
| --- | --- |
| `inception/user-stories.md` | P1: the spec has no persona information |
| `inception/units-generation.md` | A task is one pull request; the whole change is the single unit `main` |
| `construction/nfr-requirements.md`, `nfr-design.md`, `infrastructure-design.md` | P1: no basis in the spec; not applicable |
| `operations/operations.md` | Placeholder stage |
| `extensions/` (security, resiliency, property-based testing) and their opt-in questions | P1: no basis in the spec |
| `common/welcome-message.md` | In OpenHands a reply without a tool call ends the turn, so "display the welcome message, then proceed" cannot happen in one turn (P4) |
| `reverse-engineering.md`: `business-overview.md`, `code-quality-assessment.md`, business-transaction interaction diagrams | P4: nine artifacts on a large repository cost too much budget |

## Changed

| File | Change | Why |
| --- | --- | --- |
| `aws-aidlc-rules/core-workflow.md` | Rewritten around the fixed stage list: Workspace Detection, Reverse Engineering, Requirements Analysis, Workflow Planning, Application Design (always), Functional Design (always, unit `main`), Code Generation (two approvals), Build and Test. Rule-details path fixed. Extension loading and welcome message dropped | Design section 6 |
| `core-workflow.md` | New "How Turns Work In This Environment": a reply without a tool call ends the turn; end the turn only at a gate | OpenHands semantics; otherwise every progress message becomes a gate |
| `core-workflow.md` | New "Finish Rule": call the finish tool only after Build and Test is approved; when information is missing write a question file instead of finishing | The SDK's FinishTool description says the opposite (finish when information is missing, questions in the finish message); the tool itself is shared with C1 and is not changed |
| `core-workflow.md` | "Never fill in an `[Answer]:` line yourself" | P3: the Gate Router treats agent-filled slots as a violation |
| `core-workflow.md` | "Each approval covers exactly ONE stage" and "wait at a gate WITHOUT calling the finish tool" | Iteration 1: agents ran several stages in one turn after one approval, and ended most gate turns with the finish tool |
| `inception/workspace-detection.md` | The completion message is written to `audit.md` and the stage proceeds without ending the turn | No gate at G0 |
| `inception/reverse-engineering.md` | Request-scoped analysis: packages related to the request in depth, everything else one line each; six artifacts plus the timestamp file | P4 |
| `inception/requirements-analysis.md` | Step 5.1 (extension opt-in) removed; "Add User Stories" option removed; next stage is always Workflow Planning. The condition for writing a question file keeps v1's wording | P1; C2 then shows whether the agent asks at all |
| `inception/workflow-planning.md` | Stage determination replaced by the fixed stage list; templates (visualization, execution plan, state, message) list only existing stages | Removed stages |
| `inception/application-design.md` | Always executes; inputs are `requirements.md` and the reverse-engineering artifacts (no `stories.md`); next stage Functional Design | P2: guaranteed recovery point for `application_design` atoms |
| `construction/functional-design.md` | Always executes; prerequisite "Units Generation complete" removed; inputs are `requirements.md` and the Application Design artifacts; `{unit-name}` is `main` | P2: guaranteed recovery point for `functional_design` atoms |
| `construction/code-generation.md` | Single unit; story references replaced by requirement traceability; deployment-artifact step (and its mention in the completion summary) dropped; new fixed Part 1 completion message `# 📝 Code Generation Plan Complete - main` with the review blocks; no repository change before plan approval | P3: the plan approval (G7) needs a machine-checkable message |
| `construction/build-and-test.md` | Five instruction documents replaced by one `build-and-test-summary.md` that records commands actually run and their results; the agent must run its own tests and the existing tests of the modules it changed; after approval, call the finish tool | v1 never requires running anything |
| `common/process-overview.md` | Rewritten for the AI-DLC SWE stage list and gates | Loaded at workflow start |
| `common/terminology.md`, `session-continuity.md`, `depth-levels.md`, `error-handling.md`, `workflow-changes.md` | Content about removed stages, units, stage skipping/adding, architecture choice (monolith/microservices), operations and deployment deleted; the remaining stage lists and examples use the current stages. `error-handling.md` gains Build and Test errors; `workflow-changes.md` drops pausing | After the final run (2026-11-19). Before, a note at the top told the agent to ignore references to removed stages; the text stayed in context and could still point to non-existent stages |
| `common/overconfidence-prevention.md` | Reduced to the guidance (principles, guidelines, red flags); the history of how v1 changed its question rules (problem statement, root cause, old vs new approach, per-stage changes including removed stages) deleted | After the final run (2026-11-19): history, not instructions |
| `inception/reverse-engineering.md` | One artifact `codebase-analysis.md` with fixed `##` sections (Package Map, Technology Stack, Related Packages, Considered and Excluded, Existing Files, Interfaces and Data Models, Dependencies, Conventions, Build and Test) instead of six documents; no diagrams. Discovery maps every top-level directory (one line each) and analyzes the related packages in depth; the related and the excluded packages are recorded with reasons. Conventions (errors, validation, naming, tests) and exact test commands are new. Package Map, Technology Stack, Related Packages, Existing Files and Build and Test always have content; the other sections may say `None - [reason]`. Later stages update the analysis when they find it wrong and log a `Codebase Analysis Update` entry in `audit.md`. The Gate Router checks at G1 that every section is present (heading matched loosely) and that the five content sections are not empty or template-only (`router.check_reverse_engineering`); the rule does not mention the check, the change request reads as the user's review | After the final run (2026-11-19): RE used the most context of any stage; a request-scoped analysis whose scope is unchecked can mislead later stages unnoticed, so the whole repository stays visible (Package Map) and the scope is recorded and checked rather than widened |
| `inception/reverse-engineering.md` (earlier edit) | AWS infrastructure items deleted: CDK stacks, deployment model, networking (VPC), infrastructure packages and services; "Brazil" build type replaced by common build systems | After the final run (2026-11-19): no basis in the tasks |
| `inception/application-design.md` (after the final run) | One `application-design.md` with the sections Components, Component Methods, Services and Component Dependencies, each with v1's content items, instead of four documents plus a consolidated `application-design.md` that repeated them. Component Dependencies covers only the dependencies the change adds or changes (existing ones are in `codebase-analysis.md`). The plan's checklist is two items (write the document, validate); the questions are unchanged | After the final run (2026-11-20): the final run wrote about 34K characters per rollout here; the consolidated document repeated the other four, and the same flow appeared in components, methods, services and the consolidation |
| `construction/functional-design.md` (after the final run) | Same three documents, same content and the technology-agnostic directive; Step 6 adds: do not repeat what `application-design.md`, `codebase-analysis.md` and `requirements.md` already record, refer to them | After the final run (2026-11-20): the business logic model and rules restated the signatures and orchestration of Application Design |
| `inception/workflow-planning.md` | Reduced to what still decides something: the depth of Application Design and Functional Design (with a reason) and, only if several packages change, the package change sequence. `execution-plan.md` holds a one-line scope, the two depths, the sequence and the stage checklist. Deleted: scope and impact analysis, component relationship mapping, risk assessment (recorded already in `requirements.md` and the reverse engineering artifacts, or settled again by Application Design, Functional Design and the Code Generation plan), the Mermaid workflow visualization (identical in every run, the stages are fixed) and the content-validation load for it. The completion message keeps its heading (`Workflow Planning Complete`, matched by the Gate Router). `application-design.md` and `functional-design.md` now use the depth from `execution-plan.md` (Application Design used to judge its own scope and complexity again) | After the final run (2026-11-19): with fixed stages the analysis no longer selects stages; it repeated earlier stages at the cost of context and a document |
| `construction/code-generation.md` (project structure) | Multi-unit layouts (microservices, monolith) deleted | After the final run (2026-11-19): one unit |
| Agent-facing rule files | No wording that describes the workflow as derived from v1 or explains why something differs from v1 (the "AI-DLC SWE" labels and "v1 wrote ..." notes). `core-workflow.md` opens with a short "Workflow Principle": every stage executes in a fixed order, depth adapts to the work; it no longer says the workflow implements one pull request. The provenance stays in this file | After the final run (2026-11-19): the agent needs the workflow, not its history |

## Added

| File | Content |
| --- | --- |
| `construction/uat.md` | What to do when the user replies to the finish with "Request Changes: acceptance tests failed": log it, return to Code Generation Part 2, then Build and Test, then finish again |
