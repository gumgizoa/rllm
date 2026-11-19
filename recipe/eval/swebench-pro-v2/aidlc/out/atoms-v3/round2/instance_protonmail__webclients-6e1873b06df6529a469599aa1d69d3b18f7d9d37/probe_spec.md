# Title
External encrypted message settings are hard to manage

## Description
Currently, composing password-protected messages for external recipients has unclear handling of encryption and expiration settings, making it difficult to understand when protection is active, apply an expiration time, edit the configured password, or remove the protection from the composer.

## Requirements
- The redesigned composer flow must let users open an encryption dialog for external password protection, enter a password, and submit the encryption setting.

- Setting external encryption on a draft that has no expiration must also apply the default external expiration of 28 days, recorded as a duration in seconds on the draft's `draftFlags.expiresIn` while the submission is being handled, so the composer's expiration banner appears as soon as the dialog is submitted and does not wait for the draft to be saved.

- When external encryption is active, the composer must replace the existing encryption button with a control that offers edit and remove actions for that protection, presented with the same dropdown menu the composer already uses for its more options button.

- Editing active external encryption must prefill the password input with the previously configured password, which requires the composer to keep that password in its message state across a draft save even when the save response omits it.

- Removing active external encryption must clear the password protection and its expiration, so the expiration banner disappears from the composer.

- The expiration dialog must keep its own existing default duration, which the 28 day external encryption default must not change.

- The redesigned flow must be gated by a feature flag so the redesign can be turned on without a rebuild. With the flag on, the encryption dialog must accept a submission that carries only a password, with no confirmation field and an empty hint.

- The redesigned composer flow should let users open an encryption dialog for external password protection, enter a password, and submit the encryption setting.

- Setting external encryption on a draft without an existing expiration should also apply a default expiration and show an expiration banner after the setting is saved.

- If the draft already has expiration configured, opening the encryption settings should display the current expiration in readable text.

- When external encryption is active, the composer should provide clear edit and remove actions for that protection from the encryption control.

- Editing active external encryption should prefill the password input with the previously configured password.

- Removing active external encryption should clear the password protection and remove the expiration banner from the composer.

- Setting encryption on a draft that has no expiration applies a default expiration of 28 days, stored in the draft's `draftFlags` `expiresIn` as part of handling the submit click, so that text matching `This message will expire on` is rendered immediately after clicking the dialog's submit button, before any save round-trip completes.

- The expiration dialog defaults stay 7 days and 0 hours, independent of the 28-day encryption default.

- The redesigned flow is gated by the feature flag. With the flag on, submitting with only a password (no confirmation, empty hint) must succeed.

- Put the `encryption-modal:password-input` test id on the `<input>` element itself, build the encryption options menu with the shared `Dropdown` component, and keep the configured password in the composer's message state across a draft save even when the save response omits it.

## New Interfaces
- Description: The composer's more options component conditionally shows a "Remove expiration time" button when expiration is active. Handles removing expiration by calling `onChange({ draftFlags: { expiresIn: undefined } })`.

- Path: `applications/mail/src/app/components/composer/actions/ComposerPasswordActions.tsx`

- Name: `ComposerPasswordActions`

- Type: function (React component, default export, new file)

- Input: Props: { isPassword: boolean, onChange: (the composer's message change callback type), onPassword: () => void }

- Output: JSX.Element

- Description: Component that renders external encryption actions in the composer. Removing encryption clears password, passwordHint, expiration, and the internal flag.

- Path: `applications/mail/src/app/components/composer/modals/PasswordInnerModalForm.tsx`

- Name: `PasswordInnerModalForm`

- Type: function (React component, default export, new file)

- Input: Props: { message?: (the composer message state type), password: string, setPassword: (password: string) => void, passwordHint: string, setPasswordHint: (hint: string) => void, isPasswordSet: boolean, setIsPasswordSet: (value: boolean) => void, isMatching: boolean, setIsMatching: (value: boolean) => void, validator: (validations: string[]) => string }

- Output: JSX.Element

- Description: Reusable form component for configuring external encryption password and hint. Used by both ComposerPasswordModal and ComposerExpirationModal.

- Path: `applications/mail/src/app/hooks/composer/useExternalExpiration.ts`

- Name: `useExternalExpiration`

- Type: function (React hook, exported, new file)

- Input: message?: (the composer message state type)

- Output: { password: string, setPassword: (string) => void, passwordHint: string, setPasswordHint: (string) => void, isPasswordSet: boolean, setIsPasswordSet: (boolean) => void, isMatching: boolean, setIsMatching: (boolean) => void, validator: (validations: string[]) => string, onFormSubmit: () => void }

- Description: Custom hook that manages external encryption form state. Initializes password and passwordHint from the message data if available. Uses `useFormErrors` for validation. Returns all state values and setters needed by PasswordInnerModalForm, plus validator and onFormSubmit for form handling.

- Path: `applications/mail/src/app/components/composer/actions/MoreActionsExtension.tsx`

- Name: `MoreActionsExtension`

- Type: function (React component, default export, renamed file)

- Input: Props: { message: Message | undefined, onChangeFlag: (the composer's message flag change callback type) }

- Output: JSX.Element

- Description: Extension component (renamed from EditorToolbarExtension) that renders auxiliary composer toggles in the "more actions" menu. Includes "Attach public key" toggle and "Request read receipt" toggle. Communicates state changes via the onChangeFlag callback using MESSAGE_FLAGS.
