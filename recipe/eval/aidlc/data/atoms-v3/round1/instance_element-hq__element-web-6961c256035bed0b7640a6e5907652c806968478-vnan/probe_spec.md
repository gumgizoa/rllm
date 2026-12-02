## Title:

The interactive authentication flow does not support Registration Tokens

## Description:

In Element Web, when a home server requires a Registration Token authentication step, the client does not present a Token entry step within the InteractiveAuth flow, so registration cannot continue.

## Impact:

Users cannot create accounts on home servers that require a Registration Token, blocking onboarding in deployments that use this access control mechanism.

## Steps to reproduce:

1. Configure a Matrix home server to require Registration Tokens upon account creation.

2. Start the registration process from Element Web.

3. Notice that a Token entry field/step is not provided, and the flow cannot be completed.

## Expected behavior:

Web Element should support the Registration Token step within InteractiveAuth, detecting when the server announces it, displaying a Token entry step, and transmitting it as part of the authentication.

## Additional context:

Registration Token authentication is part of the Matrix client-server specification.

## New Interfaces
- Path: `src/components/views/auth/InteractiveAuthEntryComponents.tsx`
- Name: `RegistrationTokenAuthEntry`
- Type: class
- Input: props: IAuthEntryProps
- Output: JSX.Element (via render method)
- Description: React component class for interactive authentication using a Registration Token. Provides UI to enter a Registration Token provided by the homeserver administrator and submit it for authentication.
