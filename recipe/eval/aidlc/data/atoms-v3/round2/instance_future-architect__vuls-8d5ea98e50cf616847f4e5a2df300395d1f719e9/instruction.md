You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Feature Request: Add support for ignoring inactive WordPress plugins or themes.

## Description:

When scanning WordPress installations for vulnerabilities, the scanner currently processes every installed plugin and theme regardless of whether it is active or inactive. WordPress sites frequently have many installed-but-unused plugins and themes, and scanning these inactive components results in unnecessary API calls and processing time.

To support skipping inactive components, the WordPress scanning code needs a helper that takes a collection of WordPress packages and produces a new collection that contains only the components that are actually in use, dropping any whose status marks them as inactive.

## Current behavior:

The WordPress scanning code has no way to filter out inactive plugins or themes from a collection of WordPress packages; every package is retained.

## Expected behavior:

There should be a way to take a collection of WordPress packages and obtain a filtered collection that excludes every package whose status is `"inactive"`, while preserving all other packages in their original order.

## Requirements
- Add a helper that filters a collection of WordPress packages, returning a new collection that contains every package except those whose `Status` field equals the string `"inactive"`.

- Packages that are not inactive must be retained in their original relative order.

- When the input contains no non-inactive packages (for example, when every package is inactive), the helper must return a nil value rather than a non-nil empty slice. The idiomatic Go approach of appending each retained package onto a `nil`-initialized result and returning it satisfies this.
</change_description>

<questions>
[D1] What exact name, package location, parameter type and return type should the helper that filters inactive WordPress packages have, and is it meant to be exported or part of any new public interface?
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

Give one entry for every question id: D1.
