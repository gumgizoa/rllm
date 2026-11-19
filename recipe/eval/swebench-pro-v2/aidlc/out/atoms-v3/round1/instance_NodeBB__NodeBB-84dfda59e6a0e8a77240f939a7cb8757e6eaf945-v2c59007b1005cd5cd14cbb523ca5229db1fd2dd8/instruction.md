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

- There should be an entry point that removes the provided uploads from disk.
</change_description>

<questions>
[R2] Should administrators have any way to change whether uploads get removed from disk when a post is purged, and if so, what exactly can they configure?

[D1] What is the exact name of the configuration setting that controls whether uploads are kept or removed on disk when their post is purged?

[F1] When a purged post's upload is also used by other posts that still exist, what should happen to that upload file on disk?

[D2] What is the exact name, owning object/namespace, file location, parameter name and type, and return type of the entry point that removes the provided uploads from disk?

[F2] In what form(s) can the uploads to delete be passed to the entry point that removes uploads from disk?

[F3] Does the entry point that removes the provided uploads from disk check whether those uploads are still referenced by other posts, and how does that affect whether it deletes them?

[F4] How should the entry point that removes uploads from disk handle an argument of an unsupported type? What exact error type and exact error message string (including how the argument's type appears in it) should it produce?

[F5] Which directory are uploads restricted to when the entry point removes them from disk, and how should it treat provided paths that resolve outside that directory?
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

Give one entry for every question id: R2, D1, F1, D2, F2, F3, F4, F5.
