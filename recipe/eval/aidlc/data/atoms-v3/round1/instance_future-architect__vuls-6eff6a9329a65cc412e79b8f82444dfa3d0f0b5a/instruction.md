You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title
No canonical OS End-of-Life (EOL) lookup.

## Description
There is no way to ask, for a given operating system family and release, whether that release is still supported. Nothing records when the standard support and the extended support of a release end, or whether its support has ended entirely, so callers cannot tell whether a scanned target has reached its End-of-Life, and cannot distinguish a release that only has extended support left from one that has no extended support at all.

## Requirements
- `EOL` must be a struct with fields `StandardSupportUntil` of type `time.Time`, `ExtendedSupportUntil` of type `time.Time`, and `Ended` of type `bool`.

- All EOL dates set on `StandardSupportUntil`/`ExtendedSupportUntil` must use the time `23:59:59` UTC on the given day.

## New Interfaces
- Name: `EOL`

- Type: struct

- Input: NA

- Output: NA

- Description: Holds the End-of-Life information of an OS release: when its standard support ends, when its extended support ends, and whether its support has ended entirely.

- Input: None

- Output: None

- Description: Models OS End-of-Life information with `StandardSupportUntil` (`time.Time`), `ExtendedSupportUntil` (`time.Time`), and `Ended` (`bool`) fields.
</change_description>

<questions>
[R2] How should the existing logic that extracts a major version from a version string be organized as part of this change, and what must happen to existing code that currently uses its own local helpers for this?

[D1] What is the exact name, signature (parameter names/types and return types), package and file location of the function that looks up the EOL information for a given OS family and release, and what does each return value represent?

[D3] What is the exact name and signature of the method on EOL that reports whether standard support has ended at a given point in time?

[D4] What is the exact name (including its exact spelling) and signature of the method on EOL that reports whether extended support has ended at a given point in time?

[D5] What is the exact name, signature, package and file location of the shared function that extracts the major version from a version string?

[D6] Which OS family name constants are used as the family argument of the EOL lookup: what are their exact identifiers, in which package do they live, must they be exported, and what string values do they have?

[F1] What exactly does the EOL lookup function return when a mapping exists for the given family and release, and what does it return when no mapping exists?

[F2] What are the exact rules by which the standard-support-ended check decides its result, considering the Ended flag, which of the two date fields are set or zero, and how the given time compares to them?

[F3] What are the exact rules, and their order of evaluation, by which the extended-support-ended check decides its result, considering the Ended flag, which of the two date fields are set or zero, and how the given time compares to them?

[F5] For Amazon Linux, how is a release string classified into a specific Amazon Linux generation, and what EOL information (dates set, extended support, ended status) is returned for each generation?

[F6] For Red Hat Enterprise Linux, what part of the release is used as the lookup key, and for each release that should be covered, what EOL information (ended flag, standard and extended support dates) is returned, and which releases must not be found?

[F7] For CentOS, what part of the release is used as the lookup key, and for each version that should be covered, what EOL information (ended flag and support dates) is returned, and which versions must not be found?

[F8] For Oracle Linux, what part of the release is used as the lookup key, and for each release that should be covered, what EOL information (ended flag, standard and extended support dates) is returned, and which releases must not be found?

[F9] For Ubuntu, what part of the release is used as the lookup key, and which exact releases are covered with what EOL information (ended flag, standard and extended support dates), and which releases must not be found?

[F10] For Debian, what part of the release is used as the lookup key, and for each version that should be covered, what EOL information (ended flag and support dates) is returned, and which versions must not be found?

[F11] For Alpine, what part of the release is used as the lookup key, which exact versions are treated as ended, which are found as still supported and with what fields set, and which versions must not be found?

[F12] For FreeBSD, what part of the release is used as the lookup key, and for each version that should be covered, what EOL information (ended flag and support dates) is returned?

[F13] What exactly does the shared major-version function return for a given version string, including how it handles empty input, any epoch prefix, and how the major part is delimited?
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

Give one entry for every question id: R2, D1, D3, D4, D5, D6, F1, F2, F3, F5, F6, F7, F8, F9, F10, F11, F12, F13.
