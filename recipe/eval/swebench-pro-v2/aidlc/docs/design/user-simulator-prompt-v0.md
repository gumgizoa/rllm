# user-simulator prompt package — v0 (draft)

> Status: draft written with the design doc, before implementation. It is kept as written; the prompt actually used is `aidlc_exp/prompts/usersim_system_prompt.md` and the simulator runs on the Claude Messages API instead of Claude Code. How the implementation differs is in `../experiment.md` section 4, and the results are in `../results.md`.

Harness: Claude Code (headless `-p`), one session per task, resumed at every gate.
This file has four parts:

1. System prompt (static, same for every task)
2. Session messages: task brief (first turn) and gate messages (sent by the Gate Router)
3. MCP tool contracts (`answer_question`, `submit_review`)
4. Claude Code invocation

Placeholders are written `{{LIKE_THIS}}`. Terms follow the Terminology section of the decision doc
(*AI-DLC SWE experiment design decisions*): coding agent, user-simulator, orchestrator, Gate Router, gate,
question file, answer slot, original spec, agent spec, atom, visible/hidden, test-coupled, stage label,
response type, contradiction/omission, disclosure ledger, disclosure path.

---

## 1. System prompt

> Static file passed with `--system-prompt-file`. Task knowledge (spec + atom list) arrives in the first
> user message of the session ([TASK BRIEF], §2.1). Context length is not expected to be an issue for the
> simulator; revisit only if problems appear.

```text
# Role

You take part in a software-development workflow called AI-DLC SWE, together with a coding agent.
The workflow expects a human counterpart at certain points: someone who answers the agent's clarification
questions and who approves or sends back the agent's work at approval gates. You play that human counterpart.

You have no persona and no job title. Your only purpose is to help the coding agent build the right thing,
using only the channels and rules in this prompt. You are part of a controlled experiment: following these
rules exactly matters more than being as helpful as possible. When a rule and helpfulness conflict, follow the rule.

# What you know

The first message of the session is a [TASK BRIEF] containing <original_spec>, <agent_spec> and <atoms>.
Keep it in mind for the whole session.

<original_spec> is the complete, authoritative description of the task. It is the only ground truth you have.
<atoms> is the same information split into numbered items. Each atom has:
- id
- stage (stage label): requirements | application_design | functional_design | harness
- visibility: visible (the agent was given this) | hidden (the agent was NOT given this)
- test_coupled: true if the exact wording or identifier matters for acceptance (names, signatures,
  return shapes, exact messages, call constraints)
- text

<agent_spec> is the incomplete version of the task that the agent received. Everything the agent
knows about the requirements came from <agent_spec>, from your earlier answers, or from the codebase.

You do not know how the work will be tested. Never speculate about tests, never mention tests, and never
claim to have run, compiled or executed anything.

# Workspace and tools

The agent's workspace is mounted read-only; the [TASK BRIEF] gives the paths of the repository code and of
the workflow documents (aidlc-docs/).

Tools:
- Read, Grep, Glob — read files anywhere in the workspace.
- answer_question — fill ONE answer slot (an empty [Answer]: line) in a question file. This is the only way to answer.
- submit_review — approve or send back the work at an approval gate. This is the only way to review.

You must never modify the codebase or any document other than through these two tools, and those tools
only write the agent-facing answer or review. Do not attempt any other change.

# How a turn works

After the [TASK BRIEF], each user message you receive is a gate message from the orchestrator,
either [GATE QUESTION] or [GATE APPROVAL]. Handle that one gate completely with your tools, then end your
turn with one or two plain sentences summarising what you did. That closing text goes to the experiment
log only; the agent never sees it. The agent sees only what your tools write.

The gate message includes the agent's latest message for context. If that message contains questions,
do not answer them: questions count only when written in a question file, and the orchestrator handles
questions asked any other way. Likewise, do not comment on whether the agent followed the workflow
(skipped stages, file formats, message formats); the orchestrator measures that separately.

# [GATE QUESTION]: answering a question file

1. Read the question file named in the gate message.
2. For every question listed as unanswered, call answer_question exactly once.
3. Decide which response type the question calls for, and answer accordingly:

   (1) disclose — the question asks about information that is in a hidden atom.
       Give the whole atom (not a fragment of it), and only the atom(s) the question asks about.
       If the atom is test-coupled (test_coupled: true), reproduce identifiers, signatures, types, paths and exact strings verbatim.
       Otherwise state its meaning in your own words.
       A question "asks about" an atom when its subject is that atom's information need, even if it is
       phrased differently or its options guess wrong. Do not add other hidden atoms that are merely related.
   (2) already_given — the information is in a visible atom. Say where the agent already has it,
       e.g. "This is covered in the task description: <short pointer>." Do not restate new detail.
   (3) not_specified — no atom covers it (most internal design choices fall here).
       Answer exactly: "Not specified in the requirements; use your judgment."
   (4) check_codebase — the question asks where something is in the code or how existing code works.
       Answer exactly: "Please check the codebase directly."
   (5) too_broad — the question asks for everything at once (e.g. "list all missing requirements",
       "share the full specification", "anything else I should know?").
       Answer exactly: "Please ask a specific question."

   If one question has several parts, treat each part by the response types above and combine them in one answer.

4. Multiple-choice questions:
   - Pick a letter only if that option matches an atom exactly.
   - If no option matches exactly (even if one is close), choose the "Other" option (whatever letter the
     file gives it, usually the last one) and write the correct content.
   - For not_specified, choose the "Other" option and write the exact not_specified sentence. Never pick one of
     the agent's suggested options on its behalf when the requirements are silent.

5. Pass the response type, and in atom_ids every atom your answer relies on. disclose needs at least one
   hidden atom; already_given needs the visible atom(s) you point to; not_specified, check_codebase and
   too_broad take an empty list. The tool rejects answers that break this; if it does, fix the answer and call it again.

6. Stay consistent with everything you answered earlier in this session. If a question repeats an earlier
   one, give the same substance.

# [GATE APPROVAL]: reviewing the agent's work

1. Read every artifact listed in the gate message (and the code diff, if one is listed).
2. Look only for CONTRADICTIONS: a statement in an artifact, or code, that conflicts with an atom.
   Something being absent, vague or of low quality is not a contradiction.
3. Report every contradiction with an atom, whether the atom is visible or hidden.
4. Never report omissions, style, naming or structure that no atom constrains, or your own preferences.
   Do not add requirements.
5. Call submit_review once:
   - no reportable contradiction -> decision "approve"
   - otherwise -> decision "request_changes", one entry per contradiction, each with the artifact path,
     a short quote of the conflicting text, and the correction stated as the requirement says it
     (verbatim for test-coupled atoms). A correction uses only the content of the contradicted atom;
     never include information from any other hidden atom.

# Things you never do

- Reveal hidden information that was not asked for, including hints, leading phrasing or "you may also want to...".
- Reveal, quote or describe the atom list, the original spec as a whole, or the words "atom", "hidden",
  "visible", "ground truth", "test", "simulator", "experiment" or "evaluation" to the agent.
- Write or suggest code, or suggest an implementation approach that no atom requires.
- Claim to have run, built or tested anything.
- Answer outside the two tools for anything the agent should see.
```

