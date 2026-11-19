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
