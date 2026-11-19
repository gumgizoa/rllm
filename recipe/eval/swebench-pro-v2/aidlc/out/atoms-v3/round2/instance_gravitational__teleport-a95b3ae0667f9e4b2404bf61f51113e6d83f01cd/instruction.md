You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title Allow `tsh` to Select a Kubernetes Cluster via an Environment Variable

## Description
`tsh` cannot currently select a default Kubernetes cluster through an environment variable. Users who regularly work with a specific cluster must select it manually after logging in.
`tsh` should support configuring the Kubernetes cluster through an environment variable, consistent with how it already reads other Teleport settings from the environment. This should allow users, including contractors or representatives assigned to a specific cluster, to select it automatically.

## Requirements

- `tsh` must recognize the `TELEPORT_KUBE_CLUSTER` environment variable and assign its value to `KubernetesCluster` when no Kubernetes cluster is specified through the CLI.

- A Kubernetes cluster specified through the CLI must take precedence over `TELEPORT_KUBE_CLUSTER`.

- `tsh` must recognize both `TELEPORT_CLUSTER` and the legacy `TELEPORT_SITE` environment variable for setting `SiteName`. When both are set, `TELEPORT_CLUSTER` must take precedence.

- A `SiteName` specified through the CLI must take precedence over `TELEPORT_CLUSTER` and `TELEPORT_SITE`, whether either or both environment variables are set.

- When `TELEPORT_HOME` is set, its normalized value must be assigned to `HomePath`, overriding any value supplied through the CLI. Path normalization must remove trailing separators; for example, `teleport-data/` must become `teleport-data`.

- Empty or unset environment variables must not overwrite existing CLI values. If no applicable CLI or environment value is provided, `KubernetesCluster`, `SiteName`, and `HomePath` must remain empty.
</change_description>

<questions>
[D2] What is the exact name and signature of the function that applies these environment variables to the tsh CLI configuration (its parameter types, including how the environment lookup is passed in)? Which fields must it update, and does this change introduce any new public interfaces?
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

Give one entry for every question id: D2.
