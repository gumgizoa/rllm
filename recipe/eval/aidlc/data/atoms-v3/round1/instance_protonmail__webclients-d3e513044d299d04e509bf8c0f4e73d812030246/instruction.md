You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Standardizing mail metrics helper functions.

## Description.

The mail web application includes helper functions used to prepare data for metrics. Currently, mailbox identifiers and page size configuration may not be consistently standardized, which could lead to incorrect or unclear metric labels. To ensure reliable metrics, these helpers must normalize mailbox IDs and page size values.

## Actual Behavior.

Mailbox identifiers may be inconsistent for user-defined labels or built-in system labels, and page size configuration may produce non-standard string values or fail when the configuration is missing or undefined.

## Expected Behavior. 

Mailbox identifiers and page size values should be consistent and produce predictable outputs, even when the mail configuration is missing or when labels are custom, ensuring metrics can be accurately interpreted and used for analysis.

## Requirements
- Implement a helper function that normalizes mailbox identifiers for metrics by returning "custom" for user-defined labels/folders and returning the original label ID unchanged (as a `MAILBOX_LABEL_IDS` value) for built-in system mailboxes.

- Implement a helper function that converts the mail configuration page size to a standardized string value.
</change_description>

<questions>
[D1] In which file (exact path within the repository) should the new mail metrics helper functions be placed?

[D2] What is the exact exported name and TypeScript signature (parameter name, parameter type and return type) of the helper that normalizes mailbox identifiers for metrics, and from which module is it exported?

[D3] What is the exact exported name and TypeScript signature (parameter name, parameter type including whether it may be absent, and return type) of the helper that converts the mail configuration page size to a string, and from which module is it exported?

[F2] For each value of the mail settings page size enumeration, what exact string should the page size helper return?

[F3] What exact string should the page size helper return when the mail settings object is missing, when its page size is undefined, or when the page size does not match any known value?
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

Give one entry for every question id: D1, D2, D3, F2, F3.
