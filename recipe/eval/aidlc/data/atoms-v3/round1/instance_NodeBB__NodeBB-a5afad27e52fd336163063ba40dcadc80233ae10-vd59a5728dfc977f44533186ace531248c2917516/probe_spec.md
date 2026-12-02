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
