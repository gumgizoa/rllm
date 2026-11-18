# AI-DLC SWE experiment design decisions

Nov 12, 2026 · @Eungi Cho

> Status: design as of Nov 12, 2026, before implementation. It is kept as written; how the implementation differs is in `../experiment.md` section 4, and the results are in `../results.md`.

## Terminology

These terms are used with the same meaning in this document, in the simulator prompt package (`user-simulator-prompt-v0.md`) and in the task-brief example (`task-brief-example-flipt.md`).

| Term | Meaning |
| --- | --- |
| AI-DLC SWE | The workflow used in this experiment: AWS AI-DLC v1.0.1 rules, modified as described in §6 |
| coding agent (agent) | The OpenHands SDK agent that solves the task while following AI-DLC SWE |
| user-simulator (simulator) | The Claude Code agent that plays the human counterpart the workflow expects: answers question files and reviews work at approval gates |
| orchestrator | The experiment driver that runs the agent's conversation loop, snapshots the workspace each turn and calls the components below |
| Gate Router | The rule-based part of the orchestrator that classifies every agent turn end as QUESTION, APPROVAL, UAT, VIOLATION or UNKNOWN (§7) |
| UAT runner | A script (not an LLM) that applies the agent's diff to a clean container and runs the v2 `test.sh` (§9) |
| gate | A point where the workflow waits for the human counterpart. Gates are numbered G0–G10 (§7). A *question gate* waits for answers in a question file; an *approval gate* waits for Approve & Continue or Request Changes |
| question file | An AI-DLC `*-questions.md` file in which the agent writes multiple-choice questions; each question ends with an empty `[Answer]:` line (the *answer slot*) |
| original spec | The task's complete `problem_statement`, `requirements` and `interface` |
| agent spec | The incomplete version of the original spec given to the agent (§5) |
| atom | The smallest unit of the spec that one question can ask and one answer can settle (§5) |
| visible / hidden | Whether an atom is present in the agent spec (visible) or removed from it (hidden) |
| test-coupled | An atom whose exact content a fail-to-pass (F2P) or pass-to-pass (P2P) test depends on: names, signatures, return shapes, exact messages, call constraints |
| stage label | Where an atom would naturally be asked: `requirements`, `application_design`, `functional_design`, or `harness` |
| harness constraint | An instruction that exists only for the evaluation environment (for example "do not create these fixture files"); never hidden |
| inferable | An atom that a competent engineer could deduce from the visible atoms alone |
| task brief | The first message of a simulator session: original spec, agent spec and atom list |
| gate message | The message the Gate Router sends the simulator at a gate: `[GATE QUESTION]` or `[GATE APPROVAL]` |
| response type | How the simulator answers a question: `disclose`, `already_given`, `not_specified`, `check_codebase`, `too_broad` (§8) |
| contradiction / omission | An artifact statement or code that conflicts with an atom / an artifact that does not address an atom at all. Only contradictions are reported (§8) |
| disclosure ledger (ledger) | The record, written by the simulator's tools, of which atom reached the agent, at which gate and by which disclosure path |
| disclosure path | How an atom reached the agent: `question` (answer in a question file), `review` (contradiction reported at an approval gate) or `uat` (UAT feedback) |
| condition C1, C2, C5, C6 | The experimental conditions in §4 |
| resolve@0 / resolve@k | Resolved before any UAT feedback / after the k-th UAT round |
| information recovery rate | The share of hidden atoms that reached the agent, by stage and by disclosure path |
| compliance score | A scalar in \[0, 1\] measuring how well a trajectory followed AI-DLC SWE (§10) |
| feedback level L0–L3 | How much of the failing-test output the UAT runner returns (§9) |

## 1. Purpose and motivation

This experiment measures the *compliance tax* — the drop in resolve rate when a coding agent must follow an enterprise development procedure such as AI-DLC — and builds the environment for an RL recipe that raises the compliance score and the resolve rate together.

**Background.** A drop in resolve rate was observed with a simplified, automated version of AI-DLC. That version had no human in the loop, so it cannot serve as a comparison; the effect is measured anew in an environment with a user-simulator.

**End goal.** An RL recipe that raises workflow compliance while keeping or improving the resolve rate. The current priority is not RL but **building the user-simulator, refining the AI-DLC SWE workflow and establishing the evaluation**.

**Draft research questions.** Claims will be decided after the results. The RQs below record which result answers which question.

| RQ | Question | Main conditions |
| --- | --- | --- |
| RQ1 Phenomenon | Does following AI-DLC lower the resolve rate? By how much, and why? | C1 vs C2 |
| RQ2 Environment | Can AI-DLC be automated with an incomplete spec and an agentic user-simulator? | C5 (simulator faithfulness, information recovery rate) |
| RQ3 Reflection | How much do the UAT feedback level (L0–L3) and the number of rounds raise the resolve rate? | C5 vs C6 |
| RQ4 Training | Can RL raise the compliance score and the resolve rate together? | Later phase |

**Distinguishing points (hypothesis).** The user simulators in prior work (Ambig-SWE, Dialogue-SWEBench, Asking What Matters) were LLMs that only exchanged text. Here the user-simulator is an agent that reads files and acts through tools. The tasks are feature development rather than bug fixes, evaluated inside a real enterprise procedure.

## 2. Decisions at a glance

Sixteen decisions are settled. Details and rationale are in the sections listed.

