You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: Importing flags and segments fails when some already exist in the database

### Description
Currently, importing flags and segments that already exist in the database causes the import to fail, leaving no way to add only the new items to an existing configuration.

## Requirements
- The import should accept a new boolean argument that lets it continue without dropping data, leaving already present flags and segments in place instead of failing on conflicts. All callers (including the CLI import command and any benchmark/fuzz helpers) must pass this argument.

- When this option is active, flags and segments whose key already exists in the target namespace should be left untouched rather than recreated, and only the genuinely new ones should end up created.

- With the setting disabled the import should behave exactly as it did before and issue no calls to list existing flags or segments.

- The CLI import command should expose a boolean flag to import only new data.
</change_description>

<questions>
[D3] Which new methods must be added to the importer's creator interface (the interface the importer uses to create flags and segments) so it can find out which flags and segments already exist? Please give the interface name, its file location, and each method's exact name and full Go signature, including the request and return types.

[F2] How should the importer find out which flags and segments already exist in the target namespace? Under what condition does this lookup happen, which methods are called and how many times, and what request is passed to them, both for a named namespace and for the default namespace?

[F4] When a flag or segment is skipped because it already exists, what happens to the definitions that belong to it in the import file (rules, variants, distributions, constraints, rollouts)? Which of these dependent definitions are still created for newly created flags and segments?

[D4] What is the exact name of the boolean flag the CLI import command should expose for importing only new data, and what should its help description say?

[F5] What is the default value of the CLI import command's new boolean flag, and how is its value passed on to the import function?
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

Give one entry for every question id: D3, F2, F4, D4, F5.
