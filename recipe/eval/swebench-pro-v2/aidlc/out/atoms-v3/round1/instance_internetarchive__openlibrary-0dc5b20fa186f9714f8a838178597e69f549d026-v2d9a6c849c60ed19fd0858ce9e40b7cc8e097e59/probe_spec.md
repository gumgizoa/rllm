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
