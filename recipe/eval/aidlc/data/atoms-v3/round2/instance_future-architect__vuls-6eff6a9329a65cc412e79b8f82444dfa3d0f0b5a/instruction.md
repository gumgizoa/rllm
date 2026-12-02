You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title
No canonical OS End-of-Life (EOL) lookup, and major version parsing is duplicated across packages.

## Description
There is no way to ask, for a given operating system family and release, whether that release is still supported. Nothing records when the standard support and the extended support of a release end, or whether its support has ended entirely, so callers cannot tell whether a scanned target has reached its End-of-Life, and cannot distinguish a release that only has extended support left from one that has no extended support at all. In addition, the helper that extracts the major version from a version string is unexported and lives in a single package, so other packages cannot reuse it and carry their own copies of the same logic.

## Requirements
- When the new EOL lookup function in package `config` is called with an OS family and a release that have a known mapping, it must return that release's EOL information together with `true`.

- When the lookup function is called with a family and release that have no known mapping, it must return a zero `EOL` value together with `false`.

- The family passed to the lookup function must be the OS family name already used by package `config` (the values of its exported family constants, such as `RedHat` or `Ubuntu`).

- When the standard-support check method is called with a point in time on the value the lookup function returns, it must report `true` when the release's support has ended entirely, when the release only has extended support left (its standard support is already over), or when the given time is after the end of its standard support; otherwise it must report `false`.

- When the extended-support check method is called with a point in time on the value the lookup function returns, it must report `true` when the release's support has ended entirely, when the given time is after the end of its extended support, or, for a release that has no extended support, when the given time is after the end of its standard support.

- When the extended-support check method is called on a release that records no end date for standard support and none for extended support, and whose support has not ended entirely, it must report `false`.

- When the exported `Major` function of package `util` is called with an empty string, it must return the empty string.

- When `Major` is called with a version string, it must return the portion that precedes the first dot, after discarding an optional epoch prefix that ends with a colon.

- The lookup function must return the `EOL` information for the given OS family and release together with a boolean indicating whether a mapping was found; when no mapping exists for the family/release it must report not found and return a zero-value `EOL`.

- `EOL` must be a struct with fields `StandardSupportUntil` of type `time.Time`, `ExtendedSupportUntil` of type `time.Time`, and `Ended` of type `bool`, plus a method checking whether standard support has ended and a method checking whether extended support has ended.

- The standard-support check, given a time `now`, must return `true` when `Ended` is true, or when `ExtendedSupportUntil` is set but `StandardSupportUntil` is zero (meaning the distro has moved past standard into extended-only support), or when `StandardSupportUntil` is set and `now` is after it; otherwise it must return `false`.

- The extended-support check, given a time `now`, must return `true` when `Ended` is true. When both `StandardSupportUntil` and `ExtendedSupportUntil` are zero, it must return `false`. Otherwise it must return `true` when `ExtendedSupportUntil` is set and `now` is after it, or when only `StandardSupportUntil` is set (no extended support exists) and `now` is after it.

- The OS family name constants used to address the mapping (such as `Amazon`, `RedHat`, `CentOS`, `Oracle`, `Ubuntu`, `Debian`, `Alpine`, `FreeBSD`) must be available as exported identifiers in package `config`, keeping their existing string values (for example `RedHat` is `"redhat"`, `Ubuntu` is `"ubuntu"`, `Alpine` is `"alpine"`).

- All EOL dates set on `StandardSupportUntil`/`ExtendedSupportUntil` must use the time `23:59:59` UTC on the given day.

- An exported `Major(version string) string` function must be added in `util/util.go` that returns the major version of a version string: an empty input returns the empty string, an optional epoch prefix before a `:` is stripped, and the result is the portion preceding the first `.` (for example `"4.1"` and `"0:4.1"` both yield `"4"`). Existing callers that previously used package-local major-version helpers must be updated to use this shared function.

## New Interfaces
- Name: `EOL`

- Type: struct

- Input: NA

- Output: NA

- Description: Holds the End-of-Life information of an OS release: when its standard support ends, when its extended support ends, and whether its support has ended entirely.

- Path: `util/util.go`

- Name: `Major`

- Type: function

- Input: `version string`

- Output: `string`

- Description: Returns the major version component of a version string, stripping an optional epoch prefix before a colon and truncating at the first dot.

- Input: None

- Output: None

- Description: Models OS End-of-Life information with `StandardSupportUntil` (`time.Time`), `ExtendedSupportUntil` (`time.Time`), and `Ended` (`bool`) fields.

- Description: Reports whether standard support has ended at the given time, accounting for the `Ended` flag and extended-only distros.

- Description: Reports whether extended support has ended at the given time, returning false when no support dates are set.
</change_description>

<questions>
[D1] What is the exact name, signature (parameter names/types and return types), package and file location of the function that looks up the EOL information for a given OS family and release, and what does each return value represent?

[D3] What is the exact name and signature of the method on EOL that reports whether standard support has ended at a given point in time?

[D4] What is the exact name (including its exact spelling) and signature of the method on EOL that reports whether extended support has ended at a given point in time?

[F5] For Amazon Linux, how is a release string classified into a specific Amazon Linux generation, and what EOL information (dates set, extended support, ended status) is returned for each generation?

[F6] For Red Hat Enterprise Linux, what part of the release is used as the lookup key, and for each release that should be covered, what EOL information (ended flag, standard and extended support dates) is returned, and which releases must not be found?

[F7] For CentOS, what part of the release is used as the lookup key, and for each version that should be covered, what EOL information (ended flag and support dates) is returned, and which versions must not be found?

[F8] For Oracle Linux, what part of the release is used as the lookup key, and for each release that should be covered, what EOL information (ended flag, standard and extended support dates) is returned, and which releases must not be found?

[F9] For Ubuntu, what part of the release is used as the lookup key, and which exact releases are covered with what EOL information (ended flag, standard and extended support dates), and which releases must not be found?

[F10] For Debian, what part of the release is used as the lookup key, and for each version that should be covered, what EOL information (ended flag and support dates) is returned, and which versions must not be found?

[F11] For Alpine, what part of the release is used as the lookup key, which exact versions are treated as ended, which are found as still supported and with what fields set, and which versions must not be found?

[F12] For FreeBSD, what part of the release is used as the lookup key, and for each version that should be covered, what EOL information (ended flag and support dates) is returned?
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

Give one entry for every question id: D1, D3, D4, F5, F6, F7, F8, F9, F10, F11, F12.
