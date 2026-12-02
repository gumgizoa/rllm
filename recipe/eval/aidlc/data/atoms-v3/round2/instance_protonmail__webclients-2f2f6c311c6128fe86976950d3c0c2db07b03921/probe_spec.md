# Title: Lack of Mechanism to Migrate Legacy Shares.


## Description
The application stores legacy drive shares in an outdated format. There is no mechanism to identify which shares remain in this format or to initiate their migration. As a result, these shares may no longer be accessible.

## Requirements
- `queryUnmigratedShares()` must build the request that lists the shares still pending migration: a GET request (`method` is `'get'`) to the endpoint `drive/migrations/shareaccesswithnode/unmigrated`; the request object carries only `method`, `url` and one further status-code list field.

- The new migration-submission request builder, called with `data`, must build the request that submits one migration batch: a POST request (`method` is `'post'`) to the endpoint `drive/migrations/shareaccesswithnode` whose `data` is the object it receives, unchanged; the request object carries only `method`, `url`, `data` and one further status-code list field.

- A new share-migration action, when it is invoked, must request the pending share identifiers through `queryUnmigratedShares`, read them from the share-identifier list field of the response, and resolve only once every batch has been submitted.

- For each share whose session key can be obtained, the batch's key packet list must carry one entry whose share-identifier field is the share identifier and whose key packet field is the passphrase session key of that share encrypted to the key of its root link and encoded in base64.

- When the session key of a share cannot be obtained, that share produces no key packet and its identifier must appear in the batch's list of unreadable share identifiers; when every share of a batch produced a key packet, the submitted object must carry no unreadable-share-identifier field at all (an empty list is not accepted).

- The migration action must issue its requests directly, without registering them with the page leave-prevention guard (`preventLeave` from `usePreventLeave`): the migration runs in the background and must not block leaving the page.

- In the share actions hook file, the hook must extract `getShare` and `getShareSessionKey` from the result of calling `useShare`.

- The migration action must fetch unmigrated shares via `queryUnmigratedShares` and return early if the share-identifier list field in the result is absent or empty.

- For each share ID in a batch, the migration action must retrieve the share object, the link private key using the share's root link ID, and the share session key. If the session key cannot be retrieved, the share ID must be added to the list of unreadable share identifiers.

- For each share with a resolved session key, the migration action must compute an encrypted session key using `getEncryptedSessionKey` from `@proton/shared/lib/calendar/crypto/encrypt` and add an entry with the share ID and the base64-encoded encrypted key to the key packet list.

- For each batch, after processing all shares in the batch, the migration action must invoke the migration-submission request builder with the key packets collected for that batch and must include the unreadable share identifiers only if the list is non-empty.

- A new function named `queryUnmigratedShares` must be defined and exported in `share.ts` to issue a GET request to the endpoint `drive/migrations/shareaccesswithnode/unmigrated`.

- The migration action must issue its requests directly, without wrapping them in `preventLeave`.

## New Interfaces
- Path: `packages/shared/lib/api/drive/share.ts`

- Name: `queryUnmigratedShares`

- Type: function

- Input: NA

- Output: a request object with `method: 'get'`, `url: 'drive/migrations/shareaccesswithnode/unmigrated'` and a `number[]` status-code list field

- Description: Builds a GET request to retrieve legacy drive shares pending migration.
