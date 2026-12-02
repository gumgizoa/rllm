# Title
Bitcoin payment experience feels overly complex and hard to follow

## Description
Users who pay with Bitcoin are shown deposit details, but the flow gives them no sense of what is happening around those details. The `Bitcoin` payment component does not indicate that it is still preparing the payment, so the area appears unresponsive while the deposit details are being obtained. Once the details are on screen, nothing watches for an incoming payment, so the surrounding checkout never learns that the payment clears and cannot move on by itself. The user is left watching a static screen with no way to tell whether the payment reaches the system, which makes the experience hard to follow and leaves them less confident about finishing a Bitcoin payment.

## Requirements
- The `Bitcoin` component must accept `amount`, `currency`, `type`, `awaitingPayment`, optional `enableValidation`, and optional `onTokenValidated`.

- While the token request is in flight, `Bitcoin` must render a loading indicator in place of the payment details.

- On a successful token response, `Bitcoin` must persist the returned `Token` together with the `CoinAddress` and the `CoinAmount` carried in the response's `Data`.

- Status polling must become active only when `enableValidation` is true and a token has been persisted.

- A returned `Status` equal to `PAYMENT_TOKEN_STATUS.STATUS_PENDING` from `@proton/components/payments/core` must leave polling active.

- A returned `Status` equal to `PAYMENT_TOKEN_STATUS.STATUS_CHARGEABLE` must stop polling.

- When the token becomes chargeable, `onTokenValidated` must be invoked exactly once, and no further poll and no further `onTokenValidated` invocation must occur afterwards.

- On a successful token response, `Bitcoin` must persist the returned token and the Bitcoin address and amount from the response `Data`.

- Status polling must activate only when `enableValidation` is true and a token exists.

- A response with `Status` equal to `PAYMENT_TOKEN_STATUS.STATUS_PENDING` (from `@proton/components/payments/core`) means polling continues; a response with `Status` equal to `PAYMENT_TOKEN_STATUS.STATUS_CHARGEABLE` is the signal to stop polling.

- When the token becomes chargeable, `onTokenValidated` must be invoked exactly once, and no further polling or `onTokenValidated` calls must occur afterward.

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
