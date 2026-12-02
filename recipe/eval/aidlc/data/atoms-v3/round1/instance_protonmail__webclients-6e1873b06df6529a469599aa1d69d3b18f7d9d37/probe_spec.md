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
