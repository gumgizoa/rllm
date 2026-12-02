You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Lack of utility functions for extracting system metadata


## Description
Teleport has no reusable way to obtain the identifying metadata a Linux host publishes about itself. The device identifiers exposed under the DMI directory are not read at all, and the distribution fields exposed in the operating system release file are only read ad hoc by the one caller that needs them, so neither is available as a structured value that other code can consume.

Nothing carries either set of values in a defined shape, and nothing defines what happens when only part of the data can be read, so a caller that can reach some of the values but not others has no way to obtain the readable ones and learn which ones failed. Internal features that depend on system metadata, such as device verification for trust and provisioning, have nothing to build on.

## Requirements
- A `DMIInfo` structure must be available in the `linux` package, carrying the device's product name, product serial, board serial and chassis asset tag as separate string fields named `ProductName`, `ProductSerial`, `BoardSerial` and `ChassisAssetTag`.

- When the filesystem-based DMI reading function is given a filesystem rooted at the device's DMI directory, it must return a `*DMIInfo` whose four fields carry the contents of the corresponding DMI entries with any surrounding whitespace removed.

- When one or more entries cannot be read, the filesystem-based DMI reading function must still return a non-nil `*DMIInfo` carrying the values it could read, must leave the fields of the unreadable entries empty, and must report every read failure through the returned error, preserving the text of the underlying failures.

- An `OSRelease` structure must be available in the `linux` package, carrying the pretty name, name, version identifier, version and identifier of the distribution as separate string fields named `PrettyName`, `Name`, `VersionID`, `Version` and `ID`.

- When the stream-based OS release parsing function is given a stream in the operating system release format, it must return a `*OSRelease` populated from the `PRETTY_NAME`, `NAME`, `VERSION_ID`, `VERSION` and `ID` assignments it finds, with any surrounding single or double quotes removed from each value, and must leave a field empty when its key is absent from the stream.

- When the stream-based OS release parsing function encounters a line that does not have the `key=value` form, it must skip that line and continue parsing the rest of the stream without returning an error.

- `DMIInfo` should be a struct in `lib/linux/dmi_sysfs.go` with fields `ProductName`, `ProductSerial`, `BoardSerial`, and `ChassisAssetTag`.

- `DMIInfoFromSysfs()` should delegate to the filesystem-based DMI reading function using a filesystem rooted at `/sys/class/dmi/id`.

- When called, the filesystem-based DMI reading function should read DMI data from the given filesystem, returning a `*DMIInfo` populated with available values and aggregating any read errors.

- `OSRelease` should be a struct in `lib/linux/os_release.go` with fields `PrettyName`, `Name`, `VersionID`, `Version`, and `ID`.

- `ParseOSRelease()` should open `/etc/os-release`, read its contents, and return a populated `*OSRelease` and any error encountered.

- The stream-based OS release parsing function should parse a `/etc/os-release`-formatted input stream, returning a `*OSRelease` populated from recognized keys and ignoring malformed lines.

- When the stream-based OS release parsing function encounters lines that do not conform to the `key=value` format, it should skip them and continue processing without returning an error.

## New Interfaces
- Path: `lib/linux/dmi_sysfs.go`

- Name: `lib/linux/dmi_sysfs.go`

- Type: file

- Input: NA

- Output: NA

- Description: New file containing DMI information reading functionality from sysfs.

- Path: `lib/linux/dmi_sysfs.go`

- Name: `DMIInfo`

- Type: struct

- Input: NA

- Output: NA

- Description: Holds information acquired from the device's DMI including ProductName, ProductSerial, BoardSerial, and ChassisAssetTag.

- Path: `lib/linux/dmi_sysfs.go`

- Name: `DMIInfoFromSysfs`

- Type: function

- Input: NA

- Output: `*DMIInfo, error`

- Description: Reads DMI info from /sys/class/dmi/id/. Always returns a non-nil DMIInfo, even if it errors.

- Path: `lib/linux/os_release.go`

- Name: `lib/linux/os_release.go`

- Type: file

- Input: NA

- Output: NA

- Description: New file containing OS release information parsing functionality.

- Path: `lib/linux/os_release.go`

- Name: `OSRelease`

- Type: struct

- Input: NA

- Output: NA

- Description: Represents the information contained in the /etc/os-release file with fields PrettyName, Name, VersionID, Version, and ID.

- Path: `lib/linux/os_release.go`

- Name: `ParseOSRelease`

- Type: function

- Input: NA

- Output: `*OSRelease, error`

- Description: Reads the /etc/os-release contents.

- Input: None

- Output: None

- Output: *DMIInfo, error

- Output: *OSRelease, error
</change_description>

<questions>
[D3] What is the exact name, source file location, parameter (name and type), and return types of the filesystem-based DMI reading function that DMIInfoFromSysfs delegates to?

[D6] What lower-level OS release parsing function should exist alongside ParseOSRelease to parse the release contents? Give its exact name, source file location, parameter (name and type), and return types.

[F3] Which mechanism must the filesystem-based DMI reading function use to obtain the contents of each entry from the provided filesystem? Which alternative way of reading must be avoided, and why?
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

Give one entry for every question id: D3, D6, F3.
