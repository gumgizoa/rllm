You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
**Title:** Server host enumeration lacks CIDR expansion and IP exclusion support

**Description:**
The target-enumeration logic accepts only single IP addresses or hostnames and does not support CIDR notation or excluding specific addresses or subranges. As a result, ranges are not expanded into individual targets, and exclusions cannot be applied or validated.

**Current Behavior:**
Providing a CIDR is treated as a literal value rather than expanded into addresses. Ignore values cannot be used to exclude specific IPs or subranges, and invalid ignore entries are not validated.

**Expected Behavior:**
Enumeration should accept IPv4/IPv6 CIDR notation and deterministically enumerate discrete targets from the range, while a list of ignore values should remove listed IPs or CIDR subranges from that set. Non-IP host strings should be treated as a single literal target. Invalid ignore entries should cause a clear validation error, and excessively broad IPv6 masks that cannot be safely enumerated should also error.

**Steps to Reproduce:**

- Enumerate from a CIDR (e.g., `192.168.1.1/30`) with optional ignore entries (e.g., `192.168.1.1` or `192.168.1.1/30`) and observe that the range is not expanded and exclusions are not applied.

- Repeat with a non-IP host string (e.g., `ssh/host`) and observe inconsistent treatment as a single literal target.

- Repeat with an IPv6 CIDR (e.g., `2001:4860:4860::8888/126`) and with a broader mask (e.g., `/32`), and observe missing or incorrect enumeration and lack of validation errors.

## Requirements
- A helper must determine whether a host string is CIDR notation: it must be treated as CIDR only when the input is a valid IP/prefix CIDR; any string containing `/` whose prefix is not a valid IP must be treated as non-CIDR.

- The host-enumeration helper must return a single-element slice containing the input when the host is a plain address or a non-IP hostname; for a valid CIDR it must return the addresses of the network according to the IPv4 and IPv6 enumeration rules below; it must return an error for an invalid CIDR or for a mask too broad to enumerate.

- The filtering helper, given a host and a list of ignore values, must return the addresses produced by enumerating the host after removing every address produced by enumerating each ignore value, regardless of whether the host is a plain address, a non-IP hostname, or a CIDR.

- The filtering helper must also return an error when the host is an invalid CIDR or when its mask is too broad to enumerate.

- A non-IP value such as `ssh/host` must be treated as a single literal target.

- IPv4 CIDR enumeration must follow standard usable-host semantics: a /32 yields the single given address (`192.168.1.1/32` enumerates to `192.168.1.1`); a /31 yields both addresses of the point-to-point pair (`192.168.1.1/31` enumerates to `192.168.1.0` and `192.168.1.1`); a /30 or wider mask must exclude the network address and the broadcast address (`192.168.1.1/30` enumerates to `192.168.1.1` and `192.168.1.2`).

- IPv6 CIDR enumeration must return every address in the block: `2001:4860:4860::8888/126` enumerates to the four consecutive addresses `2001:4860:4860::8888`, `2001:4860:4860::8889`, `2001:4860:4860::888a`, `2001:4860:4860::888b`; /127 yields two addresses; /128 yields the single given address. An IPv6 mask too broad to enumerate safely, such as `2001:4860:4860::8888/32`, must return an error.

- The CIDR-detection, host-enumeration, and filtering helpers must be defined as package-private (lowercase) functions inside the same Go package that owns the existing TOML-based configuration loader (the `config` package that defines `TOMLLoader` in `config/tomlloader.go`), so that other code in that package can call them without a cross-package qualifier. Adding them to any other package (for example `scanner`, `subcmds`, or a new sibling package) is not acceptable, because the enumeration logic is invoked from the TOML loader and consumed via unqualified references from other code that lives in the same package.

## New Interfaces

No new interfaces are introduced.
</change_description>

<questions>
[D1] What are the exact names and Go signatures of the new helper functions for this feature: the one that detects whether a host string is in CIDR notation, the one that expands a single host value into a list of targets, and the one that produces the final target list from a host plus a list of ignore values?

[F5] What exactly should the host+ignores helper return, both the value and the error, when no addresses remain after applying the ignore values?

[F6] How should ignore entries be validated? Under what condition should an ignore entry cause an error, and what should the error message say, including which configuration setting it refers to?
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

Give one entry for every question id: D1, F5, F6.
