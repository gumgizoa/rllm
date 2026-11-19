You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: No option to control multipart encoding type in URI module


### Description
When using the URI module with form-multipart, the multipart body payload is always encoded as base64 without any option to change this encoding. Some platforms don't correctly handle base64-encoded multipart data. When uploading to OpenSearch using form-multipart, the operation fails because OpenSearch can't properly process base64-encoded content. The same upload works with curl.

## Requirements
- When a file's mapping value does not specify an encoding type, `prepare_multipart` must encode that file using `'base64'`.

- The new encoder-selection function must support `'base64'` and `'7or8bit'` as valid encoding types.

- The new encoder-selection function must raise a `ValueError` when called with an unsupported encoding type.
</change_description>

<questions>
[R2] How should a caller specify the encoding type for an individual file passed to `prepare_multipart`? What exact key is used, and where in the input does it go?

[D1] What is the exact name, signature (parameters and return type) and file location of the new encoder-selection function, and what does it return for a given encoding type?

[F3] Which multipart parts does the encoding (default or user-specified) apply to, depending on how a part's data is supplied in its mapping value? How should parts supplied in other ways be treated?

[F4] What is the exact contract of the encoder returned by the new encoder-selection function? What argument does it take and in what state, how does it act on that argument, and what happens with its return value?

[F6] For multipart parts whose data comes from a file, which headers must be emitted, and in what exact order?

[F7] What compatibility guarantee must `prepare_multipart` meet, relative to its current behaviour, for file-based parts when the default encoding is used?

[F8] When `prepare_multipart` receives a file mapping with an unsupported encoding type, how should the resulting `ValueError` from the encoder-selection function be handled? Should it be caught, wrapped, or surfaced to the caller, and in what form?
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

Give one entry for every question id: R2, D1, F3, F4, F6, F7, F8.
