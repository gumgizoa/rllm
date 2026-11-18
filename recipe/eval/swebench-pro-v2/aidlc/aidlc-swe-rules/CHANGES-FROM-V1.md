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
| `construction/code-generation.md` | Single unit; story references replaced by requirement traceability; deployment-artifact step dropped; new fixed Part 1 completion message `# 📝 Code Generation Plan Complete - main` with the review blocks; no repository change before plan approval | P3: the plan approval (G7) needs a machine-checkable message |
| `construction/build-and-test.md` | Five instruction documents replaced by one `build-and-test-summary.md` that records commands actually run and their results; the agent must run its own tests and the existing tests of the modules it changed; after approval, call the finish tool | v1 never requires running anything |
| `common/process-overview.md` | Rewritten for the AI-DLC SWE stage list and gates | Loaded at workflow start |
| `common/overconfidence-prevention.md`, `workflow-changes.md`, `error-handling.md`, `terminology.md`, `session-continuity.md`, `depth-levels.md` | A note at the top: removed stages and extensions do not exist; ignore references to them. Content otherwise unchanged | Reference files; editing them fully adds no value |

## Added

| File | Content |
| --- | --- |
| `construction/uat.md` | What to do when the user replies to the finish with "Request Changes: acceptance tests failed": log it, return to Code Generation Part 2, then Build and Test, then finish again |
