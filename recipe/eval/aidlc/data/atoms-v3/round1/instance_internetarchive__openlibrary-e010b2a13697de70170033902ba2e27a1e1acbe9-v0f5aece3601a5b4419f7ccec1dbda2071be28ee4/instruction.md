You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: Expose external identifiers from Project Runeberg in work metadata

### Description

Open Library currently supports multiple external book providers such as Project Gutenberg, but there is no way to represent identifiers from Project Runeberg in the metadata for works. This creates a gap in coverage, since works available from Runeberg cannot be surfaced or linked consistently within the system.

Without support for Runeberg identifiers, users and downstream features cannot take advantage of this additional source of open-access literature. This limits the diversity of accessible content, especially for Nordic and Scandinavian works.

Work metadata should include a dedicated field for Runeberg identifiers, integrated in a consistent way with existing provider metadata.

## Requirements
- The work metadata document produced for search results must include a new field for Project Runeberg identifiers, consistently present alongside the existing provider identifier fields such as `id_project_gutenberg`, `id_librivox`, `id_standard_ebooks`, and `id_openstax`.

- The value of the new field must be a list of strings (`list[str]`), populated from the corresponding identifiers present in the source document when available.

- The `ProjectRunebergProvider` must be registered in the module-level provider list so it participates in search-key generation and provider dispatch like the existing providers.

## New Interfaces
- Path: `/app/openlibrary/book_providers.py`
- Name: `book_providers.ProjectRunebergProvider`
- Type: class
- Input: N/A
- Output: N/A
- Description: Book provider class for Project Runeberg, a trusted provider of classic Nordic (Scandinavian) literature in electronic form.
</change_description>

<questions>
[D1] What is the exact name of the new field for Project Runeberg identifiers in the work metadata document produced for search results?

[F2] What value should the new Project Runeberg identifier field hold when the source document has no Runeberg identifiers, and should the field still be included in that case?

[D4] What short name should ProjectRunebergProvider use, i.e. the string by which it is resolved through the provider-by-name lookup?

[D5] What is the exact name and signature (parameters, types, return type) of the ProjectRunebergProvider method that decides whether an Internet Archive item ID belongs to Project Runeberg content?

[F4] What rule should ProjectRunebergProvider use to decide that an Internet Archive item ID (ocaid) is Project Runeberg's, including which string it checks for and where in the ID that string must appear?

[D6] What is the exact name and signature (parameters, types, return type) of the ProjectRunebergProvider method that returns the options for reading an edition from Project Runeberg?

[F5] What should the ProjectRunebergProvider's reading/acquisition options for an edition consist of: how many options, of what access type and acquisition kind, and which existing providers should it mirror?

[F6] What exact URL format should be used for the Project Runeberg reading link, and from which value of the edition is it built?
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

Give one entry for every question id: D1, F2, D4, D5, F4, D6, F5, F6.
