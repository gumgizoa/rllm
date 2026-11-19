You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title Rename Sessions


## Description
Users can have many active sessions listed under Settings > Security & Privacy, but session names are often generic, such as a browser and operating system label, or only the ID. This makes it difficult to identify which session is which and to manage account security confidently.

Users need a way to rename both the current session and other sessions from the session details view, so they can assign recognizable names such as ""Work Laptop"" or ""Home PC"". The interface should allow users to start renaming, enter a new session name, save or cancel the change, see progress while saving, and receive a clear error if the name cannot be saved. The editing view should also inform users that session names may be visible to other people they communicate with.

## Requirements
- Session details must allow renaming both the current session and other sessions from the session details view.

- The rename flow must provide a clear Rename action, a text input limited to 100 characters, Save and Cancel actions, and helper text warning that session names may be visible to people the user communicates with.

- Canceling must close the editing form without saving changes and restore the non-editing heading view.

- The name-saving operation exposed by `useOwnDevices` must accept `(deviceId: string, deviceName: string): Promise<void>`.

- When the name-saving operation succeeds, it must refresh the list of sessions.

- Components that render session details must pass the save operation to the heading with the target session's id already bound, so the heading receives a `(deviceName: string) => Promise<void>` callback.
</change_description>

<questions>
[F1] Which session field should the session details heading display as the session's name, and what should it show instead when that field is not set?

[F3] What exact user-facing text should the rename edit form use for its form heading and for the helper text warning about name visibility?

[F4] Which submitted name values count as valid when saving a session name? In particular, how should a blank or empty input be handled?

[F5] How should saving behave when the submitted name equals the session's current name? Which steps, if any, should still run (API update, session-list refresh)?

[F6] What exactly must happen after a successful save, and what must the heading render after a successful save or a cancel, including any test identifier on the read-mode container?

[F8] What must the rename form show and how must its controls behave while a save is in progress? Include the exact attributes on the save and cancel controls, how the loading indicator is rendered (class), and when that indicator is removed.

[F9] What exact error message should the UI show when saving a session name fails, and how should that error be handled when the user submits again?

[F10] Which matrix client method and argument shape should the name-saving operation in useOwnDevices use to persist the new session name?

[F12] When the name-saving operation in useOwnDevices fails, what exactly should it log (logger call and message), and what error should it propagate to the caller?

[F13] How should the name-saving operation treat the client's device-update call when that call returns something that is not a promise? Should it count as success, should it trigger a refresh, and may methods be called on the returned value?

[D3] In which module file should the new session details heading component be defined, under what component name, and how should it be exported?

[D5] What markup should the read-mode heading render? Specify the container's class and test id, which element and class the session name uses, and where the Rename action is placed.

[D7] What element, method, class and attributes should the edit-mode rename form use, and what element and class should its form heading use?

[D8] How should the edit-mode name input be rendered? Specify its test id, the classes on its field wrapper, and the input's type, maxlength, autocomplete attribute and initial value.

[D9] Which element and class should hold the edit-mode helper text, and how should the save error element be identified (test id) when it is present?

[D10] How should the edit-mode Save and Cancel controls be rendered? Specify their role, tabindex, test ids, and button kind classes.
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

Give one entry for every question id: F1, F3, F4, F5, F6, F8, F9, F10, F12, F13, D3, D5, D7, D8, D9, D10.
