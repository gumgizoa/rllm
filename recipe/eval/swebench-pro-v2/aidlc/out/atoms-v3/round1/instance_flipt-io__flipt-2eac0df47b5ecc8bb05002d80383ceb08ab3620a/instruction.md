You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Telemetry payload doesn't reflect analytics state or backend and carries an outdated payload revision identifier

# Description

The 'flipt.ping' telemetry payload doesn't indicate whether analytics is enabled nor which analytics backend is configured (for example, ClickHouse) when analytics is turned on. This prevents consumers of telemetry from understanding the instance's analytics configuration based solely on the payload and the payload's revision identifier is not aligned with the current payload format revision, creating ambiguity when interpreting the emitted data.

# Steps to reproduce

1. Run Flipt with telemetry active.

2. Prepare two configurations:

- analytics disabled.

- analytics enabled with a backend (for example, ClickHouse).

3. Emit 'flipt.ping' and inspect the payload.

# Expected behavior

- When analytics is enabled, the payload clearly indicates that state and includes an identifiable value for the configured analytics backend.

- The payload includes a revision identifier that matches the current payload format revision.

# Actual behavior

- The payload lacks any analytics state or backend information even when analytics is enabled.

- The payload's revision identifier doesn't reflect the current format revision.

## Requirements

- All references to 'analytics.Client', 'analytics.Track', and so on must be changed to 'segment.*'.

## New Interfaces

No new interfaces are introduced.
</change_description>

<questions>
[F1] For this payload format revision, which exact property key in the 'flipt.ping' event carries the payload revision identifier, and what exact value must it have?

[F2] How must the per-instance identifier appear in the 'flipt.ping' payload? Please specify the exact property key, which field of the event envelope it must equal, and how it is persisted or generated across runs.

[D1] What is the exact property path of the Flipt-specific object inside the 'flipt.ping' payload properties? Which exact fields, including nested ones, must it contain, and what does each field reflect about the running instance?

[D2] At which exact property path in the payload is the analytics information exposed? What is the exact name and type of the field inside it that identifies the configured analytics backend?

[F3] Under which configuration conditions must the analytics information be present in the payload, and under which must it be absent? What constraint applies to the value of its backend field when it is present?

[F4] When analytics is enabled and ClickHouse is the configured analytics backend, what exact string must the payload's analytics backend field contain?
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

Give one entry for every question id: F1, F2, D1, D2, F3, F4.
