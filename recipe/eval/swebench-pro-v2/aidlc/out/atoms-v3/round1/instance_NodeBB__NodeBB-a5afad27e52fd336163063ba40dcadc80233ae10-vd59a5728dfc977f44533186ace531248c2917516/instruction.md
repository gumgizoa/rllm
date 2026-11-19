You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: Chat privacy lacks explicit control over who can start a chat


### Description
Currently, there is no explicit way to define which accounts are allowed or blocked from starting a chat with a recipient, so controlling incoming chats relies on indirect settings and is hard to manage. An account should be able to keep an explicit allow list and deny list of senders, and these lists should be honored when `Messaging.canMessageUser` decides whether a sender may start a chat with a recipient, while administrators and moderators should still be able to reach any recipient.

## Requirements
- When `Messaging.canMessageUser` is consulted and both the allow list and the deny list are empty, a sender should be allowed to start the chat with the recipient.

- Whenever the recipient keeps a non-empty allow list and the sender is not among its identifiers, the attempt should be refused with the chat restriction error.

- Administrators and moderators should be treated as privileged senders that bypass these allow/deny restrictions entirely, so `Messaging.canMessageUser` always permits them to start a chat with the recipient.

- "Moderator" includes category moderators: a sender for whom `user.isModeratorOfAnyCategory(uid)` is true (as well as admins and global moderators via `user.isAdminOrGlobalMod`) must bypass the allow/deny lists.

## New Interfaces
No new interfaces are introduced.
</change_description>

<questions>
[D1] What exact name should the per-account setting for the allow list (the accounts a recipient permits to start a chat with it) have, and what does it contain?

[D2] What exact name should the per-account setting for the deny list (the accounts blocked from starting a chat with the recipient) have, and what does it contain?

[F3] What should `Messaging.canMessageUser` do when the sender appears on the recipient's deny list, including the exact error it returns? Also, how should it resolve a sender who appears on both the allow list and the deny list?

[F4] How should a sender's identifier be compared against the identifiers stored in the allow and deny lists? Specifically, how should the comparison handle the different representations or types those identifiers might have?

[F6] Where and in what format should the allow and deny lists be persisted for a user, and through which user settings functions are they written and read? Also, what exact shape and element type should they have when returned from the settings getter?

[F7] What constraints apply to the existing language/translation keys related to chat restriction when adding the strings this feature needs? Specifically, which keys and files are involved, and which kinds of changes are permitted?

[F8] How should the user settings save path, including the socket handler for updating settings, behave when the submitted settings payload does not include the allow list or deny list fields?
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

Give one entry for every question id: D1, D2, F3, F4, F6, F7, F8.