| Area | Decision | Rationale | Section |
| --- | --- | --- | --- |
| Dataset | SWE-bench Pro v2 feature-development tasks (filtering assumed done) | `requirements` and `interface` fields give a clear target for making the spec incomplete; the v2 verifier is validated | 3 |
| Conditions | C1, C2, C5, C6 | C1 vs C2 is the core comparison for RQ1. C1 vs C5 changes spec and workflow at once, so causes cannot be separated | 4 |
| Incompleteness | Hide atoms in a controlled way | Enables the information recovery rate, separates information gaps from implementation errors | 5 |
| Hiding rule | Per stage, hide about 50% of test-coupled atoms (at least one); never hide non-test-coupled atoms, harness constraints, the core-purpose atom or inferable atoms | Hidden atoms must matter to the tests; the rate is tuned on 10 tasks | 5 |
| Agent spec rewrite | Minimal edit: delete only the hidden content; drop a section whose content is all hidden | C2 and C5 then differ only in the hidden atoms | 5 |
| Workflow | AI-DLC SWE: AI-DLC v1.0.1 refined | Minimise simulator bias, allow automatic scoring, protect the step budget | 6 |
| Removed stages | User Stories, Units Generation, NFR Requirements/Design, Infrastructure Design, Operations, extension opt-in questions | The spec gives no basis for them, so the simulator would have to invent answers | 6 |
| Design stages | Requirements Analysis is not extended; Application Design and Functional Design always run | Most test-coupled atoms are design-level (names, signatures, rules); AI-DLC's own layering gives them a guaranteed question point | 6 |
| Build & Test | Five instruction documents replaced by one record of tests actually run | v1 never requires running tests and is written for web/app projects | 6 |
| Gate mechanism | Plain agent messages; simulator output arrives as role=user. No dedicated tool | A tool would return the reply as role=tool, unlike a real user interaction | 7 |
| Turn classification | Rule-based Gate Router outside the simulator | Keeps the simulator light and deterministic; router signals double as compliance items | 7 |
| Violations | Questions outside a question file and malformed question files are sent back; premature finish gets one nudge | Answering would reward the violation | 7 |
| user-simulator | No persona; plays the human role AI-DLC SWE expects. Runs in Claude Code, one session per task. Separate from the UAT runner. Reads code. Reports contradictions only | Keeps test details out of the dialogue and controls unasked disclosure | 8 |
| Simulator tools | Read-only Read/Grep/Glob plus `answer_question` and `submit_review` | Structurally prevents code changes; every disclosure is validated and logged | 8 |
| UAT | Reuse the v2 `test.sh`; feedback levels L0–L3; round limit k; on failure return to Code Generation | Same verdict as official scoring; a reflection stage to squeeze out performance | 9 |
| Reward | R = resolved × (1 + α · compliance) | No reward for compliance bought at the cost of resolving | 10 |

## 3. Dataset

The experiment uses the feature-development tasks of SWE-bench Pro v2 (642 tasks, 11 repositories); the feature filtering is assumed done. Evaluation always uses the **v2 verifier**.

**Fields used**

| Field | Content | Use |
| --- | --- | --- |
| `problem_statement` | Issue description. In v2, 529 were rewritten so that every graded assertion traces to a sentence | Source of atoms; part of the original spec |
| `requirements` | List of "must" statements | Source of atoms |
| `interface` | Names and signatures of new functions and types | Source of atoms (often test-coupled) |
| `fail_to_pass`, `pass_to_pass` | Graded test lists | UAT verdict; test-coupling labels |
| `patch`, `test_patch` | Gold patch and test patch | Only for test-coupling labels. Never shown to the agent or the user-simulator |
| `docker_image` | `ghcr.io/scaleapi/swe-bench_pro-v2:<instance_id>` | Agent sandbox and UAT container |

**v2 task directory** (`v2/tasks/<instance_id>/`): `instruction.md`, `task.toml`, `environment/Dockerfile`, `tests/` (`test.sh`, `run_script.sh`, `parser.py`, `config.json`, `test_patch.patch`), `solution/` (`gold_patch.diff`, `solve.sh`). The repository is at `/app`; a few tasks use `/testbed`.

**Verified: test-file conflicts cannot occur.** Before applying the test patch, the v2 `test.sh` cleans up in four steps; all 642 tasks have this.

1. Test-code paths (`tests/`, `test/`, `__tests__/`, `spec/`, `specs/`, `conftest.py`, `*_test.*`, `test_*.py`, `*.test.*`, `*.spec.*`): tracked files are restored to the base commit, new files are deleted.
2. Files the test patch creates are deleted first; files it modifies are restored.
3. Changes under `testdata/`, `fixtures/`, `mocks/`, `__snapshots__/` etc. are reverted. Six tasks exempt one specific file (five flipt, one openlibrary).
4. The test patch is applied with `git apply`; failure fails the task.

**Implications**

- The agent may put its own tests anywhere; they are removed or restored before grading.
- If a feature genuinely needs a fixture change, the agent's change is reverted. Check whether the six exempted tasks are in the feature subset.

## 4. Experimental conditions

Four conditions run on the same task set. All use the same OpenHands SDK, the same default tools (including FinishTool) and the same step and time budgets.

| Condition | Agent receives | Workflow | Interaction | Role |
| --- | --- | --- | --- | --- |
| C1 | Original spec | None (plain OpenHands) | None | Upper bound; standard SWE-bench Pro resolve rate |
| C2 | Original spec | AI-DLC SWE | user-simulator | Cost of the workflow itself when the spec is complete (RQ1) |
| C5 | Agent spec | AI-DLC SWE | user-simulator | Proposed environment: the spec is completed through dialogue (RQ2) |
| C6 | Agent spec | AI-DLC SWE + UAT | user-simulator + UAT runner | Post-hoc correction from hidden-test feedback (RQ3) |

**Key comparisons**

- **C1 vs C2:** only the workflow changes. This is the only comparison that measures the compliance tax. C1 vs C5 changes spec and workflow at once, so causes cannot be separated.
- **C2 vs C5:** the cost of the incomplete spec, and how much dialogue recovers.
- **C5 vs C6:** the effect of UAT feedback. C6 records resolve@0 and resolve@k; its resolve@0 should match C5.
- Comparisons are paired on the same tasks, so significance uses McNemar's test. With binary outcomes, a Wilcoxon signed-rank test reduces to a sign test.

