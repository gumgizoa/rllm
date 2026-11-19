You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Long free form cells break table alignment and cannot be abbreviated


## Description
Currently a rendered table sizes every column to its longest value, so one long piece of free form text pushes the columns beside it out of alignment and buries the rest of the row. Nothing can be printed beneath the table body either, leaving no place to tell a reader where the full text can be found.

## Requirements
 A column should be configurable with a title, a maximum cell length and a footnote label, and a column named only by a header should leave its maximum cell length at zero and its footnote label empty.

- A table should take a configured column and explanatory text tied to a footnote label.

- A cell within a positive maximum cell length, and every cell of a column whose maximum cell length is zero, should read exactly as it was given, since zero should leave a column unbounded.

- A column should be as wide as the text finally shown in it, counting any ellipsis and label.

- A maximum cell length value of `0` must disable truncation for that column.

- The width of each column must be calculated from the values actually rendered after truncation, including ellipses and footnote labels.

- Cells whose length is less than or equal to the column's maximum cell length, and cells in columns where the maximum cell length is `0`, must render unchanged without an ellipsis or footnote label.
</change_description>

<questions>
[R3] What must happen to the existing ways of creating a table from header names and adding rows of values once column configuration is introduced? Which existing constructor and row-adding functions are affected, and how must they behave?

[D1] Which package and file should hold the new public type that describes a configurable column? What is the type's exact name, and what are the exact names and Go types of its fields for the title, the maximum cell length and the footnote label?

[D2] What is the exact name and signature of the table method that adds a configured column, including its parameter type and its return value?

[D3] What is the exact name and signature of the table method that ties explanatory text to a footnote label? Give the parameter names, their order and types, and the return value.

[F2] When a cell is longer than a positive maximum cell length, exactly how is it rendered? Which characters of the original are kept, what ellipsis string is appended, and how is the footnote label attached, including spacing? How is it rendered when the column has no footnote label?

[F5] Where and in what exact format are footnotes printed in the rendered output? How is the footnote section separated from the table body, and how is each footnote line laid out?

[F6] Which registered footnotes appear in the output? How many times is a footnote printed when several truncated cells reference the same label?

[F7] How should a table without header names render? What happens to a row that has more values than the table has configured columns?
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

Give one entry for every question id: R3, D1, D2, D3, F2, F5, F6, F7.
