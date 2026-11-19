You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Add configurable CSRF key to authentication session configuration

## Type of Issue
Feature

## Component
HTTP server configuration / Authentication session

## Problem

The application currently has no way to configure a Cross-Site Request Forgery (CSRF) key. The authentication session configuration does not expose any CSRF-related settings, so configuration files and environment variables cannot define a CSRF key, and the value cannot be parsed into the runtime configuration. This gap prevents CSRF-related settings from being expressed in configuration and loaded consistently with the rest of the authentication session settings.

## Expected Behavior
- The authentication session configuration should accept a CSRF key value at `authentication.session.csrf.key`.
- When a CSRF key is provided in a configuration file, the configuration loader must correctly parse it and map it into the authentication session configuration used at runtime.

## Actual Behavior

Before this change, no CSRF key field exists in the authentication session configuration. As a result:
- Configuration files cannot define a CSRF key under `authentication.session.csrf.key`.
- There is no place in the runtime configuration to hold the parsed CSRF key.

## Steps to Reproduce

1. Attempt to add `authentication.session.csrf.key` in a configuration file.
2. Load the configuration and observe that the key is ignored because no such field exists.

## Requirements
- The authentication session configuration must include a CSRF configuration section exposed at `authentication.session.csrf`, with a string field at `authentication.session.csrf.key`.

- The configuration loader must correctly parse a YAML file that sets `authentication.session.csrf.key` and map that value into the authentication session configuration used at runtime, so the loaded configuration reflects the provided key.
</change_description>

<questions>
[R4] Besides configuration files, how else must the CSRF key under authentication.session.csrf.key be settable at load time, and what exact name would a user use to supply it that way?

[F1] How should the CSRF key field behave when the configuration is serialized to JSON (e.g. by endpoints that marshal the config), and what exact JSON struct tag should the field carry?

[D1] What is the exact name of the new Go struct that holds the CSRF settings for the authentication session, in which file should it be defined, and what are its field's exact Go name, type and mapstructure tag?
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

Give one entry for every question id: R4, F1, D1.
