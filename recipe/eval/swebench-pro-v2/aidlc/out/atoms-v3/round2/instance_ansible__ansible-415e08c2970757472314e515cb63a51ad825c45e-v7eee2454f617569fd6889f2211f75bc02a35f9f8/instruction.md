You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Add a helper to select the best available locale for parsing command output

## Description:

Ansible modules frequently invoke external tools and must parse their human-readable output. The correctness of that parsing depends on the active locale: the `'C'` locale often lacks proper Unicode handling, which can lead to incorrect decoding, parsing errors, or inconsistent behavior, whereas UTF-8 capable locales (for example `C.utf8` or `en_US.utf8`) handle that text reliably. When a UTF-8 capable locale is installed on the host but the code unconditionally selects `'C'`, modules can exhibit Unicode-related issues even though a better locale was available.

To address this, the common module utilities should provide a reusable helper that inspects the locales the system actually reports as installed (via the `locale` tool) and returns the most appropriate one for parsing output, preferring a UTF-8 capable locale when present and using `'C'` only as a last resort.

## Expected Behavior

A helper should enumerate the locales reported by the system and return the first locale, from an ordered list of preferences, that is actually present among them. When the caller does not supply a preference list, a sensible default order should be used that favors UTF-8 capable locales. When none of the preferred locales are present, the helper should return `'C'`.

## Requirements
- A helper must exist and return a locale name suitable for parsing command output when Unicode parameters are involved.

- Its signature must take `(module, preferences=None)`, where `module` is an `AnsibleModule`-compatible object exposing `get_bin_path` and `run_command`, and `preferences` is an optional ordered list of locale names.

- The helper must locate the `locale` executable via `module.get_bin_path("locale")` and enumerate the installed locales by running `module.run_command([locale, '-a'])`.

- Available locales must be parsed from the command's stdout by splitting on newlines; blank lines must be ignored.

- Matching must be an exact string comparison: the helper returns the first locale from `preferences` that is present in the available list, preserving the preference order regardless of the order in which locales were reported (no normalization, case-folding, or alias mapping).

- A caller-supplied `preferences` list must take precedence over the default list, so the first matching entry from the caller's list is returned.

- If none of the preferred locales are present in the available list, the helper must return `'C'` (even if `'C'` is not itself reported by `locale -a`).

- The new module must be reachable via the static import graph rooted at `lib/ansible/module_utils/basic.py`. Merely creating the file at the correct path is not sufficient — the recursive module_utils finder starts its traversal from `basic.py` and only collects modules that are (directly or transitively) imported from it.

- To satisfy the previous bullet, `lib/ansible/module_utils/basic.py` must gain a top-level (module-load-time) import of the new `ansible.module_utils.common.locale` module (or of the helper function), placed alongside the other `from ansible.module_utils.common.*` imports near the top of `basic.py`, so that a static walk of `basic.py`'s imports reaches the new module and the recursive finder lists this path among the collected module_utils contents.
</change_description>

<questions>
[D1] In which file should the new locale-selection helper live, what exact name should the function have, and what type does it return?

[F1] When the caller supplies no preference list, what exact ordered list of locale names should the helper use as its default preferences?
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

Give one entry for every question id: D1, F1.
