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
