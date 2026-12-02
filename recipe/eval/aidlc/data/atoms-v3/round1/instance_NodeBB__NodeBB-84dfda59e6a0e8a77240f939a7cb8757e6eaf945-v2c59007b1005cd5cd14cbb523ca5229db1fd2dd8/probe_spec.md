## Title: Uploaded files remain on disk after their post is purged

### Description
Currently when a post is purged, its referenced uploads are left behind on disk as orphaned
content that stays inaccessible to users yet keeps consuming storage indefinitely since nothing
removes the items that are no longer associated with any remaining post and no automatic cleanup
takes place during the purge.

## Requirements
- When a post is purged, its associated uploads should be removed from disk so orphaned content no longer lingers and keeps consuming storage.

- There should be an entry point that removes the provided uploads from disk.
