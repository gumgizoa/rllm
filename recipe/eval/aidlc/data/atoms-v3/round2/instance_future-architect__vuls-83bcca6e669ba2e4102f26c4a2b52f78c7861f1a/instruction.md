You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Reachable ports are not reported for affected processes

## Description
Currently, affected processes can show listening ports without indicating which addresses are actually reachable from a scan, making it harder to assess whether a vulnerable package is exposed through an accessible network service.

## Requirements
- A listening endpoint should be described by `ListenPort`, carrying the values `Address`, `Port`, and `PortScanSuccessOn`, where `PortScanSuccessOn` holds the IPs on which that port was confirmed reachable.

- When a process exposes several ports, all of them should be retained, so the existing `AffectedProcess.ListenPorts` field holds them as a collection of `ListenPort` entries.

- The scanner should gather the listening destinations across all packages and return them as a list of plain `address:port` texts, with an `Address` of `"*"` expanded into the server's IPv4 addresses, and duplicates removed.

- Given that list of reachable `address:port` texts, the scanner should record on each `ListenPort` the addresses on which that port was confirmed reachable, matching by plain text comparison with no network access: a `ListenPort` whose `Address` is `"*"` takes every reachable IP whose `Port` matches, a `ListenPort` with a specific address takes only the exact `Address` and `Port` match, and any package or process without listening endpoints is left untouched.

- The scanner should be able to turn one `address:port` text into a `ListenPort` where `Port` is the part after the final colon and `Address` the rest, preserving IPv6 brackets such as `[::1]`, keeping `"*"` as the `Address`, leaving `PortScanSuccessOn` unset, and yielding an empty `Address` and `Port` for empty input.

## New Interfaces
- Path: `/app/models/packages.go`
- Name: `models.ListenPort`
- Type: class
- Input: N/A
- Output: N/A
- Description: Represents a structured endpoint with address, port, and successful port scan results.

- Path: `/app/models/packages.go`
- Name: `models.Package.HasPortScanSuccessOn`
- Type: method
- Input: none
- Output: bool
- Description: Checks if any ListenPort in the package's AffectedProcs has a non-empty PortScanSuccessOn slice.
</change_description>

<questions>
[D3] What is the exact name of the operation that gathers listening destinations across all packages? On what is it defined (free function or method, and on which receiver), and what exactly does it return?

[D4] What is the exact name of the operation that records reachable addresses on each listening endpoint? On what is it defined (free function or method, and on which receiver), and what parameter does it take?

[D5] What is the exact name of the operation that turns one `address:port` text into a structured listening endpoint? On what is it defined (free function or method, and on which receiver), and what is its return type?

[F3] What exactly should the destination-gathering operation return when there are no listening endpoints at all?

[F7] In the recording operation, what exact value should a listening endpoint's reachable-addresses field get when none of the reachable entries match it?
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

Give one entry for every question id: D3, D4, D5, F3, F7.
