You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Configurable log encoding (console / json)

## Describe the bug:

Flipt's configuration does not model the log output format. There is no configuration option in `config.yml` or via environment variables that lets an operator declare whether logs should use the human-readable `console` format or a structured `json` format, and the configuration loader has no typed representation of the chosen encoding.

## Actual Behavior

The `log` section of the configuration has no `encoding` setting. There is no way to express `"json"` (or explicitly `"console"`) as the desired log output format, and the parsed configuration carries no field describing the encoding.

## Expected behavior:

- It must be possible to configure the log output format to `"console"` or `"json"`.

- The configured value must be parsed into a typed value on the loaded configuration so that downstream code can select the appropriate logger behavior in a type-safe way.

- When the encoding setting is omitted, the configuration must default to the `console` encoding.

## Additional context:

Introducing a typed log encoding on the configuration is the foundation for emitting structured logs that integrate with log aggregation pipelines, and keeps the encoding value consistent across deployment environments.

## Requirements
- The console and json encoding constants must be ordered such that the console constant precedes the json constant, reserving the zero value so it is not assigned to either valid encoding.

- The configuration loader must read the encoding setting and, when present, map its string value ("console" or "json") to the corresponding typed encoding constant and store it on the parsed `LogConfig`; an encoding of "json" must resolve to the json constant.

- When the encoding is not provided through either the configuration file or the environment, the default configuration must leave the encoding on `LogConfig` set to the console constant.
</change_description>

<questions>
[R2] Through which exact configuration-file key and which exact environment variable name should an operator set the log output format, and which values are accepted?

[D1] What is the exact name of the new typed representation of the log encoding, what kind of Go type should it be, and in which package and file should it be defined?

[D2] What are the exact exported names of the two constants representing the console and json encodings, and what type do they have?

[D3] What method, if any, should the log encoding type expose to convert a value to text? Please give its exact name, receiver, parameters and return type.

[F2] What exact string should the encoding type's string-conversion method return for the console constant, and what exact string for the json constant?

[D4] What is the exact name and type of the field on `LogConfig` that holds the configured log encoding?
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

Give one entry for every question id: R2, D1, D2, D3, F2, D4.