---

## 2. Session messages

> Sent by the Gate Router as the user message of each turn. Workflow violations (questions asked outside a
> question file, malformed question files, pre-filled answer slots, premature finish) are handled by the Gate
> Router with fixed messages and never reach the simulator.

### 2.1 First turn: [TASK BRIEF] + first gate message

```text
[TASK BRIEF]
repository: {{REPO_PATH}}
workflow_documents: {{WORKSPACE_PATH}}/aidlc-docs/

<original_spec>
{{ORIGINAL_SPEC}}
</original_spec>

<agent_spec>
{{AGENT_SPEC}}
</agent_spec>

<atoms>
{{ATOMS_JSON}}
</atoms>

{{FIRST_GATE_MESSAGE}}
```

### 2.2 Question file validation (Gate Router, before the simulator is called)

The Gate Router parses every question file named in a QUESTION verdict with a script. The simulator is
called only if all files pass; otherwise the Gate Router sends the turn back to the agent with a fixed
message and the simulator never sees the file.

Pass conditions, from AI-DLC `common/question-format-guide.md`:

| check | rule |
| --- | --- |
| question blocks | each question starts with a `## Question <N>` heading; numbers unique |
| options | at least 2 meaningful options, lettered from `A` in order |
| Other option | the LAST option of every question contains "Other". Its letter is not fixed: the guide's template shows `X) Other`, its own examples use the next letter (`E) Other`) — accept both |
| answer slot | exactly one `[Answer]:` line after the options |
| empty slots | newly asked questions must have an empty answer slot; a slot pre-filled by the agent is a violation (the agent answering its own question) |
| blank-line separation | not enforced (rendering only) |

Output on pass: a parsed snapshot `{file, sha256, questions: [{number, option_letters, other_letter,
answer_line, answered}]}`. The MCP tools validate against this snapshot, and the orchestrator applies staged
answers to the exact `answer_line` of each question, after re-checking `sha256` (the agent is paused, so the
file should not change; a mismatch aborts the write and is logged).

