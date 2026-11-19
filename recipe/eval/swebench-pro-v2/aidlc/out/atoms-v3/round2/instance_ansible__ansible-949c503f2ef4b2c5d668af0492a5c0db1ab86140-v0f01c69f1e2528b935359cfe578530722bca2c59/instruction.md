You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Configuration options for listed servers are not resolved consistently

## Description
Currently, the configuration options defined for each listed server are not recognized when settings are gathered, so default values such as timeouts are not applied and per-server options are not resolved, producing incomplete or inaccurate configuration results.

## Requirements
- When servers are named in `GALAXY_SERVER_LIST`, the option definitions for each one should be registered, skipping empty or falsy entries so that only real servers are taken into account.

- When a required Galaxy server option such as `url` has no configured value, resolving that server's configuration should fail by raising a dedicated required-option exception, so that a missing required option is reported distinctly from other configuration errors.

- When the supported Galaxy server options are looked up, the names `url`, `username`, `password`, `token`, `auth_url`, `api_version`, `validate_certs`, `client_id`, and `timeout` should be discoverable, with `url` treated as required.

- When optional defaults apply to a Galaxy server, the extra settings should make `token` default to `None`.

- When a galaxy server timeout is resolved, an explicit command value should take precedence over a per-server setting, which should in turn take precedence over the global Galaxy server timeout fallback, settling on 60 when nothing is configured.

- When the `ansible-galaxy` collection command builds its server connections, each server's resolved options such as `client_id` should be applied so that a configured value like `galaxy-ng` reaches the matching server.

## New Interfaces
- Type: class
- Output: N/A (exception)
- Description: Exception class raised when a required configuration option is missing for plugins or Galaxy server definitions.
</change_description>

<questions>
[D1] What is the exact name, owning class, file location, parameter list (with types) and return value of the new method that dynamically registers configuration definitions for each Galaxy server in a given list of servers?

[D2] What is the exact name and file location of the new exception class used to signal a missing required option, and what constructor arguments does it accept?

[D3] Under what exact name, and from which module, are the supported Galaxy server option definitions exposed?

[D4] What is the exact name of the structure that holds the additional settings (defaults, choices, etc.) layered on top of the base Galaxy server option definitions, and from which module is it available?

[F4] In the additional per-server settings for Galaxy servers, which values are allowed for the API version option?

[F6] In the additional per-server settings for Galaxy servers, where does the timeout option take its default value from, and under what condition is that default applied?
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

Give one entry for every question id: D1, D2, D3, D4, F4, F6.
