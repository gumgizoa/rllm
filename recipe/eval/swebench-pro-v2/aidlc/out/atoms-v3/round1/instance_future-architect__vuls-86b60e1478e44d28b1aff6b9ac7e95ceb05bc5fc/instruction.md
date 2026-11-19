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
Enumeration should accept IPv4/IPv6 CIDR notation and deterministically enumerate discrete targets from the range, while a list of ignore values should remove listed IPs or CIDR subranges from that set. Invalid ignore entries should cause a clear validation error.

**Steps to Reproduce:**

- Enumerate from a CIDR with optional ignore entries and observe that the range is not expanded and exclusions are not applied.

- Repeat with an IPv6 CIDR and observe missing or incorrect enumeration.

## New Interfaces

No new interfaces are introduced.
</change_description>

<questions>
[D1] What are the exact names and Go signatures of the new helper functions for this feature: the one that detects whether a host string is in CIDR notation, the one that expands a single host value into a list of targets, and the one that produces the final target list from a host plus a list of ignore values?

[D2] In which package and file should the new CIDR-detection, enumeration and ignore-filtering helpers live, should they be exported or unexported, and from which part of the code (which loader or component) should the enumeration logic be invoked?

[F1] What exact rule should the CIDR-detection helper use to decide whether a host string counts as CIDR notation? How should it treat strings that contain a prefix separator but are not valid address/prefix values?

[F2] When the single-host enumeration helper receives a value that is not a CIDR (a plain IP address, a hostname, or some other non-IP string), what exactly should it return?

[F3] Under which conditions on the host value should the single-host enumeration helper and the host+ignores helper return an error rather than a list of targets?

[F4] How exactly should the final target list be computed from the host value and the list of ignore values? Does the same computation apply regardless of whether the host is a plain address, a hostname, or a CIDR?

[F5] What exactly should the host+ignores helper return, both the value and the error, when no addresses remain after applying the ignore values?

[F6] How should ignore entries be validated? Under what condition should an ignore entry cause an error, and what should the error message say, including which configuration setting it refers to?

[F7] Which addresses should IPv4 CIDR enumeration produce for a given prefix length? Please state the exact expected outputs for the narrowest prefix lengths and for wider ones, with concrete input/output examples.

[F8] Which addresses should IPv6 CIDR enumeration produce for a given block, including the narrowest prefix lengths? In what textual format should the resulting addresses be returned? Please give concrete input/output examples.

[F9] How should enumeration behave for IPv6 CIDR blocks that cover a very large number of addresses? Which prefix lengths are considered acceptable, and what result is expected otherwise?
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

Give one entry for every question id: D1, D2, F1, F2, F3, F4, F5, F6, F7, F8, F9.
