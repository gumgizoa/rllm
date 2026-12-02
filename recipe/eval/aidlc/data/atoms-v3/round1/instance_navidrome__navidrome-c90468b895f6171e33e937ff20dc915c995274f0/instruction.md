You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: Aggregate album media-file directory paths

### Description:

An `Album` is built from a collection of `MediaFiles`, but it does not retain the set of filesystem directories that the album's media files live in. Downstream consumers that need to know where an album's files are located (for example, to look for artwork stored alongside the audio files) have no aggregated, deduplicated record of those directories.

### Expected Behavior:

When an album is derived from its media files, it exposes the unique parent directories of all of its media files as a single aggregated value, so consumers can determine the album's on-disk locations directly from the `Album`.

## Requirements
- The `Album` struct must hold the aggregated unique directory paths of the album's media files, joined by the platform's list separator (`filepath.ListSeparator`).
- `MediaFiles.ToAlbum()` must populate the album's aggregated directory-paths value from the unique parent directories of each `MediaFile.Path` in the collection, joined by `filepath.ListSeparator`. For example, two media files with paths `/music1/file1.mp3` and `/music2/file2.mp3` produce a value of `"/music1:/music2"` on a Unix system.

## New Interfaces
No new interfaces are introduced
</change_description>

<questions>
[D1] What is the exact name and Go type of the new field on the `Album` struct that holds the aggregated unique directory paths of the album's media files?

[F3] When `MediaFiles.ToAlbum()` builds the album, how should it handle the album field that records the location of embedded cover art: which album field is set, and what exact value (taken from which media file and which of its attributes) must it hold when only one of the media files has embedded cover art?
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

Give one entry for every question id: D1, F3.
