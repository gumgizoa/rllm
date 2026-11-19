You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title
`:tab-focus` offers no completion for the tabs of the current window

## Description
The `:tab-focus` command switches to a tab by index or by one of the keywords `last`, `stack-next` and `stack-prev`. The command has no completion, so in a window with many tabs there is no list of the valid targets and no indication of what each keyword does, and the target has to be typed from memory.

Completion models already exist for `:buffer` and `:other_buffer`, but they list the tabs of every open window, so neither of them fits a command that acts on the current window only.

## Requirements
- The new completion function must return a completion model for selecting valid `:tab-focus` targets, including open tabs from the current window and the special keywords `last`, `stack-next`, and `stack-prev`.

- Tab completion entries returned by the new completion function must include only tabs from the current window context (`info.win_id`); tabs from other windows must not appear in the model.
</change_description>

<questions>
[D1] What is the exact name, module file location, and signature (parameters and return type) of the new completion function that provides the `:tab-focus` completion model?

[F1] Under what category label should the tab entries of the current window be grouped in the new `:tab-focus` completion model, and how is that label derived?

[F2] What exactly should each column of a tab entry in the `:tab-focus` completion model contain, including the exact format of the index shown in the first column?

[R3] How should the keywords `last`, `stack-next` and `stack-prev` be organized in the `:tab-focus` completion model, i.e. what is the exact name of the category that holds them?

[F3] What exact description text should be shown alongside each of the keywords `last`, `stack-next` and `stack-prev` in the `:tab-focus` completion model?

[F4] How many values should each keyword row in the `:tab-focus` completion model provide, what value should its remaining (third) column read as, and how must the row data be passed to the list category class to get that result?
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

Give one entry for every question id: D1, F1, F2, R3, F3, F4.
