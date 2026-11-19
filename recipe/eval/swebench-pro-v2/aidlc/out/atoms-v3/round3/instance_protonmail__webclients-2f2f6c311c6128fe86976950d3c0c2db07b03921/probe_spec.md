# Title: Lack of Mechanism to Migrate Legacy Shares.


## Description
The application stores legacy drive shares in an outdated format. There is no mechanism to identify which shares remain in this format or to initiate their migration. As a result, these shares may no longer be accessible.

## Requirements
- `queryUnmigratedShares()` must build the request that lists the shares still pending migration: a GET request (`method` is `'get'`) to the endpoint `drive/migrations/shareaccesswithnode/unmigrated`; the request object carries only `method`, `url` and the list of status codes whose errors are suppressed.

- The request builder for migration batches must build the request that submits one migration batch: a POST request (`method` is `'post'`) to the endpoint `drive/migrations/shareaccesswithnode` whose `data` is the object it receives, unchanged; the request object carries only `method`, `url`, `data` and the list of status codes whose errors are suppressed.

- The share actions hook must expose a migration action; when it is invoked, it must request the pending share identifiers through `queryUnmigratedShares`, read them from the share identifiers field of the response, and resolve only once every batch has been submitted.

- When identifiers are received, the migration action must submit them through the migration-batch request builder in consecutive batches of at most 50 identifiers, in the order they were returned, one submission per batch and none skipped.

- For each share whose session key can be obtained, the batch's key packets list must carry one entry holding the share identifier and the passphrase session key of that share encrypted to the key of its root link and encoded in base64.

- When the session key of a share cannot be obtained, that share produces no key packet and its identifier must appear in the batch's list of unreadable share identifiers; when every share of a batch produced a key packet, the submitted object must carry no unreadable-shares field at all (an empty list is not accepted).

- The migration action must issue its requests directly, without registering them with the page leave-prevention guard (`preventLeave` from `usePreventLeave`): the migration runs in the background and must not block leaving the page.

- In the share actions hook file, the hook must extract `getShare` and `getShareSessionKey` from the result of calling `useShare`.

- The migration action must fetch unmigrated shares via `queryUnmigratedShares` and return early if the share identifiers field in the result is absent or empty.

- The migration action must process the fetched share IDs in batches of 50 using a chunking utility.

- For each share ID in a batch, the migration action must retrieve the share object, the link private key using the share's root link ID, and the share session key. If the session key cannot be retrieved, the share ID must be added to the list of unreadable share identifiers.

- For each share with a resolved session key, the migration action must compute an encrypted session key using `getEncryptedSessionKey` from `@proton/shared/lib/calendar/crypto/encrypt` and add an entry with the share ID and the base64-encoded encrypted key to the key packets list.

- For each batch, after processing all shares in the batch, the migration action must invoke the migration-batch request builder with the key packets collected for that batch and must include the unreadable share identifiers only if the list is non-empty.

- A new function named `queryUnmigratedShares` must be defined and exported in `share.ts` to issue a GET request to the endpoint `drive/migrations/shareaccesswithnode/unmigrated`.

- The migration action must issue its requests directly, without wrapping them in `preventLeave`.

## New Interfaces
- Description: Fetches unmigrated legacy drive shares and processes them in batches of 50, computing and submitting re-encrypted key packets for each batch. Shares with unresolvable session keys are submitted as unreadable.

- Path: `packages/shared/lib/api/drive/share.ts`

- Name: `queryUnmigratedShares`

- Type: function

- Input: NA

- Output: `{ method: 'get', url: 'drive/migrations/shareaccesswithnode/unmigrated' }`

- Description: Builds a GET request to retrieve legacy drive shares pending migration.

- Description: Builds a POST request to submit re-encrypted key packets for legacy share migration.

- Input: none
