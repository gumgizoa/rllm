You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: No option to control multipart encoding type in URI module


### Description
When using the URI module with form-multipart, the multipart body payload is always encoded as base64 without any option to change this encoding. Some platforms don't correctly handle base64-encoded multipart data. When uploading to OpenSearch using form-multipart, the operation fails because OpenSearch can't properly process base64-encoded content. The same upload works with curl.

## Requirements
- When a file's mapping value does not specify an encoding type, `prepare_multipart` must encode that file using `'base64'`.

- The new encoding-selection function must support `'base64'` and `'7or8bit'` as valid encoding types.

- The new encoding-selection function must raise a `ValueError` when called with an unsupported encoding type.

- Encoding (default base64, or the specified encoding type) applies only to parts whose data is read from `filename`; parts supplied via `content` remain unencoded as before.

- The encoding-selection function must return a callable that takes a single `Message` (from `email.message`) whose payload has already been set and mutates that message in place; its return value is not used. For `'base64'` the returned callable must set the message's `Content-Transfer-Encoding` header to `base64` and base64-encode the payload; for `'7or8bit'` it must set `Content-Transfer-Encoding` to `7bit` for a pure-ASCII payload and `8bit` otherwise, leaving the payload unencoded.

- For parts whose data is read from `filename`, the emitted headers must appear in the order `Content-Transfer-Encoding`, `Content-Type`, `Content-Disposition`, and the output for such parts under the default encoding must remain byte-for-byte identical to the current output for the same input.

- The `ValueError` for an unsupported encoding type must propagate unchanged out of `prepare_multipart`.
</change_description>

<questions>
[R2] How should a caller specify the encoding type for an individual file passed to `prepare_multipart`? What exact key is used, and where in the input does it go?

[D1] What is the exact name, signature (parameters and return type) and file location of the new encoder-selection function, and what does it return for a given encoding type?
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

Give one entry for every question id: R2, D1.
