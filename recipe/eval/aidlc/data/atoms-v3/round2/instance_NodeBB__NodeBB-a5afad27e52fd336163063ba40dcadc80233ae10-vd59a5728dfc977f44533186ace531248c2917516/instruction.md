You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: Chat privacy lacks explicit control over who can start a chat


### Description
Currently, there is no explicit way to define which accounts are allowed or blocked from starting a chat with a recipient, so controlling incoming chats relies on indirect settings and is hard to manage. An account should be able to keep an explicit allow list and deny list of senders, and these lists should be honored when `Messaging.canMessageUser` decides whether a sender may start a chat with a recipient, while administrators and moderators should still be able to reach any recipient.

## Requirements
- An account should be able to keep an allow list holding the identifiers of the accounts it permits to start a chat with it.

- A deny list should be available to hold the identifiers of the accounts blocked from starting a chat with the recipient.

- When `Messaging.canMessageUser` is consulted and both the allow list and the deny list are empty, a sender should be allowed to start the chat with the recipient.

- Whenever the recipient keeps a non-empty allow list and the sender is not among its identifiers, the attempt should be refused with `[[error:chat-restricted]]`.

- Presence of the sender in the recipient's deny list should refuse the attempt with `[[error:chat-restricted]]`, and this denial should take precedence so a sender listed on both ends up blocked.

- Matching a sender against either list should hold even when a stored identifier and the sender identifier are kept in different forms (for example a numeric identifier versus its string representation), so the same identifier is recognized consistently.

- Administrators and moderators should be treated as privileged senders that bypass these allow/deny restrictions entirely, so `Messaging.canMessageUser` always permits them to start a chat with the recipient.

- Both lists are user settings persisted in `user:<uid>:settings` as JSON-encoded arrays (e.g. `User.setSetting(uid, <allow list setting name>, JSON.stringify([uid]))`) and exposed by `user.getSettings` as arrays of string uids.

- "Moderator" includes category moderators: a sender for whom `user.isModeratorOfAnyCategory(uid)` is true (as well as admins and global moderators via `user.isAdminOrGlobalMod`) must bypass the allow/deny lists.

- Do not remove or rename any existing `en-GB` language key (for example `restrict-chat` in `user.json` and `chat-restricted` in `error.json`); only add keys.

- `user.saveSettings`/the `updateSettings` socket handler must tolerate a payload that omits the allow list and deny list settings (treat them as unchanged or empty) and must not throw.

## New Interfaces
No new interfaces are introduced.
</change_description>

<questions>
[D1] What exact name should the per-account setting for the allow list (the accounts a recipient permits to start a chat with it) have, and what does it contain?

[D2] What exact name should the per-account setting for the deny list (the accounts blocked from starting a chat with the recipient) have, and what does it contain?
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

Give one entry for every question id: D1, D2.
