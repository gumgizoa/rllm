You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Allow setting room join rule to "knock"


## Description
Room Settings offers no way to set a room's join rule to knock ("Ask to join"): the join rule options only cover public, invite-only and restricted rooms. The restricted option already handles a room whose version does not support it by prompting for a room upgrade first, but a room whose version does not support knock has no equivalent path from the join rule settings, so users cannot let people request access to a room without making it public or inviting them directly.

## Requirements
- When "Ask to join" is selected on a room version that does not support knock, the room upgrade dialog must open instead of the join rule changing.

- When the restricted option is selected on a room version that does not support it, the same upgrade flow must run.

- Selecting either Knock or Restricted on a room version that does not support the chosen rule should open the room-upgrade dialog flow rather than changing the rule immediately, allowing the user to proceed with an upgrade before the rule can be applied.

- The upgrade workflow should be invoked through a single shared helper (rather than separate ad-hoc dialog creation per rule) so that the same path handles both the Knock and Restricted upgrade flows consistently.
</change_description>

<questions>
[R2] What condition controls whether the "Ask to join" option appears in the join rule settings at all? Please give the exact name of the setting or flag involved and the store or API through which it is read. What should the settings show when that condition is not met?

[D1] In which source file should these join rule changes be made? Does the change introduce any new public interfaces?

[F1] How exactly is it determined whether a room's version supports knock (which check and which constant)? Which component prop decides whether the settings may offer an upgrade (exact prop name)? How should the "Ask to join" option be handled when the version does not support knock and that prop does not allow offering an upgrade?

[F2] When the room version does not support knock but the settings are allowed to offer an upgrade, how exactly should the "Ask to join" option be rendered? Please specify any additional UI element, its exact text, and where it is placed relative to the option's label.

[F3] What existing behaviour of the restricted join rule option must be preserved? Please give its exact label, the exact constant its version-support check uses, and how it is rendered when the room version does not support it, both when an upgrade may be offered and when it may not.

[F5] When the user confirms the upgrade in the room upgrade dialog, which exact client method is called and with which arguments? Which target room version is used for the Knock rule, and which for the Restricted rule?

[F6] What progress should the room upgrade dialog report while a knock or restricted upgrade is running? Please list the phases and the exact status text shown for each.

[F7] How should the open room upgrade dialog be handled once the upgrade flow finishes and the upgraded room is available? In which room configurations (with respect to parent spaces and members to migrate) must this behaviour apply?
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

Give one entry for every question id: R2, D1, F1, F2, F3, F5, F6, F7.
