# Title: Lack of Mechanism to Migrate Legacy Shares.


## Description
The application stores legacy drive shares in an outdated format. There is no mechanism to identify which shares remain in this format or to initiate their migration. As a result, these shares may no longer be accessible.

## Requirements
- `queryUnmigratedShares()` must build the request that lists the shares still pending migration: a GET request (`method` is `'get'`) to the endpoint `drive/migrations/shareaccesswithnode/unmigrated`; the request object carries only `method`, `url` and the error-suppression list.

- The new migration-batch request builder must build the request that submits one migration batch: a POST request (`method` is `'post'`) to the endpoint `drive/migrations/shareaccesswithnode` whose `data` is the object it receives, unchanged; the request object carries only `method`, `url`, `data` and the error-suppression list.

- When it is invoked, the new share-migration action must resolve only once every batch has been submitted.

- When identifiers are received, the migration action must submit them through the migration-batch request builder in consecutive batches of at most 50 identifiers, in the order they were returned, one submission per batch and none skipped.

- When the session key of a share cannot be obtained, that share produces no key packet and its identifier must appear in the batch's list of unreadable shares; when every share of a batch produced a key packet, the submitted object must carry no unreadable-shares field at all (an empty list is not accepted).

- The migration action must issue its requests directly, without registering them with the page leave-prevention guard (`preventLeave` from `usePreventLeave`): the migration runs in the background and must not block leaving the page.

- The migration action must process the fetched share IDs in batches of 50 using a chunking utility.

- For each share ID in a batch, the migration action must retrieve the share object, the link private key using the share's root link ID, and the share session key. If the session key cannot be retrieved, the share ID must be added to the list of unreadable shares.

- For each share with a resolved session key, the migration action must compute an encrypted session key using `getEncryptedSessionKey` from `@proton/shared/lib/calendar/crypto/encrypt`.

- For each batch, after processing all shares in the batch, the migration action must invoke the migration-batch request builder with the key packets collected for that batch and must include the unreadable-shares list only if the list is non-empty.

- A new function named `queryUnmigratedShares` must be defined and exported in `share.ts` to issue a GET request to the endpoint `drive/migrations/shareaccesswithnode/unmigrated`.

- The migration action must issue its requests directly, without wrapping them in `preventLeave`.

## New Interfaces
- Path: `packages/shared/lib/api/drive/share.ts`

- Name: `queryUnmigratedShares`

- Type: function

- Input: NA

- Output: request object with `method: 'get'`, `url: 'drive/migrations/shareaccesswithnode/unmigrated'` and the error-suppression list

- Description: Builds a GET request to retrieve legacy drive shares pending migration.
