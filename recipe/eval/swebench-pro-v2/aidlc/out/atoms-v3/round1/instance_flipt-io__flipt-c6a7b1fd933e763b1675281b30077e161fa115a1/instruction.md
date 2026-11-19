You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: Export files lack namespace and version metadata; import does not validate them

### Description

Exported configuration files previously lacked metadata such as the namespace or version format. This absence could lead to unintended imports into the wrong environment, particularly when working with multiple namespaces. Without validation, files might be imported incorrectly, introducing silent configuration conflicts.

## Requirements
- The type `ImportOpt` must be defined in `internal/ext/importer.go` as `func(*Importer)`.

- An option must be provided that, when applied to an importer, sets the CLI-provided namespace used during import.

- An option must be provided that, when applied to an importer, makes the importer create the target namespace when it does not already exist.

- The exporter must write the document version and the current namespace into the exported YAML document, and the importer must be able to read them back.

## New Interfaces
- Path: `internal/ext/importer.go`
- Name: `ext.ImportOpt`
- Type: function
- Input: (none)
- Output: (none)
- Description: A functional-option type defined as `func(*Importer)` used to configure an `Importer`.
</change_description>

<questions>
[D1] What is the exact name and full signature of the importer constructor in internal/ext/importer.go (parameters, their types, and return type), and how does it relate to the existing constructor?

[D3] What is the exact name and signature of the exported option constructor that sets the CLI-provided namespace on an importer, and in which file does it live?

[D4] What is the exact name and signature of the exported option constructor that makes the importer create the target namespace if it does not exist, and in which file does it live?

[F1] When the importer is constructed without any options, what namespace does it hold and what is its namespace-creation behaviour?

[F2] Which document version value(s) does the importer accept, how should a missing/empty version or an unquoted numeric version scalar in the YAML be treated, and which versions are considered unsupported?

[F3] What exact error message should the importer return when the document's version is unsupported?

[F4] Under what condition involving the document namespace and the CLI-provided namespace must the importer fail, and what exact error message format should it return in that case?

[F5] When the imported document specifies a namespace but no CLI namespace was provided, which namespace should the importer use for the imported resources?

[F6] When a CLI namespace is provided but the imported document does not specify a namespace, which namespace should the importer use for the imported resources?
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

Give one entry for every question id: D1, D3, D4, F1, F2, F3, F4, F5, F6.
