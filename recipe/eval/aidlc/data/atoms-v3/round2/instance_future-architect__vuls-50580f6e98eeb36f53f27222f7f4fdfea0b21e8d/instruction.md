You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title Support WPScan Enterprise fields in WordPress vulnerability ingestion

## Description
WordPress vulnerability ingestion currently handles the basic WPScan response shape, but enriched fields from WPScan Enterprise responses are not consistently represented in the generated vulnerability records.
When Enterprise data is available, converted records should preserve the vulnerability's descriptive text, proof-of-concept details, CVSS v3 scoring, vector, and severity, the introduced version, and fixed-version information, along with existing identifiers, public references, and vulnerability classification. The vulnerability record's publication timestamp is taken from the response's record-creation timestamp (`created_at`) and its last-modification timestamp from the response's record-update timestamp (`updated_at`); any separately reported issue-publication date is retained on the deserialized response model for completeness but must not overwrite these record timestamps.
When those Enterprise fields are absent or null, ingestion should still complete successfully and produce consistent vulnerability records without fabricating missing enriched data.

## Requirements
- The deserialized issue-publication date value is retained on the response model for completeness only and must not be propagated to the generated vulnerability record's publication timestamp.
- The generated vulnerability record's publication timestamp must be sourced from the response's `created_at` field, and its last-modification timestamp from `updated_at`.

- When `references.url` values are present, they must be preserved as vulnerability references.

- When the proof-of-concept or introduced-version values are present, they must be recorded in the generated CVE content optional fields map.

- When optional Enterprise fields are absent or null, conversion must complete without error and must not populate fabricated values.

- The generated vulnerability record must preserve the CVE identifier, title, vulnerability type, publication timestamp (sourced from the response's `created_at`), last-modification timestamp (sourced from the response's `updated_at`), confidence, package name, and fixed version information.

- The WPScan deserialization models used for this conversion must remain internal to the detector package, and no new public APIs or public interface changes should be introduced.

## New Interfaces
No new interfaces are introduced.
</change_description>

<questions>
[R2] Which exact JSON field names from the WPScan Enterprise response must the WordPress vulnerability deserialization support, covering the issue-publication date, summary text, proof-of-concept, CVSS data, verification status, fixed version and introduced version?

[F3] In the WPScan CVSS object, what is the exact JSON field name for the numeric rating and in what JSON type does it arrive? How should it be converted into the internal CVSS v3 representation, and what should happen to the CVSS v3 vector and severity?

[F4] Which WPScan response field should populate the vulnerability summary in the generated CVE content, and under what condition?

[F8] What exact state should the generated CVE content's container for optional extra values have when none of the optional values are present in the response?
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

Give one entry for every question id: R2, F3, F4, F8.
