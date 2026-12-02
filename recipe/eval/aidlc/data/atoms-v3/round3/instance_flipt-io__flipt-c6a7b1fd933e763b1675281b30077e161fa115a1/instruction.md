You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: Export files lack namespace and version metadata; import does not validate them

### Description

Exported configuration files previously lacked metadata such as the namespace or version format. This absence could lead to unintended imports into the wrong environment, particularly when working with multiple namespaces. Without validation, files might be imported incorrectly, introducing silent configuration conflicts.

## Requirements
- The `NewImporter` function must completely replace the former positional-parameter constructor. Its signature must be `NewImporter(store Creator, opts ...ImportOpt) *Importer`. When constructed with no options, the resulting importer must have an empty namespace and must not create namespaces.

- The type `ImportOpt` must be defined in `internal/ext/importer.go` as `func(*Importer)`.

- An exported option constructor `WithNamespace(ns string) ImportOpt` must be provided. Applying the returned option to an importer sets the CLI-provided namespace used during import.

- An exported option constructor `WithCreateNamespace() ImportOpt` must be provided. Applying the returned option makes the importer create the target namespace when it does not already exist.

- The supported document version string is `"1.0"`. A document with an empty or absent version must be accepted. The version is read from YAML into a string field, so an unquoted scalar such as `version: 1.0` is decoded as the string `"1.0"` and must also be accepted. Only a non-empty version that is not `"1.0"` is unsupported; in that case the importer must return an error with the exact format: `unsupported version: <version>`.

- When the document contains a namespace and the CLI namespace is not provided, the importer must use the document's namespace for all imported resources.

- When the CLI namespace is provided and the document namespace is empty, the importer must use the CLI-provided namespace for all imported resources.

- The exporter must write a `version` field set to `"1.0"` and a `namespace` field set to the current namespace into the exported YAML document.

- The in-memory document representation in `internal/ext` must carry the version and namespace metadata so that exported documents serialize these fields and imported documents can read them back.

## New Interfaces
- Path: `internal/ext/importer.go`
- Name: `ext.ImportOpt`
- Type: function
- Input: (none)
- Output: (none)
- Description: A functional-option type defined as `func(*Importer)` used to configure an `Importer`.

- Path: `internal/ext/importer.go`
- Name: `ext.WithNamespace`
- Type: function
- Input: ns: string
- Output: ImportOpt
- Description: Returns an option that sets the importer's CLI-provided namespace to `ns`.

- Path: `internal/ext/importer.go`
- Name: `ext.WithCreateNamespace`
- Type: function
- Input: (none)
- Output: ImportOpt
- Description: Returns an option that makes the importer create the target namespace when it does not already exist.

- Path: `internal/ext/importer.go`
- Name: `ext.NewImporter`
- Type: function
- Input: store: Creator, opts: ...ImportOpt
- Output: *Importer
- Description: Constructs an importer from a Creator store and a variadic list of import options.
</change_description>

<questions>
[F4] Under what condition involving the document namespace and the CLI-provided namespace must the importer fail, and what exact error message format should it return in that case?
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

Give one entry for every question id: F4.
