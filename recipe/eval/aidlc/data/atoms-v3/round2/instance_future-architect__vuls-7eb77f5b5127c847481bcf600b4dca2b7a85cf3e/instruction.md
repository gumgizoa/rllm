You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
###Title: Add port scan configuration with scan-technique interpretation.

##Body:
The configuration layer needs a structured way to describe how a host's ports should be scanned, so that more advanced scanning options can later be driven from `config.toml`. This update introduces a per-server port scan configuration type that holds the settings a user supplies.

Users describe scan techniques in the configuration as short string codes (for example `"sS"` for a TCP SYN scan or `"sT"` for a TCP Connect scan). The configuration layer must translate those string codes into a well-defined set of internal scan-technique values so the rest of the system can reason about them consistently. The translation must be tolerant of letter casing and must clearly signal when a code is not one of the supported techniques.

The supported techniques and their string codes are:
TCP SYN, Connect(), ACK, Window, Maimon scans (`sS`, `sT`, `sA`, `sW`, `sM`)
TCP Null, FIN, and Xmas scans (`sN`, `sF`, `sX`)

The configuration type also needs a cheap way to report whether it carries any settings at all, so that an unconfigured (empty) value can be distinguished from one a user has populated.

Example Configuration:
```
[servers.192-168-0-238.portscan]
scannerBinPath = "/usr/bin/nmap"
hasPrivileged = true
scanTechniques = ["sS"]
sourcePort = "443"
```

## Requirements
- A `PortScanConf` configuration type must be defined that holds the port scan settings a user supplies, including a scanner binary path, a privilege flag, a list of scan techniques given as string codes, and a source port.

- Each supported scan technique must be associated with its string code so configuration input maps consistently to internal scan types: TCP SYN to `"sS"`, TCP Connect to `"sT"`, TCP ACK to `"sA"`, TCP Window to `"sW"`, TCP Maimon to `"sM"`, TCP Null to `"sN"`, TCP FIN to `"sF"`, TCP Xmas to `"sX"`.

- `PortScanConf.GetScanTechniques` must convert the configured scan-technique string codes into the corresponding scan-technique values. The match against the string codes must be case-insensitive, and the result must preserve the order and count of the input entries, so a single recognized input yields a single-element slice and multiple recognized inputs yield one element per input.

- When the configured scan-technique list is empty, `PortScanConf.GetScanTechniques` must return an empty (zero-length) slice rather than a slice containing the value representing an unsupported technique.

- For each configured entry that does not match any supported string code, `PortScanConf.GetScanTechniques` must append the value representing an unsupported technique to the result in that entry's position.

- `PortScanConf.IsZero` must return `true` only when the scanner binary path is empty, the scan-technique list is empty, the source port is empty, and the privilege flag is unset; it must return `false` when any of those fields is set.

## New Interfaces
- Path: `config/portscan.go`
- Name: `config.PortScanConf`
- Type: struct
- Input: N/A
- Output: N/A
- Description: Configuration structure for port scanning, holding the scanner binary path, privilege flag, scan-technique string codes, and source port.

- Path: `config/portscan.go`
- Name: `config.PortScanConf.GetScanTechniques`
- Type: method
- Input: none
- Output: a slice of scan-technique values
- Description: Maps each configured scan-technique string code case-insensitively to its scan-technique value, returning the unsupported-technique value for unrecognized codes and an empty slice when none are configured.

- Path: `config/portscan.go`
- Name: `config.PortScanConf.IsZero`
- Type: method
- Input: none
- Output: bool
- Description: Reports whether the port scan configuration is effectively empty, i.e. scanner path, techniques, source port, and privilege flag are all unset.
</change_description>

<questions>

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

Give one entry for every question id: .
