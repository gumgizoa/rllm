You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title
Bitcoin payment experience feels overly complex and hard to follow

## Description
Users who pay with Bitcoin are shown deposit details, but the flow gives them no sense of what is happening around those details. The `Bitcoin` payment component does not indicate that it is still preparing the payment, so the area appears unresponsive while the deposit details are being obtained. Once the details are on screen, nothing watches for an incoming payment, so the surrounding checkout never learns that the payment clears and cannot move on by itself. The user is left watching a static screen with no way to tell whether the payment reaches the system, which makes the experience hard to follow and leaves them less confident about finishing a Bitcoin payment.

## Requirements
- The `Bitcoin` component must accept `amount`, `currency`, `type`, `awaitingPayment`, optional `enableValidation`, and optional `onTokenValidated`.

- On mount, `Bitcoin` must request a Bitcoin payment token for the given `amount` and `currency` by calling `createToken` from `@proton/shared/lib/api/payments`.

- While that token request is in flight, `Bitcoin` must render a loading indicator in place of the payment details.

- On a successful token response, `Bitcoin` must persist the returned `Token` together with the `CoinAddress` and the `CoinAmount` carried in the response's `Data`.

- `Bitcoin` must render the persisted Bitcoin address and the persisted Bitcoin amount as visible text inside its container.

- Status polling must become active only when `enableValidation` is true and a token has been persisted.

- Each poll must query the status of the persisted token by calling `getTokenStatus` from `@proton/shared/lib/api/payments` with that token.

- A returned `Status` equal to `PAYMENT_TOKEN_STATUS.STATUS_PENDING` from `@proton/components/payments/core` must leave polling active.

- A returned `Status` equal to `PAYMENT_TOKEN_STATUS.STATUS_CHARGEABLE` must stop polling.

- When the token becomes chargeable, `onTokenValidated` must be invoked exactly once, and no further poll and no further `onTokenValidated` invocation must occur afterwards.

- On mount, `Bitcoin` must initialize by calling `createToken` (from `@proton/shared/lib/api/payments`) to request a Bitcoin payment token for the given `amount` and `currency`.

- While the `createToken` request is in flight, the rendered output must include a loading element with `data-testid="circle-loader"`.

- On a successful `createToken` response, `Bitcoin` must persist the returned token and the Bitcoin address and amount from the response `Data`, and must render the Bitcoin address and amount as visible text in the DOM. For a response of `{ Token: 'token-123', Data: { CoinAddress: 'address-123', CoinAmount: '0.00135' } }`, the container must show both the string `'address-123'` and the string `'0.00135'`.

- Status polling must activate only when `enableValidation` is true and a token exists.

- Each poll must query status via `getTokenStatus` (from `@proton/shared/lib/api/payments`) using the current token. A response with `Status` equal to `PAYMENT_TOKEN_STATUS.STATUS_PENDING` (from `@proton/components/payments/core`) means polling continues; a response with `Status` equal to `PAYMENT_TOKEN_STATUS.STATUS_CHARGEABLE` is the signal to stop polling.

- When the token becomes chargeable, `onTokenValidated` must be invoked exactly once, and no further polling or `onTokenValidated` calls must occur afterward.

## New Interfaces
- Path: `packages/testing/lib/flush-promises.ts`

- Name: `flush-promises`

- Type: file

- Input: NA

- Output: NA

- Description: New file providing a utility helper for flushing currently pending microtasks and promises in asynchronous code paths.

- Path: `packages/testing/lib/flush-promises.ts`

- Name: `flushPromises`

- Type: function

- Input: NA

- Output: `Promise`

- Description: Returns a promise that resolves once currently pending microtasks and promises have been flushed. Must be exported from `@proton/testing`. The returned promise must still resolve when the global timer functions have been replaced by a scheduler that advances only on explicit time-advancement calls, so that awaiting it between two such advancements does not stall the caller.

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

- Input: N/A

- Output: N/A

- Description: New file providing a utility helper for flushing currently pending microtasks/promises in asynchronous code paths.

- Input: none

- Output: Promise

- Description: Returns a promise that resolves once currently pending microtasks/promises have been flushed. Must be exported from `@proton/testing`. The implementation must remain reliable in runtime environments where the standard global timer functions have been replaced by a mocked scheduler that only advances via explicit time-advancement calls (for example, a legacy fake-timer mechanism). In such environments, awaiting the returned promise between successive time-advancement operations must not stall the caller — the scheduling primitive used internally must not be one that a typical legacy fake-timer mock replaces.
</change_description>

<questions>
[F4] What is the exact timing of the payment-status polling: how long after it activates is the first check made, what is the interval between later checks, and when must it stop?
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

Give one entry for every question id: F4.
