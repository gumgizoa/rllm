## Title: Posts referencing other topics leave no trace on the referenced topics


### Description
Currently, when a post links to another topic, readers of the referenced topic have no built-in way to discover that it was mentioned elsewhere, making related discussions harder to follow.

## Requirements
- When a post references no other topic, the new backlink synchronization method must report 0 synchronized references.

- Calling the backlink synchronization method without a valid post data argument (for example, when it is invoked with no arguments or with a falsy value) must reject with an `Error` whose `message` is the exact string `[[error:invalid-data]]`.

- The backlink synchronization method must report how many new references it added.

- A recorded `backlink` event must be of type `backlink`, must carry the acting user's `id` when one is available, and must link back to its source post through an `href` under `/post/`.

- Creating a topic or posting a reply that references another topic must produce that `backlink` on the referenced topic.

- A reference that resolves to the same topic the post already belongs to must be treated as a self-reference and must not produce a `backlink` event.

- While the topic backlink setting holds any value other than 1, reading a topic's event history must return no `backlink` event, including events that were recorded before the setting changed.

- A post data object lacking its post, user or topic identifiers is still valid; only a missing or falsy argument rejects.
