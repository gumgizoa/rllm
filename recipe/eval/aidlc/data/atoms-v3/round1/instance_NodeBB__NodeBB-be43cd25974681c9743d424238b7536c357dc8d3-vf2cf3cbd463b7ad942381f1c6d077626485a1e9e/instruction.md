You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: Posts referencing other topics leave no trace on the referenced topics


### Description
Currently, when a post links to another topic, readers of the referenced topic have no built-in way to discover that it was mentioned elsewhere, making related discussions harder to follow.

## Requirements
- When a post's body references no other topic, the new reference-synchronization method must report 0 synchronized references.

- The reference-synchronization method must report how many new references it added.

- Creating a topic or posting a reply whose body references another topic must produce a trace event on the referenced topic.
</change_description>

<questions>
[D1] What exact name should the new reference-synchronization method have, which source file should it live in, and what is its signature: the input argument's name and expected fields, and the return type?

[F2] How should the reference-synchronization method behave when it is called without a usable argument? Please give the exact error type and the exact error message string.

[F3] Exactly what counts as an invalid argument for the reference-synchronization method? In particular, how should it treat a post data object that is present but has some of its identifying fields missing?

[F4] Which link formats in a post's body must be recognized as references to another topic, and how is the referenced topic determined from such a link?

[D2] How and where should the topics referenced by a given source post be persisted? Please give the data structure type and the exact key naming scheme.

[F6] When a reference is detected in a post, what must be recorded on the referenced topic? Which fields of the post data are required for that to happen, and what should occur when the others are absent?

[D3] What exact shape should the trace event recorded on a referenced topic have? Specify its type value, which user-related field it carries and when, and how it links back to the source post (field name and URL form).

[F7] How should the synchronization handle a reference in a post's body that points to the same topic the post belongs to?

[F8] When a post is re-synchronized and a topic it previously referenced is no longer mentioned, what should happen to the stored reference, to any trace event already recorded on that topic, and what count should the method report?

[R3] Is there a configuration setting that controls this cross-topic reference feature, and if so, what is its exact name?

[F9] What is the default state of the cross-topic reference feature when no configuration has been changed?

[F10] How should the feature's configuration setting affect reading a topic's event history? Which setting value(s) count as enabled, and what happens to trace events, including ones recorded earlier, when the feature is not enabled?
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

Give one entry for every question id: D1, F2, F3, F4, D2, F6, D3, F7, F8, R3, F9, F10.
