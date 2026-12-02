You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Tittle 
Distinguish New, Changed, and Resolved Vulnerabilities in Diff Reports

## Description
When comparing current vulnerability scan results with previous results, diff reports do not clearly distinguish newly detected or changed vulnerabilities from vulnerabilities that have been resolved. This makes it difficult to understand whether the security posture is improving or degrading. Users need diff output that identifies newly detected or changed CVEs with a `+` marker and resolved CVEs with a `-` marker, with options to show only new or changed vulnerabilities, only resolved vulnerabilities, or both.

## Requirements
- Diff reporting must support separately including newly detected or changed vulnerabilities, resolved vulnerabilities, or both.

- CVEs that are present only in the current scan result must be treated as newly detected and marked with the plus (newly detected or changed) status.

- CVEs that are present in both current and previous scan results but have updated vulnerability information must be treated as changed and marked with the plus (newly detected or changed) status.

- CVEs that are present only in the previous scan result must be treated as resolved and marked with the minus (resolved) status.

- Unchanged CVEs must be excluded from diff results.

- When only plus diff is requested, the result must include only newly detected or changed CVEs marked with the plus status.

- When only minus diff is requested, the result must include only resolved CVEs marked with the minus status.

- When both plus and minus diff are requested, the result must include newly detected or changed CVEs marked with the plus status and resolved CVEs marked with the minus status in the same result set.

- The `report` package must end up with exactly one diff comparison entry point: it accepts current scan results, previous scan results, a plus-enable boolean, and a minus-enable boolean, and returns the filtered `models.ScanResults` directly with no error return.

- The pre-existing two-parameter diff comparison that returns an error must be reshaped in place into that four-parameter form. It must not be preserved, wrapped, shimmed, or delegated to alongside a new comparator: no two-parameter diff comparison may remain in the `report` package once the change is complete.

- For each diffed `ScanResult`, the resulting `Packages` map must contain entries only for packages referenced by retained CVEs. Packages for plus-status CVEs must come from the current scan result, and packages for minus-status CVEs must come from the previous scan result.

- Existing full diff behavior must continue to include both plus and minus changes, while separate plus-only and minus-only options must allow users to limit the diff output to one change type.
</change_description>

<questions>
[D1] What new type, if any, should represent a CVE's diff marker (newly detected/changed vs. resolved) in diff output? Give its exact name, its underlying type, the file it should be declared in, and the exact value used for each status.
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

Give one entry for every question id: D1.
