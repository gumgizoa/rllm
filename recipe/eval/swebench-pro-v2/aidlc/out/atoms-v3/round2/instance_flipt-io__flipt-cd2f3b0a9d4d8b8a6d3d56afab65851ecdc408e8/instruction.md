You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Support list operators `isoneof` and `isnotoneof` for evaluating constraints on strings and numbers


## Description
The Flipt constraint evaluator only compares a context value against a single constraint value, using equality, prefix, suffix or presence operators. There is no operator that checks whether a value belongs to a set of values, so users who need that have to create several duplicate constraints, which is tedious and error-prone. String and number constraints cannot carry a list of values expressed as a JSON array, and creating or updating a constraint does not check that such a list is valid JSON of the correct element type or that it stays within a maximum number of items.

## Requirements
- When a string constraint uses the `isoneof` operator, the evaluation must report a match if the context value is equal to one of the strings in the constraint's JSON array value, and no match otherwise.

- When a string constraint uses the `isnotoneof` operator, the evaluation must report a match if the context value is not equal to any string in the constraint's JSON array value, and no match if it is equal to one of them.

- When the value of a string `isoneof` constraint is not valid JSON or contains non-string elements, the evaluation must report no match without returning an error.

- When a number constraint uses the `isoneof` operator, the evaluation must report a match if the numeric context value is present in the constraint's JSON array of numbers, and no match otherwise.

- When the value of a number `isoneof` or `isnotoneof` constraint cannot be parsed as a JSON array of numbers, the evaluation must return an error instead of reporting no match.

- `isoneof` and `isnotoneof` must be accepted as valid constraint operators for both the string and the number comparison types.

- Every error returned by the array-value validation helper must be a validation error.

- When a create or update constraint request with operator `isoneof` or `isnotoneof` and the string comparison type has a value that is not a valid JSON array of strings, validation must fail with a validation error.

- When a create or update constraint request with operator `isoneof` or `isnotoneof` and the number comparison type has a value that is not a valid JSON array of numbers, validation must fail with a validation error.

- When a create or update constraint request with operator `isoneof` or `isnotoneof` has a JSON array value exceeding the maximum number of items, validation must fail with a validation error.

- String `isoneof` must match when the input value appears in the JSON array of strings. String `isnotoneof` must match when the input does NOT appear in the array. If the constraint value for a string `isoneof` is invalid JSON or contains non-string elements, the operator must report no match without raising an error.

- Number `isoneof` must match when the numeric input appears in the provided JSON array of numbers, and must not match otherwise.

- `isoneof` and `isnotoneof` must be included in the set of valid operators, classified under both string and number operator categories.

- The array-value validation helper must verify that values for `isoneof` and `isnotoneof` constraints are valid JSON arrays of the expected element type (strings for a string comparison type, numbers for a number comparison type) and must reject arrays exceeding the maximum number of items. On invalid JSON or elements of the wrong type it must return a validation error. On arrays exceeding the maximum it must return a validation error. Both the create-constraint and update-constraint request validators must call this helper whenever the operator is `isoneof` or `isnotoneof` and propagate its error unchanged.

- When the constraint value for a number `isoneof` or `isnotoneof` cannot be parsed as a JSON array of numbers, the evaluation must return an error rather than silently reporting no match (unlike string constraints, which report no match without error).
</change_description>

<questions>
[F5] For number constraints using the `isnotoneof` operator, exactly when should evaluation report a match and when no match, relative to whether the numeric context value is present in the constraint's JSON array of numbers?

[D1] What is the exact name of the helper that validates array constraint values? Which package or location must it be defined in? What is its exact parameter list (names, order and meaning of each argument) and its return type?

[F8] For a string comparison type with operator `isoneof` or `isnotoneof`, what exact error message must validation return when the value is not a valid JSON array of strings? How is the property name formatted inside that message?

[F9] For a number comparison type with operator `isoneof` or `isnotoneof`, what exact error message must validation return when the value is not a valid JSON array of numbers? How is the property name formatted inside that message?

[F10] What is the maximum number of items allowed in an `isoneof`/`isnotoneof` constraint value array? What exact error messages must validation return when that maximum is exceeded, for string comparisons and for number comparisons, and how is the property name formatted in them?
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

Give one entry for every question id: F5, D1, F8, F9, F10.
