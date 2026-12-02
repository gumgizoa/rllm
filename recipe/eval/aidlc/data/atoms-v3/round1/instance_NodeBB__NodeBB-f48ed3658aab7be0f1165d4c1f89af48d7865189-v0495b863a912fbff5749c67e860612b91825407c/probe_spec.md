# Title: Feature Request: Add PUT /chats/:roomId/:mid for editing chat messages


## Description
A chat message can only be edited through the real-time socket interface. The write API exposes no route for editing a chat message, so an API client cannot change the content of a message, and cannot learn through the API why an edit is rejected.

## Requirements
- The endpoint `PUT /api/v3/chats/:roomId/:mid` must be available and must accept a JSON body of the form { "message": <string> }.

## New Interfaces
- Path: `src/messaging/index.js`

- Name: `Messaging.messageExists`

- Type: Function

- Input: `mid` (message ID)

- Output: `Promise<boolean>`

- Description: Resolves to whether a chat message with the given ID exists.

- Path: `src/controllers/write/chats.js`

- Name: `Chats.messages.edit`

- Input: `req` (request object), `res`

- Output: `Promise` (async function)

- Description: Handles editing of chat messages by validating user permissions, updating the message content, and returning the updated message data via the formatted API output. This function was previously just a placeholder comment and is now fully implemented.

- Description: Checks whether a message exists in the database by verifying the existence of the message key. This is a new utility function added to the Messaging module for message validation purposes.
