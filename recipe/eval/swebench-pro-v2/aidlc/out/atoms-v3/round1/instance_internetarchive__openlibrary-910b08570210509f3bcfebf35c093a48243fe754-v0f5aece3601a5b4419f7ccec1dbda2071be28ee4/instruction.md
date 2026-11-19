You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title Normalize Google Books Responses into Open Library Edition Records

## Description
Google Books volume-search responses cannot currently be converted reliably into the edition-record format expected by Open Library. Responses may contain incomplete bibliographic information or return zero or multiple matches, resulting in inconsistent or unreliable metadata.
A response containing exactly one volume should produce a consistently structured Open Library edition record using the available metadata and appropriate defaults for missing optional fields. Responses containing zero or multiple volumes should not produce a record.

## Requirements
- The function must return `None` when the response's volume collection is missing, empty, or contains more than one volume.
</change_description>

<questions>
[D1] What is the exact name, parameter name, type signature (parameter and return types), and module/file location of the public function that converts a Google Books response into an Open Library edition record?

[F1] What exactly does the function receive as input (which level of the Google Books API payload), and which part of the single matching volume is used as the source for normalization?

[D2] Which exact set of keys must the returned edition record always contain?

[F3] From which field of the Google Books volume data are ISBNs extracted, how are they split into the record's ISBN fields by identifier type, and what value does each ISBN field take when no such ISBNs are present?

[F4] Which exact Google Books volume fields map to the record's title, subtitle, publication date, page count, description, and publishers fields?

[F5] What default values should the record use when the subtitle, page count, description, or publication date are missing from the Google Books data?

[F6] From which Google Books field are authors taken, in what exact structure is each author represented in the returned record, and what is returned when no authors are present?

[F7] How is the publisher value from the Google Books data represented in the record's publishers field when present, and what is the value when it is missing?

[F8] What exactly should the record's source_records field contain, including the identifier string format and which ISBN is chosen when several ISBNs of different types are available?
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

Give one entry for every question id: D1, F1, D2, F3, F4, F5, F6, F7, F8.
