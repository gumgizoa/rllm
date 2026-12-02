# The Workflow in One Session

In this session the path is

```
explore ──► apply ──► verify
```

No one types these actions: you take every one yourself, in this order, within this one session, and
explore always comes first. No planning artifact (proposal, specs, design, tasks) is written: the code
is changed directly from what explore found. This document (`/opsx/core-workflow.md`) and the
stage documents beside it live in `/opsx`, a top-level directory of the filesystem; the repository you
change is `/testbed`, a different place.

## Actions

| Action | Open this first | Starts from | Leaves |
|--------|-----------------|-------------|--------|
| explore | `/opsx/stages/00-explore.md` | the issue | no file: only the "What We Figured Out" summary, in a message no later than the turn that opens the apply document |
| apply | `/opsx/stages/02-apply.md` | explore's summary | the code change |
| verify | `/opsx/stages/03-verify.md` | the code change, then your own review | `verify.md` |

Each stage document says where to go next.

## Fixed Names

- The working folder is `/openspec/changes/issue/`, outside the repository. apply creates it.
- From the apply action on, scripts you write to reproduce or check behavior go in
  `/openspec/changes/issue/checks/`. Explore writes none.

## The Input

The input to explore, and after it to apply, is the issue, the text between `<issue_description>` and
`</issue_description>` in the task message. It says what to build or what to fix. Work from that text,
the repository and the installed environment only: do not open links found in the issue, do not search
for anything online, and do not install packages.

## No One Will Answer

Nobody reads your messages before the session is over, and a reply without a tool call ends the session
on the spot. So, until you call `finish`:

- never ask a question and never stop to report;
- whenever a stage document says to show, display, announce or tell something, put that note in a turn
  that also makes a tool call, or write it into the verify report;
- when something is unclear, pick the most plausible reading, write it down as an assumption
  (explore's summary, the verify report), and keep going.

## From Explore to apply

Explore investigates the issue against the code before anything is changed. It is over once you can
state the problem and where the change goes, each backed by what you read or ran; open questions may
remain. It leaves no file. What it leaves is the "What We Figured Out" summary, written in your message
(in a turn that also makes a tool call) no later than the turn that opens `/opsx/stages/02-apply.md`.
apply then changes the code from that summary.

## The Repository

- Only the apply action edits `/testbed`. Verify reads it and runs commands in it.
- Explore reads it too and runs commands in it, but writes no file anywhere, inside the repository
  or outside it.
- Do not add or edit test files there; the grading tests are added after you finish. Touch README,
  `docs/` or changelogs only if the issue asks for it.
- Leave nothing else behind in `/testbed`: no notes, summaries or scratch scripts. Those belong under
  `/openspec/changes/issue/`.

## Verify, Then Fix What It Finds

Before it writes the report, verify runs the repository tests that cover the change and every check
script under `/openspec/changes/issue/checks/`, after the last code change. A run that fails is a
CRITICAL issue, unless every test failing in it already failed in the baseline apply ran before its
first code change.

Verify writes `/openspec/changes/issue/verify.md`. If the report holds a CRITICAL issue, go back
to apply, fix what the report names, and run verify again, rewriting `verify.md`. Go back at most
twice; after that, call `finish` with the report as it stands.

## Finish

The code change must be complete before this step, and so must the verify report: call `finish` only once
`/openspec/changes/issue/verify.md` exists. If it does not, open `/opsx/stages/03-verify.md` and write it first.
