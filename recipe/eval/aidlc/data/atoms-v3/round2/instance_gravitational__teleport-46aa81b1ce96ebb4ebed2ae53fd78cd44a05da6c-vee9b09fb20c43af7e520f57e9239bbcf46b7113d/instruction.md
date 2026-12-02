You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Long free form cells break table alignment and cannot be abbreviated


## Description
Currently a rendered table sizes every column to its longest value, so one long piece of free form text pushes the columns beside it out of alignment and buries the rest of the row. Nothing can be printed beneath the table body either, leaving no place to tell a reader where the full text can be found.

## Requirements
 A public column descriptor named `Column` should carry `Title`, `MaxCellLength` and `FootnoteLabel`, and a column named only by a header should leave `MaxCellLength` at zero and `FootnoteLabel` empty.

- A table should take a configured column through `AddColumn` and explanatory text tied to a footnote label through `AddFootnote`, while columns and rows declared the way they are today keep behaving as they do today.

- A cell within a positive `MaxCellLength`, and every cell of a column whose `MaxCellLength` is zero, should read exactly as it was given, since zero should leave a column unbounded.

- A column should be as wide as the text finally shown in it, counting any ellipsis and label.

- A label should appear once however many shortened cells point at it, and a label nothing points at should not appear.

- A table with no header names should still show no header row, and values beyond the number of columns should still be dropped.

- The `lib/asciitable` package must expose a public `Column` struct with the fields `Title string`, `MaxCellLength int`, and `FootnoteLabel string`. A `MaxCellLength` value of `0` must disable truncation for that column.

- The `Table` type must provide an `AddColumn(Column)` method for appending a configured column and an `AddFootnote(label string, note string)` method for associating explanatory text with a footnote label.

- `MakeTable([]string)` and `AddRow([]string)` must preserve existing table behavior. Column widths must be calculated from the values actually rendered after truncation, including ellipses and footnote labels.

- Cells whose length is less than or equal to `MaxCellLength`, and cells in columns where `MaxCellLength` is `0`, must render unchanged without an ellipsis or footnote label.

- Each referenced footnote label must be emitted only once, even when multiple truncated cells use it. Registered footnotes that are not referenced by a truncated cell must not appear.

- Headless tables must continue to render without a header row. If a row contains more values than the configured number of columns, the excess values must continue to be ignored.

## New Interfaces
- Path: `lib/asciitable/table.go`

- Name: `Column`

- Type: struct

- Input: NA

- Output: NA

- Description: Public column descriptor exposing `Title string`, `MaxCellLength int`, and `FootnoteLabel string`, defining the column title, an optional cell-length limit, and a marker appended to truncated cells.

- Path: `lib/asciitable/table.go`

- Name: `Table.AddColumn`

- Type: method

- Input: `c Column`

- Output: NA

- Description: Appends a configured column to the table.

- Path: `lib/asciitable/table.go`

- Name: `Table.AddFootnote`

- Type: method

- Input: `label string, note string`

- Output: NA

- Description: Associates explanatory text with a footnote label that is displayed when truncated cells reference that label.
</change_description>

<questions>
[F2] When a cell is longer than a positive maximum cell length, exactly how is it rendered? Which characters of the original are kept, what ellipsis string is appended, and how is the footnote label attached, including spacing? How is it rendered when the column has no footnote label?

[F5] Where and in what exact format are footnotes printed in the rendered output? How is the footnote section separated from the table body, and how is each footnote line laid out?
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

Give one entry for every question id: F2, F5.
