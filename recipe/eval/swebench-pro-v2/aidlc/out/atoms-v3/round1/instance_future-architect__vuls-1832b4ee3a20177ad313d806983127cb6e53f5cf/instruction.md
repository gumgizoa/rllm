You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: macOS hosts are not supported by Vuls scanning and vulnerability detection


## Description
Vuls currently supports vulnerability scanning on Linux, FreeBSD, and Windows, but it does not treat macOS as a supported platform. When run against an Apple host, the scanner fails to recognize the operating system, does not capture OS family and release information, does not collect installed application metadata, and cannot provide the Apple-specific platform and application identifiers needed for vulnerability matching.

## Requirements
- The metadata output supplied to the installed-application parser must be read as a sequence of records separated by blank lines.

- When the application's version or bundle identifier could not be read for an application, the corresponding package field must be empty rather than carrying the unread-value text.

- Parsing of `ifconfig` output must be available on the shared base scanner type under the name `parseIfconfig`, and must no longer be defined on the FreeBSD scanner, which must reuse that shared behavior while preserving its existing behavior.

- Existing Linux, Windows and FreeBSD behavior must be preserved, except for FreeBSD reusing the shared `parseIfconfig` behavior.

- Add a macOS detector that runs `sw_vers`, parses `ProductName` and `ProductVersion`, maps recognized product names to the Apple family constants, and returns the product version as the release.

- An unrecognised line tag (anything other than the five record tags) or a line that lacks a separator must produce an error return.

- Move `parseIfconfig` into the shared base scanner type.

- Update FreeBSD to use the shared `parseIfconfig` behavior while preserving existing FreeBSD behavior.

- Preserve existing Linux, Windows, and FreeBSD behavior, except for FreeBSD reusing the shared `parseIfconfig` implementation.

## New Interfaces
No new interfaces are introduced.

No new interfaces are introduced
</change_description>

<questions>
[F1] How must the end-of-life lookup in the config package handle each of the Apple OS families? For each family, which release versions must it recognize, and what found/support status must it report for them?

[F2] When the config end-of-life lookup receives an Apple release string with extra version components, which part of the version string is used to match an EOL entry for each Apple family?

[F4] Under what exact conditions must the function that parses `sw_vers` output return an error, with respect to the ProductName and ProductVersion values?

[D3] In the scanner package, what is the exact name and export style of the concrete type that implements the dedicated macOS scanner, and what information does it hold?

[D4] On the macOS scanner type, what is the exact method name and full signature (parameters and return types) of the method that converts the collected installed-application metadata output into package entries?

[F6] How must the installed-application parser handle the last record when the input ends without a trailing blank line after it?

[F7] What lines does each record in the installed-application metadata output contain? Give the exact tag of each line, the order of the lines, and what each value represents.

[F8] How must each line in an installed-application record be split into its tag and its value, including when the value itself contains the separator character?

[F9] What whitespace normalization must be applied to the values parsed from installed-application record lines?

[F10] When a field of an application could not be read, what exact text does that line's value contain? How must the installed-application parser recognize this, and how must it treat that field?

[F12] How is the package name of an installed application determined? Which sources are used, in what order of fallback, and how is the name derived when none of the name fields are available?

[F15] What constraints apply to the installed-application parser regarding logging and the use of scanner base fields or state? On what kind of receiver instance must it be callable?

[F16] Which command's output does the shared `parseIfconfig` parse, and exactly which kinds of IP addresses must it return?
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

Give one entry for every question id: F1, F2, F4, D3, D4, F6, F7, F8, F9, F10, F12, F15, F16.
