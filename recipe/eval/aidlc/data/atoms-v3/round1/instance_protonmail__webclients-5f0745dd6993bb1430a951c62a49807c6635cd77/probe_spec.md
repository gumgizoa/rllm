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
