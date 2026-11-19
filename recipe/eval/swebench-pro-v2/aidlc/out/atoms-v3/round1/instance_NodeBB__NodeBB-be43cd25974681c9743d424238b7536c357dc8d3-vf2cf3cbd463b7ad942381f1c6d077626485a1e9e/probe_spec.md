## Title: Posts referencing other topics leave no trace on the referenced topics


### Description
Currently, when a post links to another topic, readers of the referenced topic have no built-in way to discover that it was mentioned elsewhere, making related discussions harder to follow.

## Requirements
- When a post's body references no other topic, the new reference-synchronization method must report 0 synchronized references.

- The reference-synchronization method must report how many new references it added.

- Creating a topic or posting a reply whose body references another topic must produce a trace event on the referenced topic.
