You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Import alternate-script author names

## Describe the problem

The current MARC parsing only extracts names from the main personal name entry field. Author entries provided in alternate scripts through MARC 880 fields linked by subfield 6 are not imported. This results in missing alternate-script names in the parsed author data.

## Expected behavior

When MARC records include subfield 6 linkages to 880 fields, the parser should also capture the alternate-script names and include them in the author’s data.

## Impact

Without parsing alternate-script names, important non-Latin renderings of author names are lost, which reduces searchability and metadata completeness.

## Requirements
- When subfield `6` is present, it must be used to resolve a linkage to the corresponding `880` field. The linked `880` field must be read using the same name construction rules, and the resulting string(s) must be added to an array of alternate-script names on the author entry.
- The output author entry must retain its primary fields alongside the array of alternate-script names when alternate-script data is found.
</change_description>

<questions>
[R2] Which MARC fields should author data be parsed from, and which of them should support alternate-script names through the 880 linkage?

[R3] How should parsing of non-person name fields, such as corporate/organization names and meeting/event names, be affected by this change? Which MARC fields does this cover?

[D1] What new helper function should be added to build a normalized name string from a list of name parts? Give its exact name, the module/file it lives in, and its parameter name, parameter type and return type.

[D2] How should the existing function that reads a personal-name author entry change so that it can resolve the 880 linkage? Give the function's name, the new input it receives, and that input's default value.

[D3] What is the exact field name on the author entry under which the array of alternate-script names is stored?

[F1] How is the author entry's main name value built? Which subfields does it use, in what order, and what trimming and character removal is applied to each part? List the exact separator characters that are removed, and say which helper performs this on a list of parts.

[F2] How should a trailing period at the end of a constructed name, or at the end of a linked alternate-script name, be handled? Give the exact rule, including any cases where the period is kept, and say whether existing normalization logic should be reused.

[F3] Besides the main name, which other name value should the author entry record? Under what condition is it recorded, from which subfield, and how is it normalized?

[F4] How should life dates be extracted for an author entry? Which subfield are they taken from, which output fields receive them, and how is punctuation at the end of a date value handled?

[F5] What entity type field and value should be set on author entries parsed from personal-name fields? Give the exact key and the exact value.

[F7] How should the alternate-script names array be filled when an author field links to more than one 880 field, or when the linked fields yield the same name more than once?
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

Give one entry for every question id: R2, R3, D1, D2, D3, F1, F2, F3, F4, F5, F7.
