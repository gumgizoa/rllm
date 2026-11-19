You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Issue Title: Inconsistent cluster selection from CLI flags and environment variables

## Description

The `tsh` CLI needs to correctly resolve which cluster to use based on command line arguments and environment variables. Currently, it supports both `TELEPORT_CLUSTER` and the legacy `TELEPORT_SITE` environment variable, but the precedence rules are unclear.

## Context

Users may set cluster-related environment variables or provide a CLI flag to specify a cluster. The CLI must select the active cluster according to a well-defined precedence order.

## Expected Behavior

The CLI should determine the active cluster according to a well-defined precedence. If none of the CLI flag, `TELEPORT_CLUSTER` or `TELEPORT_SITE` are set, leave the cluster name empty.

## Actual Behavior

- The resolved cluster may not correctly reflect the intended cluster when multiple sources (CLI flag, `TELEPORT_CLUSTER`, `TELEPORT_SITE`) are set.

## Requirements
- Cluster resolution should consider command line arguments, the `TELEPORT_CLUSTER` environment variable, and `TELEPORT_SITE` for backwards compatibility.

- If nothing is set, the cluster name should remain empty.

## New Interfaces
No new interfaces are introduced.
</change_description>

<questions>
[F1] What exact precedence order should be used to pick the active cluster when any combination of the CLI flag, `TELEPORT_CLUSTER` and `TELEPORT_SITE` is set, i.e. which source wins over which?

[D1] What is the exact name of the new function in tsh that performs the cluster resolution, and how does it obtain environment variable values?

[D2] Which exact field of the tsh CLI configuration struct should hold the resolved cluster name, i.e. the field that the cluster resolution function updates?

[D3] What exact names should the constants holding the two cluster-related environment variable names have, and which value does each one hold?

[D4] How should environment variable reading be made injectable into the cluster resolution function: what is the exact name and Go type definition of the abstraction used, and what implementation is passed in production?
</questions>

How to work:
- Investigate the repository: read the code around the change, existing similar features, naming and
  error conventions, configuration and registration patterns, documentation and existing tests. You may
  run read-only commands (search, list, print, git log, language tooling that does not write files).
- Do NOT implement the change and do NOT create, modify or delete any file in the repository. Scratch
  files may go only under /tmp/atom_probe/.
- There is no network access and the tests that will grade the change are not available.
- Answer from what the repository and the description show, as an engineer new to this project would.
  Do not rely on any memory you may have of this project's later versions or of this particular change
  (for example how the upstream project eventually implemented it). If an answer comes from such memory
  rather than from evidence in the repository, give it but set its basis to "recall".
- For every question give your best concrete answer, the exact form you would implement (exact names,
  signatures, file paths, messages, values, rules), even when you are not sure. Then say what it is based
  on and how confident you are.

When you are done, write /tmp/atom_probe/answers.json with the file editor tool, in exactly this
structure. Check that the file exists and parses as JSON (in a separate step), and only then finish:

{
  "answers": [
    {
      "question_id": "<id of the question>",
      "answer": "<your concrete answer>",
      "basis": "existing_code | visible_spec | convention | language_default | guess | recall",
      "evidence": "<files, lines or reasoning that support the answer>",
      "confidence": <number from 0 to 1>
    }
  ]
}

Give one entry for every question id: F1, D1, D2, D3, D4.
