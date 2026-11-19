You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title:

Add CUE-based validation of Flipt feature configuration YAML.

## Description:

Flipt feature configurations are expressed as YAML files (for example `features.yaml`), but there is currently no mechanism to check those files against the schema and constraints Flipt expects. As a result, invalid configurations may pass unnoticed until runtime, leading to errors that are harder to diagnose and resolve. Users cannot reliably confirm whether their configuration files adhere to the expected schema and value constraints before deployment.

## Actual Behavior:

When users provide YAML configuration files to Flipt, there is no way to validate them against a schema beforehand. Schema violations and invalid values (for example a percentage outside the allowed range) are only discovered later during execution.

## Expected Behavior:

Flipt should embed a CUE schema describing the structure and constraints of feature configuration files and provide a core validation routine that compiles a YAML configuration against that schema. Validating a well-formed configuration should succeed with no error. Validating a configuration that violates a constraint should fail and surface the underlying CUE constraint-violation message verbatim, so detailed diagnostics (such as which field is out of bounds) are preserved for the caller.

## Requirements
- When the input YAML is well-formed and satisfies all schema constraints, the validation routine must return `nil`.

- The validation routine must preserve the original CUE validation error message verbatim, with no added prefix, suffix, newline, or other surrounding text, and the returned error must not be wrapped, joined, or replaced by any sentinel error.

- Test fixtures must be provided at `fixtures/valid.yaml` (a configuration that satisfies the schema) and `fixtures/invalid.yaml` (a configuration whose first flag has a first rule whose first distribution violates a schema constraint).

## New Interfaces
No new interfaces are introduced.
</change_description>

<questions>
[R2] What structure must the embedded CUE schema describe for a Flipt feature configuration? Please specify the top-level fields (and which are optional), which entities each list contains, and how those entities nest.

[F1] Which field on a rule's distribution does the schema constrain, and what is its exact allowed range, including whether the bounds are inclusive?

[D1] In which Go package and directory should the CUE schema and validation routine live? What is the exact file name of the schema definition, and how should it be made available to the validation routine at runtime?

[F2] What exact steps must the validation routine perform, given a CUE context and the input bytes? Specifically: how is the schema loaded into the context, how is the input parsed, how are parse failures returned, how is the input value built and combined with the schema, and what exactly is returned?

[F5] For the invalid fixture, what exact out-of-range value should the offending distribution field contain? What exact, byte-for-byte error string must the validation routine's returned error produce for that fixture?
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

Give one entry for every question id: R2, F1, D1, F2, F5.
