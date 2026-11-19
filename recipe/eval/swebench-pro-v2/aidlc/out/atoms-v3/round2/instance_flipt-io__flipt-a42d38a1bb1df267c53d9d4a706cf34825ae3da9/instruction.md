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
- The CSRF key value must also be loadable from the environment using the project's standard environment-variable binding scheme (e.g. `FLIPT_AUTHENTICATION_SESSION_CSRF_KEY`), consistent with how every other configuration field is bound.

## Actual Behavior

Before this change, no CSRF key field exists in the authentication session configuration. As a result:
- Configuration files cannot define a CSRF key under `authentication.session.csrf.key`.
- The value cannot be supplied through the corresponding environment variable.
- There is no place in the runtime configuration to hold the parsed CSRF key.

## Steps to Reproduce

1. Attempt to add `authentication.session.csrf.key` in a configuration file.
2. Load the configuration and observe that the key is ignored because no such field exists.
3. Attempt to supply the value via `FLIPT_AUTHENTICATION_SESSION_CSRF_KEY` and observe that there is no matching binding.

## Requirements
- The authentication session configuration must include a CSRF configuration section exposed at `authentication.session.csrf`, with a string field `key` at `authentication.session.csrf.key`.

- The configuration loader must correctly parse a YAML file that sets `authentication.session.csrf.key` and map that value into the authentication session configuration used at runtime, so the loaded configuration reflects the provided key.

- The CSRF key value must be bindable from the environment using the project's standard environment-variable scheme, such that `FLIPT_AUTHENTICATION_SESSION_CSRF_KEY` populates `authentication.session.csrf.key`, consistent with the env binding used for all other configuration fields.

## New Interfaces
- Path: `internal/config/authentication.go`
- Name: `config.AuthenticationSessionCSRF`
- Type: struct
- Input: (none)
- Output: (none)
- Description: Configuration struct holding CSRF prevention settings for the authentication session; exposes a single string field `Key` (mapstructure tag `key`) and is embedded into `AuthenticationSession` as the `CSRF` field (mapstructure tag `csrf`).
</change_description>

<questions>
[F1] How should the CSRF key field behave when the configuration is serialized to JSON (e.g. by endpoints that marshal the config), and what exact JSON struct tag should the field carry?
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

Give one entry for every question id: F1.
