You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Lack of Mechanism to Migrate Legacy Shares.


## Description
The application stores legacy drive shares in an outdated format. There is no mechanism to identify which shares remain in this format or to initiate their migration. As a result, these shares may no longer be accessible.

## Requirements
- The new request builder for unmigrated shares must build the request that lists the shares still pending migration: a GET request (`method` is `'get'`) to the endpoint `drive/migrations/shareaccesswithnode/unmigrated`; the request object carries only `method`, `url` and the status-suppression list.

- The new request builder for migration batches must build the request that submits one migration batch: a POST request (`method` is `'post'`) to the endpoint `drive/migrations/shareaccesswithnode` whose `data` is the object it receives, unchanged; the request object carries only `method`, `url`, `data` and the status-suppression list.

- When the session key of a share cannot be obtained, that share produces no key packet and its identifier must appear in the batch's list of unreadable share identifiers.

- For each share ID in a batch, the migration action must retrieve the share object, the link private key using the share's root link ID, and the share session key. If the session key cannot be retrieved, the share ID must be added to the list of unreadable share identifiers.
</change_description>

<questions>
[D1] For the new request builder that lists shares still pending migration, what is its exact function name, in which file is it defined, how is it exported, what parameters does it take, and what is the exact shape of the object it returns?

[D2] For the new request builder that submits one migration batch, what is its exact function name and file location? What is the exact TypeScript type of its input, including all field names, their element types and which fields are optional? What is the exact shape of the object it returns?

[F3] What exactly does the status-suppression list contain in the request objects returned by the two new migration request builders, and under which property name is it stored?

[D3] What is the exact name of the new action that performs the legacy share migration? Which hook defines and exposes it, in which file is that hook located, and what is the action's signature (parameters and return type)?

[D4] Inside the share-actions hook, which hook is called to obtain the helpers that retrieve the share object and the share session key, and what are the exact names of the helpers taken from its result?

[F4] How does the migration action get the list of pending share identifiers? Which request does it issue, which field of the response holds the identifiers, and what should it do when that field is missing or contains no identifiers?

[F5] At what point should the promise returned by the migration action resolve, relative to the submission of the migration batches?

[F6] How should the migration action split the pending share identifiers into batches? What is the maximum batch size, how are ordering and batch boundaries determined, and how many submissions are made per batch?

[F8] For a share whose session key can be obtained, what entry does the migration batch's list of key packets contain? Which fields does the entry have, what exactly is encrypted, to which key is it encrypted, and how is the result encoded?

[D5] Which existing helper function computes the encrypted session key in the migration action, and from which exact module path is it imported?

[F10] After all shares in a batch have been processed, what exactly does the migration action pass to the batch submission request builder? In particular, how is the list of unreadable share identifiers handled when it is empty and when it is non-empty?

[F11] How should the migration action handle errors from the request that lists pending shares and from the batch submission request? Which errors are caught, how is such an error detected (which property and which value), and what happens to the remaining batches and to the returned promise?

[F12] How should the migration action's network requests interact with the application's mechanism that prevents the user from leaving the page while operations are in progress, and why?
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

Give one entry for every question id: D1, D2, F3, D3, D4, F4, F5, F6, F8, D5, F10, F11, F12.
