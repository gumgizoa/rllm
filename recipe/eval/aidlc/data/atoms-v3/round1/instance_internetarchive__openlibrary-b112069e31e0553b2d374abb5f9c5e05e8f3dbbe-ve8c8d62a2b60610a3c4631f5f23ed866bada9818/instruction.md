You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Import validation should accept strong-identifier records, and placeholder publisher values should be normalized away

## Description

Some records imported via promise items arrive incomplete, often missing publish date, author, or publisher, even though they may carry a strong identifier such as an ISBN-10, ISBN-13, or LCCN. The import validator currently accepts only fully complete records, so otherwise-acceptable records that have the basic required data plus a strong identifier are rejected. Separately, placeholder publisher data inserted only to satisfy validation can leak through into stored records.

## Actual Behavior

Validation rejects a record unless it is fully complete. A record that has the basic required data and a valid ISBN/LCCN but is otherwise sparse fails validation. A placeholder publisher value left in the record after import preparation is treated as real data downstream.

## Expected Behavior

Import validation should accept a record that is either complete or that has the basic required data and at least one strong identifier (ISBN-10, ISBN-13, or LCCN). Normalization should strip the placeholder publisher value so downstream logic evaluates actual emptiness rather than the placeholder.

## Requirements
- The import validator's `validate` method should return successfully when the given record satisfies the strong-identifier model, which requires the record's basic required data and at least one strong identifier among `isbn_10`, `isbn_13`, or `lccn` supplied as a non-empty list of non-empty strings.

- A record that provides more than one strong identifier (for example both `isbn_13` and `isbn_10`, or both `isbn_13` and `lccn`) should still validate successfully under the strong-identifier model.

- A record that is not complete and whose only candidate strong identifier is empty (e.g. an `isbn_13` list containing only an empty string) should be rejected.

- A strong identifier supplied as a list containing only an empty string must not count as a valid strong identifier; it must be treated as absent for the purpose of the strong-identifier model.

- The import normalization routine should remove a placeholder publisher value so that downstream logic evaluates the field as empty rather than as a placeholder, while leaving any present, non-placeholder author and publish-date values unchanged.

## New Interfaces
- Path: `openlibrary/plugins/importapi/import_validator.py`
- Name: `import_validator.CompleteBookPlus`
- Type: class
- Input: fields of types NonEmptyStr, NonEmptyList[NonEmptyStr], NonEmptyList[Author], NonEmptyList[NonEmptyStr], NonEmptyStr
- Output: CompleteBookPlus instance
- Description: Pydantic model for a complete book.

- Path: `openlibrary/plugins/importapi/import_validator.py`
- Name: `import_validator.StrongIdentifierBookPlus`
- Type: class
- Input: the basic required fields (NonEmptyStr, NonEmptyList[NonEmptyStr]), isbn_10: NonEmptyList[NonEmptyStr] | None, isbn_13: NonEmptyList[NonEmptyStr] | None, lccn: NonEmptyList[NonEmptyStr] | None
- Output: StrongIdentifierBookPlus instance
- Description: Pydantic model for a book identified by its basic required data and at least one strong identifier (ISBN-10, ISBN-13, or LCCN).

- Path: `openlibrary/plugins/importapi/import_validator.py`
- Name: `StrongIdentifierBookPlus.at_least_one_valid_strong_identifier`
- Type: method
- Input: self
- Output: self
- Description: Model validator.
</change_description>

<questions>
[F1] What exactly does the complete-record model (CompleteBookPlus) require for a record to count as complete — which field names, with which non-emptiness constraints (including any constraints on nested author entries)? And what value should the import validator's `validate` method return when a record satisfies this model?

[F4] What should the import validator's `validate` method do when a record satisfies neither the complete-record model nor the strong-identifier model? If it raises, which exact exception type should it raise?

[F6] What is the exact placeholder publisher value that import normalization should treat as a placeholder, and how exactly should normalization remove it from the record?

[F8] In the `at_least_one_valid_strong_identifier` model validator, under what exact condition should validation fail, and which exact exception type should it raise in that case?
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

Give one entry for every question id: F1, F4, F6, F8.
