You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title Rename Device Sessions


## Description
Users can have many active sessions listed under Settings > Security & Privacy, but session names are often generic, such as a browser and operating system label, or only the device ID. This makes it difficult to identify which session belongs to which device and to manage account security confidently.

Users need a way to rename both the current session and other sessions from the session details view, so they can assign recognizable names such as ""Work Laptop"" or ""Home PC"". The interface should allow users to start renaming, enter a new session name, save or cancel the change, see progress while saving, and receive a clear error if the name cannot be saved. The editing view should also inform users that session names may be visible to other people they communicate with.

## Requirements
- Session details must allow renaming both the current session and other sessions from the device details view.

- The heading must display `display_name` when present, and must fall back to `device_id` when `display_name` is undefined.

- The rename flow must provide a clear Rename action, a text input limited to 100 characters, Save and Cancel actions, and helper text warning that session names may be visible to people the user communicates with.

- Saving must accept an empty string as a valid session display name.

- On successful save, the new session name must be persisted, the device list must refresh, and the UI must return to the non-editing heading view.

- After a successful save or cancel, the heading must return to read mode and render the stable read container with `data-testid=""device-detail-heading""`.

- Canceling must close the editing form without saving changes and restore the non-editing heading view.

- While a rename save is in progress, the form controls must be disabled, the save and cancel controls must expose an accessible disabled state, and a loading indicator (rendered with class `mx_Spinner`) must be shown; the loading indicator must be removed once the save resolves or fails.

- If saving fails, the UI must show the exact message `Failed to set display name`, and that error must be cleared before a retry submit.

- The device-name save operation exposed by `useOwnDevices` must accept `(deviceId: string, deviceName: string): Promise<void>`.

- The device-name save operation must persist names through `matrixClient.setDeviceDetails(deviceId, { display_name: deviceName })`.

- When the device-name save operation succeeds, it must refresh the device list.

- When the device-name save operation fails, it must log `logger.error(""Error setting session display name"", error)` and propagate an error with the user-facing message `Failed to set display name`.

- Components that render session details must pass the save operation to the heading with the target device id already bound, so the heading receives a `(deviceName: string) => Promise<void>` callback.

- The session heading component must be available as a named export `DeviceDetailHeading` from `src/components/views/settings/devices/DeviceDetailHeading.tsx`; a default export does not satisfy the contract.

- The read-mode heading container must render with `class=""mx_DeviceDetailHeading""` and `data-testid=""device-detail-heading""`. Inside this container, the session name must be rendered as an `h3` heading carrying `class=""mx_Heading_h3""`, and the Rename action must appear alongside it.

- The Rename action in read mode must render as an accessible button element exposing `role=""button""` and `tabindex=""0""`, with `class` including `mx_AccessibleButton`, `mx_DeviceDetailHeading_renameCta`, `mx_AccessibleButton_hasKind`, and `mx_AccessibleButton_kind_link_inline`, and `data-testid=""device-heading-rename-cta""`, with the visible label `Rename`.

- `setDeviceDetails` may return a plain non-promise value (for example `undefined` from a bare `jest.fn()` mock); the save operation must still treat such a call as a successful update, refresh the device list, and must not invoke methods on that return value.

## New Interfaces
- Path: `src/components/views/settings/devices/DeviceDetailHeading.tsx`

- Name: `DeviceDetailHeading.tsx`

- Type: file

- Input: `NA`

- Output: `NA`

- Description: New module that defines and exports the public session heading component used to display a device or session name and provide the rename entry point from the device details view.

- Path: `src/components/views/settings/devices/DeviceDetailHeading.tsx`

- Name: `DeviceDetailHeading`

- Type: function

- Input: `props: { device: DeviceWithVerification; saveDeviceName: (deviceName: string) => Promise<void> }`

- Output: `JSX.Element`

- Description: Public React component that renders a session/device heading using `display_name` or `device_id`, exposes a Rename action, and switches into an edit form that can save or cancel a new session name.
</change_description>

<questions>
[F3] What exact user-facing text should the rename edit form use for its form heading and for the helper text warning about name visibility?

[F5] How should saving behave when the submitted name equals the session's current name? Which steps, if any, should still run (API update, session-list refresh)?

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

Give one entry for every question id: F3, F5, D7, D8, D9, D10.
