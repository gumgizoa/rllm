You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Scan results miss Package URL information in library output


## Description
Trivy scan results for filesystems and container images include a Package URL for each package under the package's `Identifier`. When these results are converted into Vuls scan output, that package URL is not carried into the library entries collected within `LibraryScanners`, so the `libraries.Libs` section of a Vuls report has no standardized identifier for a library and packages cannot be identified uniquely across ecosystems.

## Requirements
- When a Trivy JSON result is converted into a Vuls scan result, every library entry built from a package that reports a package URL in its `Identifier` must have its package URL set to that package URL string, unchanged.

- When a package in the Trivy result reports no package URL in its `Identifier`, the corresponding library entry must have an empty package URL and the conversion must still succeed.

- A library entry looked up through `LibraryScanners` must keep the package URL value it was collected with.

- The package URL must be extracted from the package URL reported under `Identifier` in Trivy JSON results.

- All library entries created during conversion must include the package URL.

- The `LibraryScanners` collection must contain `Library` objects with the populated package URL, ensuring consistency across scan outputs.
</change_description>

<questions>
[D1] How should the package URL be stored on the library entry model: which struct gets the new field, what is the field's exact name and Go type, and in what form is the value held (e.g. the textual form vs. some structured representation)?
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

Give one entry for every question id: D1.
