## Title: Uploaded files remain on disk after their post is purged

### Description
Currently when a post is purged, its referenced uploads are left behind on disk as orphaned
content that stays inaccessible to users yet keeps consuming storage indefinitely since nothing
removes the items that are no longer associated with any remaining post and no automatic cleanup
takes place during the purge.

## Requirements
- When a post is purged, its associated uploads should be removed from disk so orphaned content no longer lingers and keeps consuming storage.

- The setting that preserves uploads on purge is named `preserveOrphanedUploads`.

- The new entry point for deleting uploads from disk should accept either a single upload path (string) or several upload paths (array), and should remove the provided uploads from disk whether or not they are still referenced elsewhere.
