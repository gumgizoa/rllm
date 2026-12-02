You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Lack of utility functions for extracting system metadata


## Description
Teleport has no reusable way to obtain the identifying metadata a Linux host publishes about itself. The device identifiers exposed under the DMI directory are not read at all, and the distribution fields exposed in the operating system release file are only read ad hoc by the one caller that needs them, so neither is available as a structured value that other code can consume.

Nothing carries either set of values in a defined shape. Internal features that depend on system metadata, such as device verification for trust and provisioning, have nothing to build on.

## Requirements
- `DMIInfoFromSysfs()` should delegate to the filesystem-based DMI reading function using a filesystem rooted at `/sys/class/dmi/id`.

- `ParseOSRelease()` should open `/etc/os-release`, read its contents, and return a populated OS release structure and any error encountered.

## New Interfaces
- Name: `DMIInfoFromSysfs`

- Type: function

- Input: NA

- Output: a pointer to the DMI information structure, and an error

- Description: Reads DMI info from /sys/class/dmi/id/.

- Name: `ParseOSRelease`

- Type: function

- Input: NA

- Output: a pointer to the OS release structure, and an error

- Description: Reads the /etc/os-release contents.

- Input: None

- Output: None
</change_description>

<questions>
[D3] What is the exact name, source file location, parameter (name and type), and return types of the filesystem-based DMI reading function that DMIInfoFromSysfs delegates to?

[D6] What lower-level OS release parsing function should exist alongside ParseOSRelease to parse the release contents? Give its exact name, source file location, parameter (name and type), and return types.

[F2] How should the filesystem-based DMI reading function interpret the filesystem it is given? What does it return: which fields of the DMI information structure get populated, from which entries, and how are the raw entry contents transformed before they are stored?

[F3] Which mechanism must the filesystem-based DMI reading function use to obtain the contents of each entry from the provided filesystem? Which alternative way of reading must be avoided, and why?

[F4] What should the filesystem-based DMI reading function and DMIInfoFromSysfs return when one or more DMI entries cannot be read? Cover what is returned as the structure value (including whether it can be nil), what happens to readable versus unreadable fields, and how the individual read failures are reported in the returned error.

[F6] Which keys in an /etc/os-release-formatted stream does the OS release parsing function recognize, and which field of the OS release structure does each key populate?

[F7] How should the OS release parser normalize each parsed value with respect to quoting before storing it?

[F8] What value should an OS release structure field have when its corresponding key does not appear in the parsed stream?

[F9] How should the OS release parser behave when it encounters a line that is not in the expected assignment format? Does it affect the returned error, and does parsing of the remaining lines continue?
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

Give one entry for every question id: D3, D6, F2, F3, F4, F6, F7, F8, F9.
