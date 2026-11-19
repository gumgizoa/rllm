You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title
Bitcoin payment experience feels overly complex and hard to follow

## Description
Users who pay with Bitcoin are shown deposit details, but the flow gives them no sense of what is happening around those details. The payment component does not indicate that it is still preparing the payment, so the area appears unresponsive while the deposit details are being obtained. Once the details are on screen, nothing watches for an incoming payment, so the surrounding checkout never learns that the payment clears and cannot move on by itself. The user is left watching a static screen with no way to tell whether the payment reaches the system, which makes the experience hard to follow and leaves them less confident about finishing a Bitcoin payment.

## Requirements
- While the payment token request is in flight, the payment component must render a loading indicator in place of the payment details.

## New Interfaces
- Path: `packages/components/containers/payments/BitcoinInfoMessage.tsx`

- Name: `BitcoinInfoMessage`

- Type: file

- Input: NA

- Output: NA

- Description: New file providing the informational message shown alongside the Bitcoin payment details.

- Path: `packages/components/containers/payments/BitcoinInfoMessage.tsx`

- Name: `BitcoinInfoMessage`

- Type: function

- Input: `rest: HTMLAttributes<HTMLDivElement>`

- Output: `JSX.Element`

- Description: Default-exported component that renders the deposit instructions for a Bitcoin payment together with a link to the Bitcoin payment help page, and spreads the received attributes onto its container element.
</change_description>

<questions>
[F1] When the Bitcoin payment component mounts, which API request must it make to obtain the payment token and deposit details? Give the exact helper function, the parameters passed to it, and the module it must be imported from.

[D2] What exact test identifier attribute and value must the loading indicator carry while the payment token request is in flight?

[F2] When the payment token request succeeds, which values from the response must the Bitcoin component store? Give the exact response field names and where each one sits in the response structure.

[R3] Which of the stored payment details must the Bitcoin component render as visible text inside its container, and in what exact form must those values appear?

[F3] Under what exact conditions must the payment-status polling in the Bitcoin component become active?

[F4] What is the exact timing of the payment-status polling: how long after it activates is the first check made, what is the interval between later checks, and when must it stop?

[F5] On each poll, which API request must the Bitcoin component make? Give the exact helper function, the argument passed to it, and the module it comes from.

[F6] Which field of the status response decides whether polling continues or stops? Which exact status constants represent the 'keep polling' and 'stop polling' cases, and from which module must they be imported?

[F7] Once the payment is detected as cleared, how must the Bitcoin component notify the surrounding checkout? How many times must that notification happen, and what must happen to polling and further notifications afterwards?

[D3] Is a new shared testing utility part of this change? If so, what is its exact file path and file name, its function name, its input and return type, what does it do, and from which package must it be exported?

[F8] Under which test-environment conditions must the new shared testing utility's returned value still resolve, and what constraints apply to the scheduling primitive it uses internally?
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

Give one entry for every question id: F1, D2, F2, R3, F3, F4, F5, F6, F7, D3, F8.
