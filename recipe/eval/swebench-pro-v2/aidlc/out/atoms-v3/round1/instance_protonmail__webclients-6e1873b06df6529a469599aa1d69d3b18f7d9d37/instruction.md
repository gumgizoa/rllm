You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title
External encrypted message settings are hard to manage

## Description
Currently, composing password-protected messages for external recipients has unclear handling of encryption and expiration settings, making it difficult to understand when protection is active, apply an expiration time, edit the configured password, or remove the protection from the composer.

## Requirements
- The redesigned composer flow must let users open an encryption dialog for external password protection, enter a password, and submit the encryption setting.

- Setting external encryption on a draft that has no expiration must also apply the default external expiration, so the composer's expiration banner appears.

- When the draft already carries an expiration, the encryption dialog must state the remaining time.

- When external encryption is active, the composer must replace the encryption button with a control that offers edit and remove actions for that protection.

- Editing active external encryption must prefill the password input with the previously configured password.

- Removing active external encryption must clear the password protection and its expiration, so the expiration banner disappears from the composer.

- The redesigned flow must be gated by a feature flag so the redesign can be turned on without a rebuild.

- The redesigned composer flow should let users open an encryption dialog for external password protection, enter a password, and submit the encryption setting.

- Setting external encryption on a draft without an existing expiration should also apply a default expiration and show an expiration banner after the setting is saved.

- If the draft already has expiration configured, opening the encryption settings should display the current expiration in readable text.

- When external encryption is active, the composer should provide clear edit and remove actions for that protection from the encryption control.

- Editing active external encryption should prefill the password input with the previously configured password.

- Removing active external encryption should clear the password protection and remove the expiration banner from the composer.

## New Interfaces
- Description: The composer's more options component conditionally shows a "Remove expiration time" button when expiration is active. Removing expiration is handled through the message change callback by clearing the draft's expiration.

- Path: `applications/mail/src/app/components/composer/actions/ComposerPasswordActions.tsx`

- Name: `ComposerPasswordActions`

- Type: function (React component, default export, new file)

- Input: Props: { isPassword: boolean, onChange: (message change callback), onPassword: () => void }

- Output: JSX.Element

- Description: Component that renders external encryption actions in the composer.

- Path: `applications/mail/src/app/components/composer/modals/PasswordInnerModalForm.tsx`

- Name: `PasswordInnerModalForm`

- Type: function (React component, default export, new file)

- Input: Props: { message?: (composer message state), password: string, setPassword: (password: string) => void, (password hint value): string, setPasswordHint: (hint: string) => void, isPasswordSet: boolean, setIsPasswordSet: (value: boolean) => void, isMatching: boolean, setIsMatching: (value: boolean) => void, validator: (validations: string[]) => string }

- Output: JSX.Element

- Description: Reusable form component for configuring external encryption password and hint. Used by both ComposerPasswordModal and ComposerExpirationModal.

- Path: `applications/mail/src/app/hooks/composer/useExternalExpiration.ts`

- Name: `useExternalExpiration`

- Type: function (React hook, exported, new file)

- Input: message?: (composer message state)

- Output: { password: string, setPassword: (string) => void, (password hint value): string, setPasswordHint: (string) => void, isPasswordSet: boolean, setIsPasswordSet: (boolean) => void, isMatching: boolean, setIsMatching: (boolean) => void, validator: (validations: string[]) => string, onFormSubmit: () => void }

- Description: Custom hook that manages external encryption form state. Initializes password and password hint from the message data if available. Uses `useFormErrors` for validation. Returns all state values and setters needed by PasswordInnerModalForm, plus validator and onFormSubmit for form handling.

- Path: `applications/mail/src/app/components/composer/actions/MoreActionsExtension.tsx`

- Name: `MoreActionsExtension`

- Type: function (React component, default export, renamed file)

- Input: Props: { message: Message | undefined, onChangeFlag: (message flag change callback) }

- Output: JSX.Element

- Description: Extension component (renamed from EditorToolbarExtension) that renders auxiliary composer toggles in the "more actions" menu. Includes "Attach public key" toggle and "Request read receipt" toggle. Communicates state changes via the onChangeFlag callback using MESSAGE_FLAGS.
</change_description>

<questions>
[F1] What exact title text should the encryption dialog show, how does that title depend on whether the draft already has an expiration, and how many times may the title text appear in the rendered dialog?

[F2] What test id and what exact label text should the encryption dialog's submit button have, and how does that label relate to the dialog title?

[F3] What is the default external expiration duration applied when encryption is set on a draft without an expiration? On which draft field is it recorded, and in what unit? At what point relative to the submit click and the draft save must the expiration banner appear, and what text does that banner contain?

[F4] When the draft already has an expiration, how exactly should the encryption dialog phrase the remaining time? What unit and rounding should it use, and from which data should the value be computed? What exact sentence should it show when the remaining time is one day?

[D1] Which existing UI component should be used to build the encryption options menu that appears when external encryption is active?

[F5] How should the composer's message state handle the configured external encryption password when a draft is saved and the save response does not include the password?

[F6] Exactly which message fields and flags should be cleared when the user removes external encryption via ComposerPasswordActions?

[R7] How should the expiration option be exposed in the composer's more options menu? What exact label should it have when no expiration is set, what is the exact title of the dialog it opens, and which values should that dialog show?

[F7] What default duration (days and hours) should the standalone expiration dialog opened from more options use, and how does that default relate to the default external encryption expiration?

[R8] In the redesigned flow, what should the existing keyboard shortcuts for encryption and for expiration do, and which dialogs should they open?

[D2] What is the exact code of the feature flag that gates the redesigned flow? Where should it be registered, and through which mechanism should the code read it (including how tests enable it)?

[F8] With the redesign feature flag enabled, what is the minimal set of filled-in fields with which the encryption dialog must accept a submission?

[D3] What test id should the password field in the encryption dialog have, and on which exact element in the rendered markup must it be placed?

[D4] What component should render the 'more options' dropdown in the composer toolbar? Give its file path, name, export style, props with their types, and return type. What does it contain, and what is the exact test id of its expiration button?

[D6] Which controls should ComposerPasswordActions render when encryption is not set and when it is active? Give the exact test ids of each control, and the exact labels and test ids of the menu options shown when encryption is active.

[F10] Which fields should PasswordInnerModalForm show depending on whether the redesign feature flag is enabled or disabled, which extra controls accompany them, and what are the exact test ids of the password input and the password hint field?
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

Give one entry for every question id: F1, F2, F3, F4, D1, F5, F6, R7, F7, R8, D2, F8, D3, D4, D6, F10.
