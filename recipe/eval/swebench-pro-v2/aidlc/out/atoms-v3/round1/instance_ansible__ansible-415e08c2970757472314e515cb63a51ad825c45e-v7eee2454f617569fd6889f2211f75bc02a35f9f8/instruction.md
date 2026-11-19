You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Add a helper to select the best available locale for parsing command output

## Description:

Ansible modules frequently invoke external tools and must parse their human-readable output. The correctness of that parsing depends on the active locale: the C locale often lacks proper Unicode handling, which can lead to incorrect decoding, parsing errors, or inconsistent behavior, whereas UTF-8 capable locales (for example `C.utf8` or `en_US.utf8`) handle that text reliably. When a UTF-8 capable locale is installed on the host but the code unconditionally selects the C locale, modules can exhibit Unicode-related issues even though a better locale was available.

To address this, the common utilities shared by Ansible modules should provide a reusable helper that inspects the locales the system actually reports as installed (via the `locale` tool) and returns the most appropriate one for parsing output, preferring a UTF-8 capable locale when present and using the C locale only as a last resort.

## Expected Behavior

A helper should enumerate the locales reported by the system and return the first locale, from an ordered list of preferred locales, that is actually present among them.

## Requirements
- A caller-supplied preference list must take precedence over the default list, so the first matching entry from the caller's list is returned.
</change_description>

<questions>
[D1] In which file should the new locale-selection helper live, what exact name should the function have, and what type does it return?

[F1] When the caller supplies no preference list, what exact ordered list of locale names should the helper use as its default preferences?

[F2] How exactly should the helper find the `locale` executable and obtain the list of installed locales: which module methods should it call, and with which arguments/command-line flags?

[F3] How should the helper turn the output of the locale-listing command into a list of available locales: which output stream is parsed, how is it split, and how are empty entries handled?

[F4] What exact rule determines whether a preferred locale matches one of the reported locales, and whose ordering decides which match wins when several preferred locales are available?

[F6] What should the helper return when none of the preferred locales appear among the locales reported by the system?

[D3] Beyond creating the new helper's file, what change, if any, is needed so that the module_utils dependency finder (which walks imports starting from the basic module utilities) picks up the new module, and where exactly should that change be placed?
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

Give one entry for every question id: D1, F1, F2, F3, F4, F6, D3.
