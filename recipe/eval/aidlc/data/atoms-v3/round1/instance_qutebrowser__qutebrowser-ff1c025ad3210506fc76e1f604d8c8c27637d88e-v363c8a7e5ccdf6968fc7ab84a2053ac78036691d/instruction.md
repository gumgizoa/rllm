You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: Default font size variable for UI fonts ## Description: Qutebrowser lets users set a default font family, but there’s no single place to set a default font size. This forces users to repeat the same size across many font settings and to update them individually whenever they want a larger or smaller UI font. ## Actual behavior: Changing the desired size requires editing multiple individual font options. ## Expected behavior: Any font setting whose value includes default_family should resolve to the configured family and size.

## Requirements

- Compatibility with `default_family` must be maintained, allowing font settings to combine both a default size placeholder and the `default_family` placeholder.
</change_description>

<questions>
[R2] What is the exact name of the new configuration setting that holds the default font size?

[F1] What value format does the new default font size setting accept (value type and the exact allowed syntax, including which units)?

[F2] What is the default value of the new default font size setting, and what value must it take during config initialization (which init function) when the user has not specified it?

[R3] How must the existing UI font setting defaults (which currently hardcode a size together with default_family) be changed? Give the exact current default string and the exact new default string, including the placeholder token used for the size.

[D1] Which existing config type class must gain a new optional constructor parameter to support validating values by pattern, and what is that parameter's exact name?

[F3] When a pattern is given to that string config type, which method must perform the validation, and which exact exception must be raised when the value does not match?

[F4] Which config type classes must support replacing the default size placeholder text with the configured default font size value?

[D2] What is the exact name, file location, method kind (instance/class/static), signature (parameters with types and return type) and behaviour of the method used to configure the default font family and size for font parsing, and which existing method does it replace?

[F6] When a font setting value contains both an explicit size and the default_family placeholder, which size must be used, the explicit one or the configured default size?

[F7] What must happen to dependent font settings when the default font size or default font family setting is changed: which config method call triggers this, which signal must be emitted, and for which settings?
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

Give one entry for every question id: R2, F1, F2, R3, D1, F3, F4, D2, F6, F7.
