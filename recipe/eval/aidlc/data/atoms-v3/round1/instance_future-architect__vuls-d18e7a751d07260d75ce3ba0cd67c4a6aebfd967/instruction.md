You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Missing Support for Trivy JSON Parsing in Vuls
**Current Behavior:**

Vuls lacks native integration with the Trivy vulnerability scanner output. When security teams run Trivy scans and generate vulnerability reports in JSON format, there is no built-in mechanism within Vuls to consume this data. Users must either manually transform Trivy JSON reports into Vuls-compatible formats, write custom scripts to bridge the gap between tools, or maintain separate vulnerability management workflows. This creates operational friction and prevents teams from leveraging Vuls' reporting capabilities on Trivy scan results.

**Expected Behavior:**

Provide a parser library, in a new Go package, that converts a Trivy vulnerability report (the JSON array of `Results` produced by Trivy) into a Vuls `models.ScanResult`.

For every result in the report, the parser walks the vulnerabilities list and converts each entry into Vuls structures: it records the package name and installed version, the fixed version (or marks the package as not-yet-fixed when no fixed version is given), the normalized severity, the title and description, and the reference links.

The parser distinguishes operating-system package results from language/library results based on the result's `Type`: OS package types populate the scan result's package list and scan-context fields, while non-OS types are treated as scanned libraries. Result types the parser does not recognize do not cause the conversion to fail. The conversion preserves the caller-supplied fields already present on the scan result (such as `JSONVersion` and `ServerUUID`).

**Impact:**

This integration enables vulnerability management workflows where teams can use Trivy for scanning and Vuls for centralized reporting and analysis, by turning Trivy JSON directly into the Vuls scan-result model.

## Requirements
- Introduce an exported parsing function in a new Go package that unmarshals the input bytes as a Trivy `Results` list; if the JSON cannot be unmarshalled it returns a nil result and the error.

- Provide an exported helper that reports whether a given Trivy result `Type` string is a supported operating-system family.

- The caller-supplied fields already present on the scan result (such as `JSONVersion` and `ServerUUID`) are preserved.

- Every result whose `Type` is not a supported OS family is handled through the library path, regardless of the specific ecosystem (language/library ecosystems such as `npm`, `composer`, `pipenv`, `bundler`, and `cargo` are examples, not an exhaustive recognized set); a Trivy result whose `Type` is neither a supported OS family nor such an ecosystem does not cause the conversion to fail.

- The new package at `contrib/trivy/parser` must be declared as `package parser`.

- Every vulnerability yields an affected-package entry regardless of the result `Type`, including library-ecosystem results (for example a cargo advisory with no fixed version yields an affected-package entry marked not-yet-fixed in addition to its library fixed-in entry).

## New Interfaces
- Path: contrib/trivy/parser (package source file)
- Name: IsTrivySupportedOS
- Type: function
- Input: family string (a Trivy result type / operating-system family name)
- Output: bool (true if the family is a Trivy-supported OS)
- Description: Reports whether the given Trivy result type string corresponds to a supported operating-system family.
</change_description>

<questions>
[D1] What is the exact name, file path, and full Go signature (parameter names and types, return types) of the exported parsing function in the new parser package, and how does it relate to a caller-supplied destination scan result (does it populate and return it)?

[F2] How should each Trivy vulnerability entry be represented in the Vuls scan result: which map field of the scan result holds it, what is the map key, which identifier field on the per-vulnerability record is set and from which Trivy field, and what happens when the same identifier appears more than once (e.g., across several affected packages)?

[F3] What detection-confidence information must be attached to each per-vulnerability record created by the parser: how many confidence entries, which model type, and what exact score value and detection-method string?

[F4] For each vulnerability, how exactly should the affected-package entry be built: which model type and which list on the per-vulnerability record is it appended to, which Trivy fields map to which fields of that entry, and what exact field values indicate the 'not yet fixed' state when no fixed version is given versus when one is given?

[F7] How should a Trivy vulnerability's reference links be converted into Vuls references: which model type is used, what exact value goes into each reference's source field and which field holds the URL, how are duplicates handled, and in what order must the references be sorted?

[F8] Exactly which operating-system families should the OS-support helper recognize as supported, and from which external package are those family identifiers taken?

[F10] For a result whose Type is not a supported OS family, what exactly should be recorded: which model type and which list on the per-vulnerability record receives the library fix entry and which source values go into its key, name, and fixed-in fields, and in which model type and keyed by what are the library name and installed version accumulated?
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

Give one entry for every question id: D1, F2, F3, F4, F7, F8, F10.