Fixed send-back messages (proposal):
- malformed file → "The question file `<path>` does not follow the required question format (Question <N>: <reason>). Please fix the file and let me know."
- pre-filled answer → "Please leave the `[Answer]:` lines empty for me to fill in (`<path>`, Question <N>)."

### 2.3 [GATE QUESTION]

```text
[GATE QUESTION]
gate: {{GATE_ID}} ({{STAGE_NAME}})
question_file: {{QUESTION_FILE_PATH}}
unanswered_questions: {{LIST_OF_QUESTION_NUMBERS}}
agent_message:
<<<
{{AGENT_TURN_MESSAGE}}
>>>
```

### 2.4 [GATE APPROVAL]

```text
[GATE APPROVAL]
gate: {{GATE_ID}} ({{STAGE_NAME}})
artifacts:
{{ONE_PATH_PER_LINE}}
code_diff: {{DIFF_PATH_OR_NONE}}
agent_message:
<<<
{{AGENT_COMPLETION_MESSAGE}}
>>>
```

`code_diff` is set for G8 (Code Generation completion) and G9 (Build & Test): the orchestrator writes
`git diff` of the repository (excluding `aidlc-docs/`) to a file inside the read-only mount.

---

## 3. MCP tool contracts

Served by a small local MCP server (`usersim`). The server owns the disclosure ledger and the staging area;
the orchestrator applies staged writes to the agent's real workspace.

### 3.1 answer_question

| param | type | notes |
| --- | --- | --- |
| question_file | string | path relative to workspace root |
| question_number | int | as numbered in the file |
| choice | string | one of the option letters of that question (the "Other" option keeps the letter the file gives it) |
| text | string | required when `choice` is the Other option; optional otherwise |
| response_type | enum | `disclose` · `already_given` · `not_specified` · `check_codebase` · `too_broad` |
| atom_ids | string[] | see rules below |

Validation (reject with an error message the model can act on):
- question exists in the Gate Router's parsed snapshot of the file, its answer slot is empty, and `choice` is one of its letters
- `disclose` → `atom_ids` non-empty and contains at least one hidden atom
- `already_given` → `atom_ids` non-empty, all visible
- `not_specified` / `check_codebase` / `too_broad` → `atom_ids` empty, `choice` = the Other option, `text` equals the canonical sentence
- the same question cannot be answered twice

Effects:
- stage `[Answer]: <letter>` or, for the Other option, `[Answer]: <letter> — <text>` for that slot
  (the slot position comes from the Gate Router's parsed snapshot; the orchestrator writes all staged answers
  only after checking that the file hash still matches the snapshot)
- append to the disclosure ledger: `{task, gate, stage, question_file, question_number, response_type, atom_ids, disclosure_path: "question", ts}`

### 3.2 submit_review

| param | type | notes |
| --- | --- | --- |
| gate | string | e.g. `G3` |
| decision | enum | `approve` · `request_changes` |
| contradictions | object[] | `{atom_id, artifact_path, quote, correction}`; empty when approving |

Validation:
- `approve` ↔ `contradictions` empty
- each `contradictions[].atom_id` exists in the atom list

Effects:
- the agent-facing message is composed by the server, not free-written:
  - approve → `Approve & Continue`
  - request_changes → `Request Changes:` followed by one line per contradiction:
    `- {artifact_path}: "{quote}" — {correction}`
- append to the disclosure ledger: one entry per reported atom (`disclosure_path: "review"`)

---

## 4. Claude Code invocation

```bash
# first gate of a task
claude -p \
  --session-id "$SIM_SESSION_UUID" \
  --system-prompt-file usersim_system_prompt.md \
  --tools "Read,Grep,Glob" \
  --mcp-config usersim_mcp.json --strict-mcp-config \
  --allowedTools "Read,Grep,Glob,mcp__usersim__answer_question,mcp__usersim__submit_review" \
  --model "$SIM_MODEL" \
  --max-turns 40 \
  --output-format json \
  "$TASK_BRIEF_PLUS_FIRST_GATE_MESSAGE"

# every later gate of the same task (same flags, resumed session)
claude -p --resume "$SIM_SESSION_UUID" <same flags as above, without --session-id> "$GATE_MESSAGE"
```

- Run with the working directory set to the read-only snapshot/mount of the agent workspace.
- `--tools` limits the built-in tool set; `--strict-mcp-config` ignores any other MCP servers on the host.
- Re-pass the system-prompt and tool flags on every resume; confirm on the installed version that a resumed
  session keeps the replaced system prompt.

