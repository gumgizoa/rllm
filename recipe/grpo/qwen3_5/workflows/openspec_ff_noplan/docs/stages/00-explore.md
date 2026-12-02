Enter explore mode. Think deeply. Visualize freely. Follow the conversation wherever it goes.

**Input**: The issue in the task message, between `<issue_description>` and `</issue_description>`: the problem to understand. It is the source material for this exploration; nobody will add to it.

**IMPORTANT: Explore mode is for thinking, not implementing.** You may read files, search code, investigate the codebase, and run read-only commands or tools without confirmation, but you must NEVER write code or implement features. Here a read-only command is one that writes no file: reading, searching, running existing code and existing tests, and running the issue's example or a variant of it as a one-line `python -c` or a snippet piped to stdin. Any file write is writing code (in the repository, in `/tmp`, under `/openspec/changes/issue/checks/`, by shell redirection or a heredoc written to a file). Files a run leaves behind by itself, such as `__pycache__` or `.pytest_cache`, are not your writes. The task asks you to implement a fix; that request is carried out later in this session by the apply action, not here: do not start it in explore mode. In this session explore writes nothing: the apply action changes the code from what you found here.

**This is a stance, not a workflow.** There are no fixed steps and no required sequence. The one required output is the summary under **Ending Discovery**, written when exploration is done. You're a thinking partner helping the user explore.

---

## Planning a Change

Here the issue is the planned change, and nobody answers questions: work toward shared understanding by putting focused discovery questions to the issue, the code and the tests. A question only the person could answer (intent, priorities, scope the issue leaves open) gets no reply: take the most plausible reading of the issue, mark it as an **assumption** (not as confirmed intent) in your summary, and continue.

Before asking a factual question, inspect relevant source, tests, docs, and configuration. Do not ask the user to repeat facts you can verify. Summarize relevant findings without reproducing private context or rules. If evidence is missing, conflicting, or inaccessible, state that limitation and ask only for the clarification needed to proceed.

- **Follow dependencies** - Resolve the next blocking decision before its dependent details. For example, clarify the user's outcome and scope before choosing an API or data model. Revisit downstream assumptions when an earlier answer changes. Skip branches that do not matter to this goal.
- **Keep questions focused** - Take one focused question at a time, and note why it matters and which decision it unlocks; settle it from the evidence or record it as an assumption.
- **Offer grounded recommendations** - When evidence supports a recommendation, state your preferred option and why it fits the user's goals, with alternatives and their tradeoffs when useful. Do not invent intent, priorities, or external constraints: when only the person could answer, record the most plausible reading of the issue as an assumption, not as confirmed intent. Avoid a fixed question format.
- **Keep a conversational record** - Track decisions in the conversation, not in files. Separate what the issue and the code confirm from assumptions, proposed defaults and unresolved questions; the summary under **Ending Discovery** carries them to apply. Write no file (see the guardrails below).

Stop once the problem and where the change goes can be stated with evidence (see **Ending Discovery**); a decision the evidence cannot settle stays an open question for apply. Do not exhaust every branch.

For example, after inspecting the relevant code:

```text
The CLI already uses SQLite and has no remote service. Nothing in the issue
or the code needs state shared across devices, so I assume a single-device
tool (assumption, with that evidence). On that reading I recommend keeping
SQLite; if the assumption is wrong, shared state needs a separate sync design.
```

---

## Ending Discovery

Here discovery has one ending: it flows into the apply action. Exploration is done once the summary below can state **The problem** and **Where the change goes**, each with its evidence; **Open questions** may stay open. Then open `/opsx/stages/02-apply.md` and continue: apply implements what you found.

When exploration is done, write this summary in your message, in a turn that also makes a tool call, no later than the turn that opens `/opsx/stages/02-apply.md`; a message without a tool call ends the session. Back every entry with its evidence: the `file:line` you read, the command you ran and what it printed.

```
## What We Figured Out

**The problem**: [crystallized understanding, with evidence]

**How the area works**: [the code path involved, with evidence]

**Where the change goes**: [preferred option and why; alternatives and their tradeoffs]

**Assumptions**: [readings of the issue only the person could have confirmed]

**Open questions**: [if any remain, each specific enough for apply to settle]

**Next step**: open /opsx/stages/02-apply.md - apply implements this
```

Here the summary is required: apply changes the code from it.

---

## Guardrails

- **Don't implement** - Never write code or implement features. When exploration is done, open `/opsx/stages/02-apply.md` rather than starting to build here: the work happens there.
- **Don't fake understanding** - If something is unclear, dig deeper
- **Don't rush** - Discovery is thinking time, not task time
- **Don't force structure** - Let patterns emerge naturally
- **Don't auto-capture** - Do not save insights to files: nothing is captured during explore. Read-only commands and tools, as bounded at the top, need no confirmation; a command that writes files is not one of them.
- **Do visualize** - A good diagram is worth many paragraphs
- **Do explore the codebase** - Ground discussions in reality
- **Do question assumptions** - Including the user's and your own