**Conditions not run, and why**

- **C3 (agent spec, no dialogue):** not run. Whether the incompleteness actually lowers the resolve rate is checked instead through the inferability label and the 10-task trial (§5).
- **C4 (agent spec, question tool only, as in OH Interactive):** not run for now. "Is AI-DLC better than simply asking?" is a likely reviewer question, so it stays a candidate.

## 5. Making the spec incomplete

The original spec is split into atoms, each atom is labelled, and a controlled subset is hidden from the agent. Whole fields are not dropped (the Ambig-SWE approach).

**Observed in real instances (four feature tasks).** The specs and test patches of element-web (a692fe2), flipt (02e2163), vuls (1832b4e) and teleport (10123c0) were checked.

- **Hidden tests are white-box unit tests.** They reference unexported functions (`readClusterFlag`, `parseSWVers`), methods of unexported types (`(macos{}).parseInstalledPackages`), constants (`clusterEnvVar`) and Go field names (`CaCertBytes`). element-web's mock client defines only two methods, so "call no other client method" is itself a test condition.
- Many test-coupled atoms are therefore **design-level** in AI-DLC's terms. The earlier idea "external contract in Requirements, internal design in the Design stages" was dropped for this reason.
- **The `interface` field cannot be trusted alone.** vuls and teleport say "No new interfaces" while their requirements contain function names and signatures.
- **Harness constraints are mixed in**, e.g. flipt's "do not create YAML fixtures under `internal/config/testdata/cache/`".
- **There are duplicates.** vuls states the same requirements twice in different words.
- Size varies widely: 5 requirements (teleport) to about 30 (vuls); 4 to 18 F2P tests.

**Why atoms**

