# Title: Missing internal utility functions for managing API tokens


## Description
The API utilities module does not offer a cohesive internal interface for the API token lifecycle. There is no single set of utilities to generate a token for a user, read one or several tokens back, update a token's description, delete a token or list the existing tokens, and the helpers that record and read when a token was last used are not grouped with the rest of token management. As a result, managing tokens requires ad hoc database operations spread across different parts of the codebase, which increases complexity and the risk of inconsistency.

## Requirements
- When `generate` is called with a non-zero `uid` that belongs to an existing user, it must create the token and resolve to the new token string.

- When a token is generated, its record must be stored as a database object under the key `token:{token}`, where `{token}` is the token string, holding the owner `uid` and a numeric creation `timestamp`, and the token must be added to a sorted set named `tokens:uid` with the owner's `uid` as its score.

- When `get` is called with a single token string, it must resolve to that token's record carrying its `uid`, `description` and `timestamp`; when it is called with an array of token strings, it must resolve to an array of the corresponding records.

- When `update` is called with a token and a new `description`, the stored description of that token must be replaced with the given value while its `uid` and `timestamp` stay unchanged, and the call must resolve to the updated record in the same shape `get` returns.

- When `delete` is called with a token, the object stored under `token:{token}` must no longer exist, the token must be removed from the `tokens:uid` sorted set, and the token must no longer be included in the result of the listing utility.

- After the usage-logging utility is called for a token, the last-seen lookup utility called with an array containing that token must resolve to an array whose entry for that token is a finite number, and for a token that has never been logged that entry must be `null`.

- Ensure each token is persisted at key `token:{token}` with fields `uid`, `description`, and `timestamp` written as a finite number of milliseconds since epoch, and ensure `uid` is numeric-compatible.

- Maintain a creation-time sorted index named `tokens:createtime` with score equal to the token’s creation timestamp in milliseconds and member equal to the token string.

- Maintain a user ownership sorted index named `tokens:uid` with score equal to `uid` (numeric) and member equal to the token string.

- Maintain a last-seen sorted index named `tokens:lastSeen` where logging usage writes the current time in milliseconds as the score for the token, and ensure the last-seen lookup returns an array of scores aligned to the input token order with values that are finite numbers or `null` when never seen.

- Ensure generation returns the newly created token string, writes `token:{token}` with `uid`, optional `description`, and current `timestamp`, and adds the token to `tokens:createtime` and `tokens:uid` with the scores defined above.

- Ensure `get` accepts either a single token string or an array of token strings, and returns hydrated token object(s) that include `uid`, `description`, `timestamp`, and `lastSeen` where `lastSeen` is either a finite number or `null`.

- Ensure `update(token, { description })` overwrites only the `description` field of `token:{token}`, preserves `uid` and `timestamp` values, and returns the hydrated token object including `lastSeen`.

- Ensure `delete(token)` deletes `token:{token}` and removes the token from `tokens:createtime`, `tokens:uid`, and `tokens:lastSeen` so that no residual object or index membership remains and index score lookups return `null`.

- Ensure that when there are no tokens present, the listing utility returns an empty array.

- Provide deterministic behavior for empty collections and inputs by requiring `get([])` to return an empty array and by requiring all `timestamp` values written and returned to be finite millisecond numbers comparable to `Date.now()`.

## New Interfaces
- Name: token listing function

- Type: function

- Input: ()

- Output: Promise<object[]>

- Name: token get function

- Type: function

- Input: (tokens: string | string[])

- Output: Promise<object | object[]>

- Description: Fetches token metadata and last usage timestamps. Returns a single token object or array of token objects based on input type.

- Name: token generate function

- Type: function

- Description: Creates a new token linked to a user, stores its metadata, and returns the generated token string.

- Name: token update function

- Type: function

- Input: (token: string, { description: string })

- Output: Promise<object>

- Description: Updates token metadata (description) and returns the updated token object.

- Name: token delete function

- Type: function

- Description: Removes all stored data related to the specified token, including creation time, user association, and usage history.

- Name: token usage-logging function

- Type: function

- Description: Records the current timestamp as the latest usage time for the given token.

- Name: token last-seen lookup function

- Type: function

- Input: (tokens: string[])

- Output: Promise<number[]>

- Description: Retrieves the most recent usage times for the given tokens.

- Description: Records the current timestamp as the latest usage time for the given token in the tokens:lastSeen sorted set.

- Description: Retrieves the most recent usage times for the given tokens from the tokens:lastSeen sorted set.
