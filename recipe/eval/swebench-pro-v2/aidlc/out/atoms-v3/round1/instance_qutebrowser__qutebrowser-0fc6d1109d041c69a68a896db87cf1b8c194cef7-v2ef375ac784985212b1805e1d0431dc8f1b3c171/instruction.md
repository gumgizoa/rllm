You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title
The `:open` completion offers no suggestions for local filesystem paths

## Description
The `:open` command completes only web oriented categories. Nothing in its completion covers the local filesystem, so a user who wants to open a local page has to type the whole path or the whole `file://` URL by hand, with no suggestions while typing and no way to keep a set of frequently used paths within reach. Because no such category exists, a user also has no way to decide where filesystem suggestions would sit among the categories the completion already shows.

## Requirements
- The `completion.open_categories` setting must accept `filesystem` as one of its values.

- A `completion.favorite_paths` setting must exist and must hold a list of strings.

- When `filesystem` is present in `completion.open_categories`, the URL completion model must expose a category named exactly `Filesystem`, and when it is absent the model must not expose that category.

- The `completion.open_categories` configuration must accept the value `filesystem` within its `valid_values`.

- A `completion.favorite_paths` option must exist as a list of strings.

- The `:open` URL completion model must include a category named exactly `Filesystem` whenever `filesystem` is present in `completion.open_categories`, and must omit that category otherwise.

## New Interfaces
- Path: `qutebrowser/completion/models/filepathcategory.py`

- Name: `filepathcategory`

- Type: file

- Input: NA

- Output: NA

- Description: Module providing a completion category for filesystem paths for the ':open' completion model.

- Path: `qutebrowser/completion/models/filepathcategory.py`

- Name: `filepathcategory.FilePathCategory`

- Type: class

- Input: NA

- Output: NA

- Description: Completion category representing filesystem paths, extending QAbstractListModel.

- Input: N/A

- Output: N/A

- Output: None
</change_description>

<questions>
[F1] What exactly should the default value of `completion.open_categories` be after this change (the full list and its order), and under which conditions, if any, does `filesystem` belong in that default?

[D1] In which file is the `completion.favorite_paths` option declared, and what exact config type identifier should it be declared with?

[F2] What is the default value of the `completion.favorite_paths` option?

[F3] When `filesystem` is enabled in `completion.open_categories` but nothing matches the current input, how should the `Filesystem` category be represented in the URL completion model?

[F4] What effect, if any, should enabling or disabling the `Filesystem` category have on the other categories the `:open` completion model exposes and on their entries?

[F5] When the completion search pattern is empty, what exactly should the `Filesystem` category contain, and what is the exact shape of each row (which columns and what values in each)?

[F6] When the completion search pattern is an absolute directory path ending with a path separator, what exactly should the `Filesystem` category suggest, in what order, and what is the exact form and column content of each suggested row?

[D4] What is the exact name and signature (parameters, types, return) of the `FilePathCategory` method that receives the user's typed text and recomputes the suggested paths?

[D5] What is the exact signature (parameter names, types, defaults and return type) of the `FilePathCategory` method that returns a row's data as required by `QAbstractListModel`, and what does it return for which role?

[D6] What is the exact signature (parameter names, types, defaults and return type) of the `FilePathCategory` method that reports how many rows the category has, as required by `QAbstractListModel`, and what does it return?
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

Give one entry for every question id: F1, D1, F2, F3, F4, F5, F6, D4, D5, D6.
