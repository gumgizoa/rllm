You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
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
</change_description>

<questions>
[D2] For the new request builder that submits one migration batch, what is its exact function name and file location? What is the exact TypeScript type of its input, including all field names, their element types and which fields are optional? What is the exact shape of the object it returns?

[F3] What exactly does the status-suppression list contain in the request objects returned by the two new migration request builders, and under which property name is it stored?

[D3] What is the exact name of the new action that performs the legacy share migration? Which hook defines and exposes it, in which file is that hook located, and what is the action's signature (parameters and return type)?

[F6] How should the migration action split the pending share identifiers into batches? What is the maximum batch size, how are ordering and batch boundaries determined, and how many submissions are made per batch?

[F11] How should the migration action handle errors from the request that lists pending shares and from the batch submission request? Which errors are caught, how is such an error detected (which property and which value), and what happens to the remaining batches and to the returned promise?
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

Give one entry for every question id: D2, F3, D3, F6, F11.
