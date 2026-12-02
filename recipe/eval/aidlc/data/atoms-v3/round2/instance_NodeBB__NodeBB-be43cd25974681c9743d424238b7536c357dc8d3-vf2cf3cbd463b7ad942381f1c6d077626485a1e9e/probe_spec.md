## Title: Posts referencing other topics leave no trace on the referenced topics


### Description
Currently, when a post links to another topic, readers of the referenced topic have no built-in way to discover that it was mentioned elsewhere, making related discussions harder to follow.

## Requirements
- When a post references no other topic, the new synchronization method must report 0 synchronized references.

- Calling the new synchronization method without a valid post data argument (for example, when it is invoked with no arguments or with a falsy value) must reject with an `Error` whose `message` is the exact string `[[error:invalid-data]]`.

- A post that points to another topic, written either as that topic's full forum URL or as a `/topic/` address optionally followed by a slug, must be recognized as referencing the topic identified by the number in that address.

- The synchronization method must report how many new references it added to the post's reference collection.

- Creating a topic or posting a reply that references another topic must produce an event on the referenced topic.

- A reference that resolves to the same topic the post already belongs to must be treated as a self-reference and must not produce such an event.

- When a referenced topic is no longer mentioned on a later synchronization, its `id` must be removed from the post's reference collection while any previously recorded event remains in place, and that resync must report 0 new references.

- While the setting that controls this feature holds any value other than 1, reading a topic's event history must return no such reference event, including events that were recorded before the setting changed.

- A post data object lacking its post, user, or topic identifiers is still valid; only a missing or falsy argument rejects.
