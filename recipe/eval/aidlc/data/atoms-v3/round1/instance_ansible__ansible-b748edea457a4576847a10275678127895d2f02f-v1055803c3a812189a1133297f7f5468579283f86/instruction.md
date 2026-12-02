You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title
Lack of a public helper to build `multipart/form-data` request bodies

# Description
The URL utilities module does not expose a function to assemble a `multipart/form-data` request body from a mapping of form-field entries. Callers that need to send a `multipart/form-data` payload have no shared public surface that returns the `Content-Type` header (including the `boundary`) together with the prepared byte-string body.

The helper is not available to return a tuple `(content_type, body)` where `content_type` is a `multipart/form-data` value with a `boundary`.
When no MIME type is given and the type cannot be guessed, `application/octet-stream` is not applied as a fallback.

## Requirements
- The new helper must return a tuple `(content_type, body)` where `content_type` is a string parsable as `multipart/form-data` with a non-empty `boundary` parameter, and `body` is a byte-string containing the assembled multipart payload.

- For a sub-mapping field that provides a file name but no inline payload, the part payload must be read from the file on disk and the part must include `Content-Transfer-Encoding: base64` together with the corresponding `Content-Type` header.

- When a sub-mapping field omits the MIME type and the MIME type cannot be inferred (either because the MIME type guess returns `None` or because it raises an exception), the corresponding MIME part in `body` must carry `Content-Type: application/octet-stream`.

- Within each individual MIME part, the headers MUST appear in this exact order: when a Content-Transfer-Encoding header applies to that part it comes first, followed by the Content-Type header, followed by the Content-Disposition header.

- A sub-mapping that provides an inline payload but neither a file name nor a MIME type must produce `Content-Type: application/octet-stream`, not `text/plain`.
</change_description>

<questions>
[D1] What is the exact name of the new multipart helper function? In which source file and importable module path must it be defined? What is its exact signature, including the parameter name and type annotation and the return type annotation?

[F2] How does the number of MIME parts in the returned body relate to the input fields, and in what order must the parts appear in the body?

[F3] What exact Content-Disposition header value must each MIME part carry, and how is the field's file name, when given, represented in that header (including any transformation applied to the given path)?

[F5] What should the helper do when the argument it receives is not a mapping, and which exact exception type should it raise in that case?

[F6] Which value types are allowed for the entries of the input mapping, and what exact exception type should be raised when an entry's value is of any other type?

[F7] What should happen when a sub-mapping field provides neither a file name nor an inline payload, and which exact exception type should be raised?

[F10] How must base64-encoded part payloads be laid out in terms of line wrapping? What exact maximum line length applies, and which standard governs it?

[F11] What reference implementation or serialization must the overall assembled body match, and to what degree of exactness? Which boundary string format must be used?

[F12] For a sub-mapping field whose payload is supplied inline, how must the payload be encoded in the part, and which transfer-encoding header, if any, must appear? Does this change when a file name is also given, and which parts exactly are base64-encoded?

[F13] Exactly which headers may appear in each part's header block, and which fixture file defines the expected output? May the Content-Type value carry any parameters? What exact Content-Type header must a plain string field produce?

[F15] How exactly should the MIME type be inferred from a file name: which function should be called, and how should it be referenced (in terms of when the lookup is bound)? How must any exception raised by it be handled?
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

Give one entry for every question id: D1, F2, F3, F5, F6, F7, F10, F11, F12, F13, F15.
