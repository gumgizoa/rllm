You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
###Title: Add port scan configuration with scan-technique interpretation.

##Body:
The configuration layer needs a structured way to describe how a host's ports should be scanned, so that more advanced scanning options can later be driven from `config.toml`. This update introduces a per-server port scan configuration type that holds the settings a user supplies.

Users describe scan techniques in the configuration as short string codes. The configuration layer must translate those string codes into a well-defined set of internal scan-technique values so the rest of the system can reason about them consistently. The translation must clearly signal when a code is not one of the supported techniques.

The supported techniques are:
TCP SYN, Connect(), ACK, Window, Maimon scans
TCP Null, FIN, and Xmas scans

The configuration type also needs a cheap way to report whether it carries any settings at all, so that an unconfigured (empty) value can be distinguished from one a user has populated.

Example Configuration:
```
[servers.192-168-0-238.portscan]
scannerBinPath = "/usr/bin/nmap"
hasPrivileged = true
scanTechniques = [...]
sourcePort = "443"
```

## Requirements
- A port scan configuration type must be defined that holds the port scan settings a user supplies, including a scanner binary path, a privilege flag, a list of scan techniques given as string codes, and a source port.

- The conversion of the configured scan-technique string codes into the corresponding internal scan-technique values must preserve the order and count of the input entries, so a single recognized input yields a single-element slice and multiple recognized inputs yield one element per input.

- When the configured scan-technique list is empty, the conversion must return an empty (zero-length) slice rather than a slice containing the not-supported technique value.

- For each configured entry that does not match any supported string code, the conversion must append the not-supported technique value to the result in that entry's position.

- The emptiness check on the port scan configuration must return `true` only when the scanner binary path is empty, the scan-technique list is empty, the source port is empty, and the privilege flag is unset; it must return `false` when any of those fields is set.
</change_description>

<questions>
[D2] What is the exact name of the new port scan configuration type, and in which package and file should it be defined?

[D3] What is the exact name and location (package/file) of the type representing internal scan-technique values, and what are the exact identifiers of its values, including the one for an unrecognized technique and one for each of the eight supported techniques (TCP SYN, Connect(), ACK, Window, Maimon, Null, FIN, Xmas)?

[F1] What exact string code is used in the configuration for each of the eight supported scan techniques (TCP SYN, Connect(), ACK, Window, Maimon, Null, FIN, Xmas)?

[D4] What is the exact name, receiver, signature (parameters and return type), and file location of the method that converts the configured scan-technique string codes into internal scan-technique values?

[F2] How should the conversion compare the configured scan-technique entries against the supported string codes with respect to letter casing?

[D5] What is the exact name, receiver, signature (parameters and return type), and file location of the method that reports whether the port scan configuration carries no settings?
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

Give one entry for every question id: D2, D3, F1, D4, F2, D5.
