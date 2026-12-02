You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Inconsistent Coordinate String Parsing

## Description

The qutebrowser codebase lacks a standardized method for parsing user-provided coordinate strings (such as "13,-42") into QPoint objects. Currently, coordinate parsing is handled inconsistently across different parts of the application, leading to manual string manipulation when users provide coordinate input. This makes the codebase more fragile when dealing with coordinate-based commands and features.

## Current Behavior

Coordinate string parsing is handled ad-hoc throughout the codebase, with no shared helper for turning an "x,y" string into a QPoint. There is no consistent way to reject malformed coordinate input.

## Expected Behavior

The application should provide a centralized coordinate string parsing function that turns a valid "x,y" string into the corresponding QPoint, so that coordinate-related functionality can rely on a single, consistent helper. When the input cannot be interpreted as a pair of integer coordinates, the function should signal this to callers by raising a ValueError.

## Requirements
- A function for parsing coordinate strings should accept a string in "x,y" format and return a QPoint whose x and y coordinates are the two integer values from the string.

- Parsing should split the input on a comma into exactly two values and convert each value to an integer, so that a string such as "123,789" yields a QPoint at x=123, y=789.

- Negative integer coordinates should be supported, so that a string such as "-123,-789" yields a QPoint at x=-123, y=-789.

- When the input is not a valid "x,y" pair of integers (for example, it does not contain exactly two comma-separated values, or a value is not an integer), the function should raise a ValueError.
</change_description>

<questions>
[D1] What is the exact name of the new coordinate-string parsing function, in which module file of the qutebrowser codebase should it live, and what is its exact signature (parameter name and type, return type)?

[F4] How should the coordinate parsing function behave when both values are syntactically valid integers but their magnitude exceeds what a QPoint coordinate can hold — which exception, if any, should callers see in that case?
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

Give one entry for every question id: D1, F4.
