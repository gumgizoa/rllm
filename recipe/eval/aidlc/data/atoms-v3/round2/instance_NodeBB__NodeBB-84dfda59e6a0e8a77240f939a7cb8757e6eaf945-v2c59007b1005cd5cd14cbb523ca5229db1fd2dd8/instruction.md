You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: Uploaded files remain on disk after their post is purged

### Description
Currently when a post is purged, its referenced uploads are left behind on disk as orphaned
content that stays inaccessible to users yet keeps consuming storage indefinitely since nothing
removes the items that are no longer associated with any remaining post and no automatic cleanup
takes place during the purge.

## Requirements
- When a post is purged, its associated uploads should be removed from disk so orphaned content no longer lingers and keeps consuming storage.

- Administrators should be able to enable a setting so that uploads stay on disk even after the post that referenced them is purged.

- An upload still referenced by another post should remain on disk when one of the posts using it is purged.

- The upload deletion entry point should accept either a single upload path (string) or several upload paths (array), and should remove the provided uploads from disk whether or not they are still referenced elsewhere.

- The upload deletion entry point should remove only uploads located within `uploads/files/`, leaving untouched any path that resolves outside it, such as parent-traversal or absolute paths.

## New Interfaces
- Description: Deletes upload files from disk. Accepts a string or array of file paths, validates they are within the uploads directory to prevent path traversal, and deletes them.
</change_description>

<questions>
[D1] What is the exact name of the configuration setting that controls whether uploads are kept or removed on disk when their post is purged?

[D2] What is the exact name, owning object/namespace, file location, parameter name and type, and return type of the entry point that removes the provided uploads from disk?

[F4] How should the entry point that removes uploads from disk handle an argument of an unsupported type? What exact error type and exact error message string (including how the argument's type appears in it) should it produce?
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

Give one entry for every question id: D1, D2, F4.
