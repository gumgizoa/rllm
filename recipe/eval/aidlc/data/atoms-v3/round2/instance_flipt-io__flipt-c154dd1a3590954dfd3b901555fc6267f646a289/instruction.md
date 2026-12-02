You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Flipt Configuration Lacks a metadata Section for Version Check Preferences

## Description

Flipt's configuration structure has no metadata section for application-level settings. In particular, there is no way to express whether the application should check for newer versions of Flipt at startup, so that preference cannot be represented in the configuration model.

## Current Behavior

The top-level `Config` structure exposes sections such as log, ui, cors, cache, server, and database, but it has no metadata section and no option describing version-check behavior.

## Expected Behavior

`Config` should gain a metadata section that holds application-level options, starting with a preference for whether the startup version check should run. When no metadata section is provided, that preference defaults to enabled, so existing behavior is preserved.

The deliverable is the configuration model only: the metadata section on `Config`, its option, and its default value. Wiring an actual runtime version check, or reading a user-supplied value out of a config file, is not part of this task.

## Requirements

- Add a metadata section to `Config`.

- `Config.Default()` enables this preference by default, so the version-check preference is true when no metadata section is configured, preserving backward-compatible behavior.

- The configuration package must continue to build, load, and validate without regression.
</change_description>

<questions>
[D1] What exact field name should the new metadata section have on the top-level `Config` struct, what is the exact name of the struct type backing it, and in which package is that type defined?

[D2] What fields does the metadata section's struct contain? Give the exact field name(s) and Go type(s), including the field that represents the startup version-check preference.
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

Give one entry for every question id: D1, D2.
