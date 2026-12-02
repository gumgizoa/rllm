# Title
Support array input in meta.userOrGroupExists

## Description
`meta.userOrGroupExists` resolves one user or group slug per call. Callers that need to know about several slugs at once have no way to ask for them together: an array is not recognized as a collection of slugs, so the call either fails or reports an answer that does not correspond to the slugs that were supplied. Code that checks a batch of user or group names is left issuing one lookup per name, and there is no per-slug answer lined up with the collection it was asked about.

## Requirements
- When `meta.userOrGroupExists` receives an array of slugs, it must resolve to an array of booleans that has one entry per supplied slug, in the same order as the input, and the entry at each position must report whether the slug at that position identifies an existing user or an existing group.

- Each element of an array input must be evaluated on its own across both the user namespace and the group namespace, so a single call must be able to resolve to any mix of `true` and `false` entries.

- Provide for accepting either a single slug value or an array of slug values as input; return a Promise that resolves to a boolean[] for array input.

- Ensure existence is determined per slug across both user and group namespaces; consider a slug existing if it matches either namespace.

- Maintain output alignment for array input: preserve input order, preserve length one-to-one, and map duplicates positionally.

- Ensure that rejections use the message `[[error:invalid-data]]`, delivered via Promise rejection.

- Provide for mixed outcomes within array input, allowing combinations of true and false values depending on each slug’s existence.

## New Interfaces
- Path: `src/user/index.js`

- Name: `User.getUidsByUserslugs`

- Type: method

- Input: `userslugs: string[]`

- Output: `Promise<(number | null)[]>`

- Description: Resolves an array of userslugs to their UIDs, preserving input order and yielding null at the position of any userslug that does not belong to an existing user.

- Input: userslugs (string[])

- Output: Promise<(number | null)[]>

- Description: Retrieves UIDs for an array of userslugs, preserving order and returning null for non-existent slugs.
