You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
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
</change_description>

<questions>
[R2] What exact authentication stage identifier must the InteractiveAuth flow recognize for the Registration Token step, and what should the flow do when the server announces that stage?

[R3] Apart from the stable stage identifier defined by the Matrix specification, which other variant(s) of the Registration Token stage identifier must the flow also handle, and for what reason?

[D2] What exact `name` attribute must the input field that RegistrationTokenAuthEntry renders for the user's entry have?

[D3] How must the primary submit action of RegistrationTokenAuthEntry be rendered: which component, and with which exact prop values?

[F1] What rule determines when the primary submit button of the new auth entry component is enabled versus disabled, based on what the user has entered?

[F2] When the user submits in the new auth entry component listed under New Interfaces, what exact object (which keys, and where each key's value comes from) must the component pass back to the interactive auth flow? Which part of the auth payload, if any, is left for the surrounding flow to add rather than the component?

[F3] After the Registration Token stage completes successfully, how must the InteractiveAuth flow report the outcome: which callback is invoked, with which arguments in which order, and what exact structure must each argument have?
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

Give one entry for every question id: R2, R3, D2, D3, F1, F2, F3.
