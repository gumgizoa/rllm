You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Feature Request: Add PUT /chats/:roomId/:mid for editing chat messages


## Description
A chat message can only be edited through the real-time socket interface. The write API exposes no route for editing a chat message, so an API client cannot change the content of a message, and cannot learn through the API why an edit is rejected, whether the target message does not exist, the new content is empty, or the caller is not allowed to edit that message.

## Requirements
- When an authenticated caller sends `PUT /api/v3/chats/:roomId/:mid` with a JSON body of the form { "message": <string> } for a message the caller is allowed to edit, the endpoint must respond with HTTP status 200 and a body whose `response` field is the updated chat message object, such that `response.content` equals the submitted `message` text.

- When `:mid` does not correspond to an existing chat message, the rejection from `PUT /api/v3/chats/:roomId/:mid` must be reported instead of any permission error.

- When the request body has no `message` field, or `message` is empty or whitespace-only, `PUT /api/v3/chats/:roomId/:mid` must respond with HTTP status 400 and a status message equal to the translation of the same invalid-content error that the existing chat message editing reports for empty content, not a missing-parameter error.

- When the caller is not permitted to edit the target message under the existing chat message editing rules, `PUT /api/v3/chats/:roomId/:mid` must respond with HTTP status 400 and a status message equal to the translation of the same permission error those rules report.

- The endpoint `PUT /api/v3/chats/:roomId/:mid` must be available and must accept a JSON body of the form { "message": <string> }.

- On a successful edit, `PUT /api/v3/chats/:roomId/:mid` must respond with HTTP status 200 and a body whose `response` field is the updated chat message object, such that `response.content` equals the submitted `message` text.

- When the request body has no `message` field, or `message` is empty or whitespace-only, `PUT /api/v3/chats/:roomId/:mid` must respond with HTTP status 400 and a status message equal to the translation of `[[error:invalid-chat-message]]`.

- When the authenticated caller is not permitted to edit the target message (the caller is not the author, or the target is a system message such as a user-join message), `PUT /api/v3/chats/:roomId/:mid` must respond with HTTP status 400 and a status message equal to the translation of `[[error:cant-edit-chat-message]]`.

## New Interfaces
- Path: `src/messaging/index.js`

- Name: `Messaging.messageExists`

- Type: Function

- Input: `mid` (message ID)

- Output: `Promise<boolean>`

- Description: Resolves to whether a chat message with the given ID exists.

- Path: `src/controllers/write/chats.js`

- Name: `Chats.messages.edit`

- Input: `req` (request object), `res` (response object)

- Output: `Promise` (async function)

- Description: Handles editing of chat messages by validating user permissions, updating the message content, and returning the updated message data via formatted API response. This function was previously just a placeholder comment and is now fully implemented.

- Description: Checks whether a message exists in the database by verifying the existence of the message key. This is a new utility function added to the Messaging module for message validation purposes.
</change_description>

<questions>
[F2] When :mid does not refer to an existing chat message, what HTTP status code does PUT /api/v3/chats/:roomId/:mid return? Which exact error (translation key) must be reported, and at which exact path in the returned JSON body does that error text appear?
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

Give one entry for every question id: F2.