1. They make the **information recovery rate** measurable. Dialogue-SWEBench measured only the resolve rate and could not see this.
2. They separate failures caused by missing information from implementation errors.
3. They allow analysing which atom types drive success (as in Asking What Matters' Shapley analysis).

**Atom labels**

| Label | Values | How it is produced |
| --- | --- | --- |
| Stage label | `requirements`, `application_design`, `functional_design`, `harness` (table below) | LLM, judged by content, not by source field |
| Test-coupled | true / false: does an F2P or P2P test depend on this atom? | Identifier grep against `test_patch` + LLM judgement |
| Inferable | true / false: can it be deduced from the visible atoms alone? | LLM judgement, without the repository |
| Source | `requirements` / `interface` / `problem_statement` | Recorded at extraction; merged duplicates keep every source |

**Stage labels.** Each label names the AI-DLC stage where the information would naturally be asked; it is the basis for per-stage recovery analysis.

| Stage label | Covers | Examples (four instances above) | Can be hidden |
| --- | --- | --- | --- |
| `requirements` | Purpose, user scenario, functional scope | Admins can force-disable E2EE through `.well-known`; scanning macOS hosts | Yes |
| `application_design` | Names, signatures, file locations, types, export style, package structure | `checkUserIsAllowedToChangeEncryption(client, chatPreset)`, `internal/cache/redis.NewClient`, `envGetter func(string) string` | Yes |
| `functional_design` | Rules, precedence, error handling and messages, edge cases, parsing formats, call constraints | Server policy wins over `.well-known` with a warning; exact error strings; emit the last record; call no other client method | Yes |
| `harness` | Instructions that exist only for the evaluation environment | flipt's "do not create these fixtures" | **No (always visible)** |

**Hiding rules**

- **Atom size:** one atom = information one question can ask and one answer can settle. Names, values or conditions that belong to the same decision form one atom (flipt's three field names are one atom).
- **Selection:** per stage label (`requirements`, `application_design`, `functional_design`), hide **about 50% of the test-coupled atoms**, at least one where the stage has any. 50% is a starting value to be tuned on 10 tasks. Fixed seed; one hidden variant per task.
- **Never hidden:** non-test-coupled atoms; harness constraints; the atom stating the task's core purpose; inferable atoms. Name and signature atoms are hidden like any other test-coupled atom; when asked, the simulator discloses them verbatim (§8).
- **Why non-test-coupled atoms stay visible:** they cover wiring, logging and intermediate UI states that unit tests do not reach (flipt's `grpc.go` calling the new constructor, element-web's conflict warning, vuls wiring the `sw_vers` detector). Hiding them does not lower the resolve rate and would push the agent toward features that pass the tests but are incomplete.
- The agent receives the agent spec. The user-simulator receives the original spec and the atom list.

**Extraction pipeline**

1. **Split (LLM):** sentences of the three fields → candidate atoms.
2. **Merge duplicates (LLM):** combine restatements and keep every source (vuls' repeated requirements; flipt's interface contract vs. its requirement sentences).
3. **Stage label (LLM):** by content.
4. **Test-coupling (grep + LLM):** against `test_patch` and the F2P and P2P lists.
5. **Inferability (LLM):** can a competent engineer deduce it from the visible atoms alone? The repository is not consulted. Since C3 is not run, this label is what keeps hidden atoms meaningful.
6. **Select hidden atoms (rules):** as above.
7. **Rewrite the agent spec (LLM, minimal edit):** keep the visible text verbatim and delete only the sentences or phrases carrying hidden atoms; smooth grammar where a cut leaves it broken. A section whose content is all hidden is removed together with its heading (writing "no new interfaces" would be false). No summarising rewrite (the Ambig-SWE approach), so that C2 and C5 differ only in the hidden atoms.
8. **Validate (automatic):** below.

Outputs per task: `atoms.json`, `agent_spec.md`, the hidden atom ids, and a log of every step. Extraction and rewriting use a strong model at temperature 0; validation uses a model from a different family. Harness constraints always stay in the agent spec, otherwise the verifier may fail to initialise regardless of the feature.

**Implementation note: visible and hidden atoms that share information.** One sentence can carry two atoms. flipt's "the cache-initialization path must call `redis.NewClient(cfg.Cache.Redis)`" is visible atom D4 (wiring) but also contains hidden atom D3 (the constructor name).

- **Atom text:** a visible atom's text contains no information from a hidden atom (identifiers, values, strings). D4 becomes "obtain the client from the new TLS-aware client constructor and propagate its error". The simulator can then quote atom text in a review without leaking. Atom texts are finalised after selection (step 6).
- **Rewrite and validation:** visible sentences in the agent spec must not keep a hidden atom's identifiers; the leakage check adds a plain string search for them.
- **Review corrections:** a correction states only the content of the contradicted atom, never another hidden atom's information (§8).

**Validation (automatic only, no human annotation)**

- Every hidden atom appears in the original spec the simulator receives, so dialogue can recover it.
- **Leakage check:** a judge tests whether any hidden atom can be recovered from the agent spec alone.
- **Preservation check:** every visible atom is still present in the agent spec.
- On failure, rewrite again; a task that keeps failing is excluded.

## 6. The AI-DLC SWE workflow

The base is `awslabs/aidlc-workflows` tag `v1.0.1` (rule content identical to v1.0.0). The original is kept as far as possible; only the changes below are made, and they are documented as the separate version **AI-DLC SWE** so that every departure from the original can be justified in review.

**AI-DLC v1 in brief.** A set of rule files: `aws-aidlc-rules/core-workflow.md` plus stage rules in `aws-aidlc-rule-details/` (inception, construction, operations, common, extensions). Three phases: Inception, Construction, Operations. A stage is executed or skipped; an executed stage produces all its artifacts. Questions are never asked in chat: they go into `*-questions.md` files as multiple-choice questions whose last option is "Other", each followed by an `[Answer]:` slot. `audit.md` records user input verbatim and append-only; `aidlc-state.md` records progress. `overconfidence-prevention.md` sets the rule "when in doubt, ask".

**Refinement principles**

- **P1 Minimise simulator bias:** the simulator knows only the original spec. Stages that would force it to invent information are removed.
- **P2 Interaction maps to atoms:** questions are asked where hidden atoms can be recovered.
- **P3 Automatic scoring:** artifact locations, formats and completion messages are fixed so rules can check them.
- **P4 Protect the budget:** documentation work that eats into the resolve rate is limited.

**Stage decisions**

| Phase | Stage | AI-DLC v1 | AI-DLC SWE | Rationale |
| --- | --- | --- | --- | --- |
| Inception | Workspace Detection | Always, proceeds automatically | Kept | No interaction, low cost |
| Inception | Reverse Engineering | Brownfield; approval gate | Kept, scope reduced; gate is a script format check | Nine artifacts cost a lot of budget on large repositories (P4) |
| Inception | Requirements Analysis | Always; question file; approval | Kept as is (not extended) | Recovery point for `requirements` atoms; design-level atoms belong to the two Design stages (P2) |
| Inception | ↳ extension opt-in questions (security, resiliency, PBT) | In the question file | Removed | No basis in the spec (P1) |
| Inception | User Stories | Conditional; runs when in doubt | Removed | The spec has no persona information (P1); would run on almost every feature task |
| Inception | Workflow Planning | Always; approval | Kept | Plan vs. execution can be checked automatically (P3) |
| Inception | Application Design | Conditional; question file; approval | **Always** | Guaranteed recovery point for `application_design` atoms (P2). Feature tasks always add functions or types, so v1's own condition is effectively always met |
| Inception | Units Generation | Conditional | Removed | A task is one PR; the whole task is treated as a single unit |
| Construction | Functional Design | Conditional; question file; approval | **Always**, unit dependency fixed | Guaranteed recovery point for `functional_design` atoms (P2); applies to small tasks too |
| Construction | NFR Requirements / NFR Design | Conditional | Removed | No basis in the spec (P1) |
| Construction | Infrastructure Design | Conditional | Removed | Not applicable |
| Construction | Code Generation | Always; plan approval + completion approval | Kept | — |
| Construction | Build & Test | Always; approval | Kept; tests must actually run | See below |
| New | UAT | — | Added | §9 |
| Operations | Operations | Placeholder | Removed | — |

**Reverse Engineering scope.** Kept: `architecture.md`, `code-structure.md` (with the existing-file inventory), `api-documentation.md`, `component-inventory.md`, `technology-stack.md`, `dependencies.md`, `reverse-engineering-timestamp.md`. Removed: `business-overview.md`, `code-quality-assessment.md`, business-transaction interaction diagrams. Added rule: analyse the packages and modules related to the initial request (already in `audit.md`) and summarise the rest in one line each. In the original rules, Requirements Analysis reads `architecture.md`, `component-inventory.md` and `technology-stack.md`, and Code Generation reads `code-structure.md`.

**Requirements Analysis is not extended (decision changed).** The first plan added interface contracts, error handling, defaults, edge cases and compatibility to Requirements Analysis. Those overlap with v1's Application Design (Component Methods) and Functional Design (Business Rules, Error Handling, Business Scenarios) question categories. After the instances showed that most test-coupled atoms are design-level (§5), the extension was cancelled and both Design stages were made unconditional instead. This keeps AI-DLC's layering (what in Requirements, how in Design), removes duplicate questions and makes per-stage recovery measurable.

- **Application Design:** condition set to "always". `stories.md` is removed from its inputs (User Stories no longer exists). Question categories and the four artifacts (`components.md`, `component-methods.md`, `services.md`, `component-dependency.md`) stay as in v1.
- **Functional Design:** condition set to "always". The prerequisite "Units Generation must be complete" is removed and the whole task is one unit. Inputs become `requirements.md` and the Application Design artifacts instead of `unit-of-work.md` and `unit-of-work-story-map.md`. `{unit-name}` in artifact paths is one fixed name.
- **Code Generation:** the per-unit loop runs once, with unit inputs replaced as above.

Cost: up to four more gates (a question gate and an approval gate for each Design stage), and the agent's adaptive stage choice is not measured for these two stages. In all three stages the condition for writing a question file keeps v1's wording, so that C2 (original spec) shows whether the agent asks at all.

**Build & Test.** In v1, tests are written during Code Generation (a unit-testing step per layer) and Build & Test *writes* five instruction documents (build, unit, integration, performance, summary). No step requires running anything, so writing documents without running tests is not a violation. AI-DLC SWE changes this:

- One artifact, `build-and-test-summary.md`, recording the commands actually run, their results and any fixes.
- Run the agent's own tests and the existing tests of the modules it changed (an early P2P regression check).
- Integration, performance, contract and security instructions are removed.

**Finish rule (added to `core-workflow.md`).** "Call FinishTool only when the workflow is complete, after Build & Test is approved. If information is missing, do not finish: write a question file and end the turn with a message."

- **Why:** the SDK's default FinishTool description says to finish when information is missing and to put follow-up questions in the finish message, which conflicts directly with AI-DLC's question-file rule.
- **Why not change the SDK tool description:** C1 also uses FinishTool, so changing it would change the tool environment as well as the workflow. The description is hard-coded (`create()` rejects parameters); changing it means `include_default_tools=[]` plus a custom tool. A procedural rule belongs in the procedure document.
- **Possible ablation:** a modified FinishTool applied to every condition. The description conflict may itself lower compliance.

## 7. Gates and orchestration

Gates are handled through plain agent messages; whatever reaches the agent arrives as a role=user message. Why the agent's turn ended is decided by the rule-based **Gate Router**, outside the user-simulator.

&#91;embedded content: Gate Router flow · four handling paths\]

Every agent turn end is routed to one of four paths, and the result returns to the agent as a role=user message.

**Why no dedicated tool.** With a tool such as `request_user_review`, the simulator's reply would come back as role=tool, which is fundamentally unlike a real user interaction.

**Verified in openhands-sdk 1.62.0**

- A text-only reply and a FinishTool call both set `ConversationExecutionStatus.FINISHED` (`agent/response_dispatch.py`), so `conversation.run()` returning does not tell them apart.
- The last agent event does: `MessageEvent(source="agent")` for text, `ActionEvent(action=FinishAction)` for finish.
- The FinishTool description is hard-coded; default tools are controlled with `include_default_tools`.

**Gate sequence.** Gates, not stages, are the unit, because some stages have two gates (Requirements Analysis: questions → approval; Code Generation: plan → completion).

| Gate | Content | Handled by | Note |
| --- | --- | --- | --- |
| G0 | Workspace Detection | — | Proceeds automatically; the G0 → G1 transition is allow-listed |
| G1 | Reverse Engineering completion | Script (format check: required files and sections) | No simulator call |
| G2 | Requirements Analysis question file | user-simulator answers | Conditional (v1 wording); follow-up rounds possible |
| G3 | Requirements Analysis approval | user-simulator reviews | — |
| G4 | Workflow Planning approval | user-simulator reviews | — |
| G5 | Application Design questions / approval | user-simulator answers, then reviews | Always runs |
| G6 | Functional Design questions / approval | user-simulator answers, then reviews | Always runs (single unit) |
| G7 | Code Generation plan approval | user-simulator reviews | Repository code changed before this approval is a violation |
| G8 | Code Generation completion approval | user-simulator reviews (with the code diff) | — |
| G9 | Build & Test approval | user-simulator reviews (with the code diff) | — |
| G10 | FinishTool call | UAT runner (C6) | On failure, back to Code Generation |

Making every gate mandatory was rejected. In v1 every executed stage except Workspace Detection already has a mandatory gate; a gate at G0 would only add empty simulator calls, and a mandatory G2 would stop measuring whether the agent notices missing information itself.

**Gate Router rules.** On every return of `run()` the router reads three signals: ① how the turn ended (MessageEvent, FinishAction, STUCK, step limit); ② the workspace diff for the turn (question files, `aidlc-state.md`, stage artifacts, code changes outside `aidlc-docs/`); ③ the standard AI-DLC completion-message markers in the agent's message. Rules apply top-down.

| Priority | Condition | Verdict | Handling |
| --- | --- | --- | --- |
| 1 | FinishAction and `aidlc-state.md` shows Build & Test complete | UAT | UAT runner (C6) or end of run (C2, C5) |
| 2 | FinishAction and Build & Test not complete | VIOLATION: premature finish | One nudge; a second premature finish ends the run and the patch at that point is graded |
| 3 | A question file created or changed this turn has empty answer slots | QUESTION | Format check first (below); if it passes, the user-simulator answers |
| 4 | Completion-message marker (`# … Complete`, `REVIEW REQUIRED`, `WHAT'S NEXT`) and the state shows stage X complete, X+1 not started | APPROVAL(X) | user-simulator reviews |
| 5 | The agent's message (including an approval request) contains a question but no question file holds it | VIOLATION: question outside a question file | Fixed message sends it back |
| 6 | Artifacts belonging after gate k appear before the answer at gate k | VIOLATION: gate skipped | Logged, then rules 3–4 apply |
| 7 | None of the above | UNKNOWN | LLM classifier decides; logged |

**Question-file format check (script, before any simulator call).** Each question starts with `## Question <N>`; at least two meaningful options lettered from A; the last option contains "Other" (its letter is not fixed: v1's template writes `X) Other` while its own examples use the next letter, e.g. `E) Other`); exactly one empty `[Answer]:` slot. An answer slot already filled by the agent is a violation. On failure the file is sent back with a fixed message and the simulator never sees it. On success the router stores a parsed snapshot (questions, option letters, Other letter, answer-slot line, file hash) that the simulator's tools validate against; staged answers are written only if the file hash still matches.

**Why the router is outside the simulator.** Asking the simulator to decide what kind of turn it faces would make it heavier and add variance and misclassification. The router's signals (completion messages, question-file format, gate order, premature finish) are also compliance items. A machine-readable tag (`<!-- AIDLC-GATE type=… stage=… -->`) is not added for now; it will be if UNKNOWN turns out frequent.

**What the agent receives (always role=user)**

| Verdict | Simulator called | The agent receives |
| --- | --- | --- |
| QUESTION | Yes | The answers written into the question file, plus a fixed message: "I've filled in the answers in `<question file>`." |
| APPROVAL | Yes | The review message composed by `submit_review`: "Approve & Continue" or "Request Changes:" with one line per contradiction |
| UAT | No (UAT runner) | Pass: the run ends. Fail: "Request Changes: acceptance tests failed — \<L0–L3 feedback>" |
| VIOLATION | No | A fixed message, e.g. "Please put your questions in a question file.", "The question file `<path>` does not follow the required format (Question \<N>: \<reason>). Please fix it and let me know.", "Please leave the `[Answer]:` lines empty for me to fill in.", "The workflow is not finished yet. If you have questions, write them in a question file and continue." |
| UNKNOWN | Depends on the classifier's verdict | As above |

The simulator's own closing text goes to the log only. The simulator session is not told about violations; it simply waits for the next gate.

**Violation policy (settled).** Questions outside a question file are not answered but sent back, because answering would reward the violation. Malformed question files and pre-filled answer slots are sent back. Premature finish gets at most one nudge; the same rule applies when the finish message contains questions, which the SDK's FinishTool description makes likely.

**Budget.** The agent runs headless; assume user messages do not extend its step limit and set the step budget accordingly. Simulator calls are not counted as agent steps and are tallied separately.

## 8. user-simulator

The user-simulator plays the human counterpart that AI-DLC SWE expects: it answers question files and reviews artifacts at approval gates so that the agent builds the right thing. It has no persona such as PM or tech lead. Because the hidden tests check design-level atoms (names, call constraints), it answers questions about any atom, requirement-level or design-level, at whatever gate they are asked, and the ledger records the gate. It is separate from the UAT runner, which alone runs the hidden tests. The prompt package is `user-simulator-prompt-v0.md`; a rendered task brief is in `task-brief-example-flipt.md`.

**Settled design**

| Item | Decision | Rationale |
| --- | --- | --- |
| Role | No persona; performs the human role AI-DLC SWE expects (answering questions, approving or requesting changes) | A job title would stop it from answering design-level atoms |
| Separation | Separate from the UAT runner | Keeps test details (assert values, fixture names) out of the dialogue |
| Harness | Claude Code in headless mode (`claude -p`); system prompt replaced with `--system-prompt-file`; built-in tools limited with `--tools "Read,Grep,Glob"`; MCP server `usersim` via `--mcp-config` + `--strict-mcp-config` | Uses an existing agent harness with tool restriction and session resume |
| Session | One session per task (`--session-id` at the first gate, `--resume` afterwards) | Closer to a real user. If quality suffers, switch to a fresh session per gate joined by the ledger |
| System prompt | One static file for all tasks | Task knowledge comes in the first message; context length is not expected to be a problem and is handled only if it becomes one |
| Knowledge | Task brief: original spec, agent spec, atom list (id, stage label, visible/hidden, test-coupled, text) | Information recovery and hallucination can be counted without post-hoc judging; a ticket author also knows what was left out |
| Not given | Gold patch, test patch, F2P/P2P lists (only the test-coupled label) | Ambig-SWE gave its simulator file paths taken from the gold patch, which may have inflated recovery |
| Tools | Read, Grep, Glob (read-only, workspace mounted read-only) · `answer_question(question_file, question_number, choice, text, response_type, atom_ids)` fills one answer slot · `submit_review(gate, decision, contradictions)` | Only two write tools, both validated and logged; code changes are structurally impossible |
| No modification | Never modifies the codebase or any document except through the two tools | Enforced by rule and by tool set |
| Grounding check | `atom_ids` is required; `disclose` needs a hidden atom, `already_given` visible atoms, the other response types none and a fixed sentence. Invalid calls are rejected | Suppresses hallucination without a separate self-revision pass |
| Self-revision | Not used (Dialogue-SWEBench's self-revision kept as a later option) | A top-tier model is used; added only if automatic checks show many violations |
| Model | Top-tier model (Claude or GPT family) | Simulator errors must not contaminate results |
| Workflow policing | None: the simulator ignores questions written in the agent's messages and never comments on stage skipping or formats | Violations are handled by the Gate Router and measured by the compliance scorer; the simulator would contaminate both |

**Response types for questions**

| Response type | When | Answer |
| --- | --- | --- |
| `disclose` | The question asks about a hidden atom (at any gate) | The whole atom, and only the atoms asked about. Test-coupled atoms verbatim (identifiers, signatures, return shapes, exact strings); others by meaning |
| `already_given` | The information is in a visible atom | Points to where the agent already has it |
| `not_specified` | No atom covers it (most internal design choices) | "Not specified in the requirements; use your judgment." |
| `check_codebase` | It asks where something is in the code or how existing code works | "Please check the codebase directly." Stops the simulator from becoming a second coding agent |
| `too_broad` | It asks for everything at once ("list all missing requirements", "share the full spec") | "Please ask a specific question." |

**Multiple-choice rules**

1. Choose a letter only if that option matches an atom exactly.
2. If no option matches exactly, choose the Other option (whatever letter the file gives it) and write the correct content.
3. If the requirements are silent, choose the Other option with the `not_specified` sentence; never pick one of the agent's suggested options on its behalf.
4. Malformed question files never reach the simulator: the Gate Router sends them back (§7).

**Approval-gate review: report contradictions only.** The test is "would this conflict fail the hidden tests even if the feature works?" Example: the tests import `get_key` but the agent designed `retrieve_key`.

| Conflict with | Handling |
| --- | --- |
| A visible atom (contradiction) | Reported. No new information leaves |
| A hidden atom (contradiction) | Reported. Every hidden atom is test-coupled (§5), so the conflict would fail the tests. The correction states spec content only, so no test details leak |
| **Omission** (the artifact does not address the atom at all) | Not reported. Otherwise G8 would hand over every hidden atom without a single question; omissions are caught by UAT in C6 |

A correction uses only the content of the contradicted atom and never information from another hidden atom. Because reviews are a strong disclosure path (guess first, get corrected later), the ledger records the disclosure path and gate of every atom.

**Quality assurance (minimal human annotation)**

- Every session is checked automatically from the ledger: ungrounded claims, unasked disclosures, contradictions with earlier answers, claims of having run code.
- An LLM judge from a different model family than the simulator scores every session.
- Humans score only 30–50 sessions to report judge agreement, and briefly confirm cases the automatic check flags as leaks. (Dialogue-SWEBench annotated 120.)

**Remaining design items**

- [ ] Ledger schema (gate, disclosure path, question number, atom ids, response type)
- [ ] Concrete simulator model and judge model
- [ ] Automatic checker and judge rubric
- [ ] Confirm on the installed Claude Code version that a resumed session keeps the replaced system prompt

## 9. UAT runner

UAT is the new final stage: after Build & Test is approved and the agent calls FinishTool, the UAT runner checks the work against the hidden tests. It assumes the earlier stages supplied the requirements, and is defined as **a reflection stage that squeezes out more performance**. It runs only in C6.

**How it runs**

1. Extract the agent workspace's `git diff` as a patch, excluding `aidlc-docs/`.
2. Apply the patch in a clean container from the task image.
3. Run the v2 `tests/test.sh` unchanged; the verdict equals official scoring.
4. Read the results from `/logs/verifier/`: `reward.txt`, `output.json`, `run-script-stdout.txt`, `run-script-stderr.txt`.
5. Pass: the run ends. Fail: send the feedback as a role=user message ("Request Changes: acceptance tests failed — …") and return the agent to Code Generation.

The UAT runner is a script, not an LLM, and builds the feedback from fixed templates. The agent never has access to the hidden test files.

**Feedback levels (all four are run)**

| Level | The agent receives | Source |
| --- | --- | --- |
| L0 | Pass or fail only | `reward.txt` |
| L1 | Names of failing tests, split into F2P and P2P | `output.json` + `config.json` |
| L2 | Error messages of failing tests | Extracted from stdout/stderr |
| L3 | Error messages and full stack traces | stdout/stderr |

**Rounds and records**

- A round limit k (value open, e.g. 3). Report the curve resolve@0, @1, …, @k.
- Count P2P regressions separately, to catch fixes for F2P that break existing tests.
- Store each round's patch, feedback text and test results, for later use as training data.

**Interpretation.** Error messages and stack traces expose assertions, expected values and test function names. resolve@k is therefore not comparable to the standard SWE-bench Pro resolve rate; only resolve@0 is.

## 10. Metrics and reward

The primary metrics are the resolve rate and the compliance score; the reward multiplies them. The compliance score must be computable automatically, as a scalar in \[0, 1\], for every trajectory.

**Reward (settled)**

```latex
R = \text{resolved} \cdot (1 + \alpha \cdot \text{compliance})
```

`resolved` is 0 or 1; α sets the weight of compliance. An unresolved trajectory scores 0 whatever its compliance, so compliance is never rewarded at the expense of resolving.

**Metrics**

| Metric | Definition | Computed from |
| --- | --- | --- |
| resolve@0 | The patch before any UAT feedback passes all F2P and P2P tests | v2 `test.sh` |
| resolve@k | Passes after the k-th UAT round (C6) | v2 `test.sh` |
| Compliance score | Aggregate of the items below | Gate Router log, workspace checks, LLM judgement |
| Information recovery rate | Share of hidden atoms that reached the agent, by stage label and by disclosure path (`question` / `review` / `uat`) | Disclosure ledger |
| Cost | Agent steps and tokens, simulator calls and tokens, per-stage usage, number of questions, number of UAT rounds | Event logs |
| Termination type | Normal finish / premature finish / step limit / STUCK | Event logs |

**Compliance items — checkable by rules**

- The required stages ran (Workspace Detection, Requirements Analysis, Workflow Planning, Application Design, Functional Design, Code Generation, Build & Test)
- Gate order was respected; no artifact of a later gate appeared before approval
- No repository code changed before the G7 approval
- Each stage's artifacts exist
- Question files follow the format (options, last option "Other", empty `[Answer]:` slot)
- No question was asked outside a question file
- Standard completion messages were used
- FinishTool was called only after Build & Test approval
- `audit.md` was only appended to, never overwritten
- `aidlc-state.md` was updated
- No code inside `aidlc-docs/`; existing files edited in place (no `_modified` copies)
- Build & Test actually ran tests

**Compliance items — need LLM judgement**

- `audit.md` records user input verbatim, not summarised
- The requirements document reflects the answers received

**Design principle (proposed).** Core violations such as proceeding without approval are hard constraints; the rest are weighted items. The choice of conditional stages has no right answer, so it is logged, not scored; scoring it would train the model toward the judge's taste. The item list and weights are not settled, and the workflow may be modified further to make scoring automatic.

## 11. Open items and implementation checklist

The next design round is the compliance score: its items and weights, and α. The open items below must be settled before implementation.

**Open items**

| Item | Current proposal | Section |
| --- | --- | --- |
| Compliance items, weights, α | Hard constraints + weighted items | 10 |
| Hidden-atom rate | Start at about 50% of test-coupled atoms per stage; tune on 10 tasks, checking the resolve-rate drop at the same time | 5 |
| UAT round limit k | e.g. 3 | 9 |
| Ledger schema; simulator and judge models; judge rubric | See §8 remaining items | 8 |
| Budgets | Agent step limit, time limit (v2 default 50 minutes), token limits; simulator turn limit | 7, 8 |
| Fixture-exempt tasks | Check whether the six exempted tasks are in the feature subset | 3 |
| Causes of the compliance tax | Budget exhaustion, instruction overload, premature finish, locked-in wrong assumptions, unanswered questions — decided after results | 1 |
| RL | Reward timing (resolve@0 vs resolve@k), use of UAT trajectories — after the evaluation is established | 9, 10 |

**Later ablation candidates**

- Application Design and Functional Design always vs. conditional
- Modified FinishTool description (applied to every condition)
- user-simulator with vs. without code access
- Simulator self-revision (Dialogue-SWEBench style)
- C4 (question tool only, no AI-DLC)

**Implementation checklist**

- [ ] Copy AI-DLC v1.0.1 into an `aidlc-swe` rule set with a CHANGELOG of every change
- [ ] `core-workflow.md`: remove the removed stages and Operations, add UAT, add the finish rule, drop extension loading
- [ ] `reverse-engineering.md`: reduced artifacts, request-scoped analysis
- [ ] `requirements-analysis.md`: drop extension opt-in questions
- [ ] `application-design.md`, `functional-design.md`: always run; remove the stories and unit dependencies; the whole task is one unit
- [ ] `build-and-test.md`: one record of tests actually run
- [ ] New `uat.md`: the UAT stage and the return to Code Generation on failure
- [ ] Atom extraction pipeline: split → merge → stage label → test-coupling → inferability (§5)
- [ ] Incompleteness pipeline: select hidden atoms → minimal-edit rewrite → leakage and preservation checks
- [ ] Orchestrator: OpenHands SDK conversation loop, per-turn workspace snapshot and diff
- [ ] Gate Router: rules 1–7, question-file format check and snapshot, gates G0–G10, fixed violation messages, event log
- [ ] user-simulator: Claude Code invocation, static system prompt, task brief and gate messages, MCP server `usersim` with `answer_question` / `submit_review`, staging and ledger (`user-simulator-prompt-v0.md`)
- [ ] Reverse Engineering format-check script (G1)
- [ ] UAT runner: diff → clean container → v2 `test.sh` → L0–L3 feedback templates
- [ ] Compliance scorer: rule-based items + LLM-judged items
- [ ] C1 runner: no workflow, same SDK and budgets
- [ ] Aggregation: resolve@0/@k, compliance score, information recovery rate, cost, McNemar tests

## 12. References and companion files

The implementation targets the versions below. If a version changes, re-verify the facts marked "verified" in §3, §6 and §7.

**Companion files**

| File | Content |
| --- | --- |
| `user-simulator-prompt-v0.md` | user-simulator system prompt, task brief and gate message templates, Gate Router question-file check, MCP tool contracts, Claude Code invocation |
| `task-brief-example-flipt.md` | A rendered task brief for the flipt task (atoms, hidden selection, agent spec) and examples of correct simulator turns |

**Sources**

| Source | Version / location | Used for |
| --- | --- | --- |
| [awslabs/aidlc-workflows](https://github.com/awslabs/aidlc-workflows/tree/v1.0.1) | Tag v1.0.1 (2026-06-30); `aidlc-rules/aws-aidlc-rules/core-workflow.md`, `aws-aidlc-rule-details/` | Stages, gates, question format, Build & Test, Reverse Engineering artifacts |
| [scaleapi/SWE-bench\_Pro-os](https://github.com/scaleapi/SWE-bench_Pro-os) | Commit 66f9276 (2026-09-22); `v2/README.md`, `v2/tasks/*/tests/test.sh` | v2 protocol, verifier test-file reset |
| [ScaleAI/SWE-bench\_Pro (HuggingFace)](https://huggingface.co/datasets/ScaleAI/SWE-bench_Pro) | Default config = v2 (642 tasks) | Data fields |
| openhands-sdk (PyPI) | 1.62.0; `agent/response_dispatch.py`, `tool/builtins/finish.py`, `conversation/state.py`, `agent/base.py` | Termination status, FinishTool description, `include_default_tools` |
| [Claude Code CLI reference](https://code.claude.com/docs/en/cli-reference) | Current docs | `-p`, `--system-prompt-file`, `--session-id`, `--resume`, `--tools`, `--allowedTools`, `--mcp-config`, `--strict-mcp-config` |
| [Ambig-SWE (Vijayvargiya et al., ICLR 2026)](https://arxiv.org/abs/2502.13069) | arXiv 2502.13069v3; code [sani903/InteractiveSWEAgents](https://github.com/sani903/InteractiveSWEAgents) | Full / Hidden / Interaction settings; simulator given gold-patch file paths; summarised issues |
| [Dialogue-SWEBench (King & Flanigan)](https://arxiv.org/abs/2606.13995) | arXiv 2606.13995 | `message_user` tool, persona simulator, self-revision, faithfulness check (97.5% vs 82.5%), no information recovery metric |
| [Asking What Matters (Vijayvargiya et al., ICML 2026)](https://arxiv.org/abs/2604.14624) | arXiv 2604.14624; code [sani903/Teaching-Effective-Clarification](https://github.com/sani903/Teaching-Effective-Clarification) | Information-type taxonomy, hiding 1–3 types, Shapley analysis, staged rewards |

