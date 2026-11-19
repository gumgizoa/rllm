You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title Parse locally reachable IPv4 and IPv6 routes on Linux

## Description

The Linux network facts class does not provide a helper for retrieving locally reachable addresses and prefixes from the Linux local routing tables. A helper is needed to query the IPv4 and IPv6 local route tables and return their `local` entries separated by address family.

## Requirements

- The method must call `self.module.run_command` with `[<ip executable path>, '-4', 'route', 'show', 'table', 'local']` for IPv4 and `[<ip executable path>, '-6', 'route', 'show', 'table', 'local']` for IPv6.

- Only output lines whose first token is `local` must be included, using the second token as the address or prefix.

- Lines beginning with other route types, including `broadcast` and `multicast`, must be excluded.

- IPv4 entries must be returned in the IPv4 list and IPv6 entries in the IPv6 list, preserving their order in the command output.
</change_description>

<questions>
[D1] What exact name, signature (including parameters and their types) and return type should the new helper have, which class should it belong to, and in which file should it be defined?

[D2] What is the exact structure of the value the helper returns: which keys does it contain and what does each key hold?

[F2] How exactly should the arguments be passed when the helper invokes the command-running method: what goes in positionally, and should any other positional or keyword arguments be supplied?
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

Give one entry for every question id: D1, D2, F2.
