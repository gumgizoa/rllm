# Title: Lack of Mechanism to Migrate Legacy Shares.


## Description
The application stores legacy drive shares in an outdated format. There is no mechanism to identify which shares remain in this format or to initiate their migration. As a result, these shares may no longer be accessible.

## Requirements
- The new request builder for unmigrated shares must build the request that lists the shares still pending migration: a GET request (`method` is `'get'`) to the endpoint `drive/migrations/shareaccesswithnode/unmigrated`; the request object carries only `method`, `url` and the status-suppression list.

- The new request builder for migration batches must build the request that submits one migration batch: a POST request (`method` is `'post'`) to the endpoint `drive/migrations/shareaccesswithnode` whose `data` is the object it receives, unchanged; the request object carries only `method`, `url`, `data` and the status-suppression list.

- When the session key of a share cannot be obtained, that share produces no key packet and its identifier must appear in the batch's list of unreadable share identifiers.

- For each share ID in a batch, the migration action must retrieve the share object, the link private key using the share's root link ID, and the share session key. If the session key cannot be retrieved, the share ID must be added to the list of unreadable share identifiers.
