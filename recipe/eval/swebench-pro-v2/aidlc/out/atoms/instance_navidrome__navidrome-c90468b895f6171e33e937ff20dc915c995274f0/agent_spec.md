## Title: Aggregate album media-file directory paths

### Description:

An `Album` is built from a collection of `MediaFiles`, but it does not retain the set of filesystem directories that the album's media files live in. Downstream consumers that need to know where an album's files are located (for example, to look for artwork stored alongside the audio files) have no aggregated, deduplicated record of those directories.

### Expected Behavior:

When an album is derived from its media files, it exposes the unique parent directories of all of its media files as a single aggregated value, so consumers can determine the album's on-disk locations directly from the `Album`.

## Requirements
- The `Album` must hold the aggregated unique directory paths of the album's media files, joined by the platform's list separator (`filepath.ListSeparator`).
- `MediaFiles.ToAlbum()` must populate the album's aggregated directory paths value from the unique parent directories of each `MediaFile.Path` in the collection, joined by `filepath.ListSeparator`. For example, two media files with paths `/music1/file1.mp3` and `/music2/file2.mp3` produce an aggregated value of `"/music1:/music2"` on a Unix system.

## New Interfaces
No new interfaces are introduced
