You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Reachable ports are not reported for affected processes

## Description
Currently, affected processes can show listening ports without indicating which addresses are actually reachable from a scan, making it harder to assess whether a vulnerable package is exposed through an accessible network service.

## Requirements
- When a process exposes several ports, all of them should be retained.

- The scanner should make available an operation which gathers the listening destinations across all packages and returns them as a list of plain `address:port` texts.

- Given that list of reachable `address:port` texts, the scanner should make available an operation which records on each listening endpoint the addresses on which that port was confirmed reachable.

- The scanner should make available an operation which turns one `address:port` text into a structured listening endpoint.

## New Interfaces
- Description: Checks whether any of the package's affected processes has a listening port confirmed reachable by the port scan.
</change_description>

<questions>
[D1] What is the exact name of the type that represents a structured listening endpoint, and in which package and file does it live? What are the exact names of its fields, including the field that holds the IPs on which the port was confirmed reachable?

[D2] How should the existing field on an affected process that holds its listening ports be named and typed, given the new structured listening endpoint?

[D3] What is the exact name of the operation that gathers listening destinations across all packages? On what is it defined (free function or method, and on which receiver), and what exactly does it return?

[D4] What is the exact name of the operation that records reachable addresses on each listening endpoint? On what is it defined (free function or method, and on which receiver), and what parameter does it take?

[D5] What is the exact name of the operation that turns one `address:port` text into a structured listening endpoint? On what is it defined (free function or method, and on which receiver), and what is its return type?

[D6] For the new check of whether any of a package's affected processes has a listening port confirmed reachable by the port scan, what are the exact method name, receiver type, file location, parameters and return type?

[F1] When the destination-gathering operation builds `address:port` texts from listening endpoints, what special handling applies to any particular address value, and what is that value converted into?

[F2] What should the destination-gathering operation do when the same `address:port` text comes up more than once across packages or processes?

[F3] What exactly should the destination-gathering operation return when there are no listening endpoints at all?

[F4] How does the operation that records reachable addresses decide that a listening endpoint matches a reachable entry? What comparison mechanism does it use, and what kind of I/O, if any, does it perform?

[F5] In the recording operation, which reachable entries are recorded for a listening endpoint that is not bound to one specific address, and what is the matching criterion?

[F6] In the recording operation, which reachable entries are recorded for a listening endpoint bound to a specific address, and what is the matching criterion?

[F7] In the recording operation, what exact value should a listening endpoint's reachable-addresses field get when none of the reachable entries match it?

[F8] How should the recording operation treat packages or affected processes that have no listening endpoints?

[F9] How exactly should the parse operation split an `address:port` text into address and port, and how are IPv6 addresses represented in the resulting address?

[F10] How should the parse operation handle a wildcard or any-address host part, and what is the state of the reachable-addresses field on the endpoint it returns?

[F11] What should the parse operation return for an empty input text?

[F12] What is the exact rule for when the package-level reachability check returns true or false? Which collection on the package does it inspect, and what condition on each listening endpoint does it test?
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

Give one entry for every question id: D1, D2, D3, D4, D5, D6, F1, F2, F3, F4, F5, F6, F7, F8, F9, F10, F11, F12.
