You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# The album model lacks tracking for available image files

## Summary
Navidrome's album model does not record or expose the paths of image files detected during directory scans. This omission prevents clients and applications from accessing alternate covers or high‑resolution artwork associated with an album.

## Issue Type
Bug Report

## Component
Scanner / album model

## Current Behavior
During folder traversal, the code counts audio files and detects the presence of playlists but only indicates whether there is any image without keeping the file names. When building an album from its associated media files, no complete image paths are collected or persisted; the database has no field to store them and clients cannot access alternate covers or high‑resolution artwork.

## Expected Behavior
The scan should collect the names of all image files present in each directory and store them in a list associated with the directory.

## Requirements
-The album model must expose a field that stores the full paths of all images associated with each album.
-The collection of media files must be able to return the list of directory paths containing its files.
-When albums are refreshed after scanning, the system must generate and assign the concatenated full image paths for each album before persisting it.
</change_description>

<questions>
[D1] What is the exact name of the new field on the album model struct that holds the album's image paths, and what is the exact database column/field name it is persisted under?

[D2] What is the exact name, receiver type, file location, parameters and return type of the new method on the media file collection that returns the directory paths containing its files?

[F1] In what order, and with what handling of repeated entries, should the method on the media file collection return the directory paths?

[D3] How should the per-folder statistics data structure gathered during directory traversal change to record image files: which existing field is affected, and what is the exact name and type of the field that holds them?

[F2] While each directory is read during the scan, how exactly are detected image files recorded in the per-folder statistics: what form does each recorded name take, in what order are they stored, what happens to the other counters, and what value does the field have when a directory contains no images?

[D4] What is the exact name, owning type, parameter list and return type of the helper that builds an album's concatenated full image paths during album refresh?

[F3] How are an album's full image paths derived: which directories are used as input, in what order are directories and image names iterated, how is each full path constructed (which function joins directory and name), and what do directories without recorded images contribute?

[F4] How are the resulting full image paths combined into the single value stored on the album (which exact separator is used), and what is produced when there is no input?

[D5] Where does the album refresher get each directory's recorded image names from: what is the exact name and type of the field holding the directory data, how is it keyed, and when is it populated?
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

Give one entry for every question id: D1, D2, F1, D3, F2, D4, F3, F4, D5.
