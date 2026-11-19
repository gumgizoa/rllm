You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title
Lack of a public helper to build `multipart/form-data` request bodies

# Description
The URL handling module utilities do not expose a public function to assemble a `multipart/form-data` request body from a mapping of form entries. Callers that need to send a `multipart/form-data` payload have no shared public surface that returns the `Content-Type` header (including the `boundary`) together with the prepared byte-string body.

The helper is not available to accept a mapping whose values are either plain strings or sub-mappings describing a field via `filename`, `content`, and `mime_type`, and to return a tuple `(content_type, body)` where `content_type` is a `multipart/form-data` value with a `boundary`.
Input validation is not available either: invalid input types do not raise `TypeError`, and a mapping value that provides neither `filename` nor `content` does not raise `ValueError`. When `mime_type` is omitted and the type cannot be guessed, `application/octet-stream` is not applied as a fallback.

## Requirements
- The helper must accept a mapping whose values are either strings (treated as plain text form field values) or sub-mappings describing a form field via the keys `filename`, `content`, and `mime_type`.

- The helper must return a tuple `(content_type, body)` where `content_type` is a string parsable as `multipart/form-data` with a non-empty `boundary` parameter, and `body` is a byte-string containing the assembled multipart payload.

- Each MIME part in the returned `body` must carry `Content-Disposition: form-data; name="<field>"`, adding `; filename="<basename>"` when the field provides a `filename`.

- For a sub-mapping field that provides `filename` but no `content`, the part payload must be read from the file on disk and the part must include `Content-Transfer-Encoding: base64` together with the corresponding `Content-Type` header.

- The helper must raise `TypeError` when its argument is not a mapping (for example, when passed the string `"foo"`).

- The helper must raise `TypeError` when any value in the mapping is neither a string nor a mapping (for example, when passed `{"foo": None}`).

- The helper must raise `ValueError` when a sub-mapping value provides neither `filename` nor `content` (for example, when passed `{"foo": {}}`).

- When a sub-mapping field omits `mime_type` and the MIME type cannot be inferred (either because `mimetypes.guess_type` returns `None` or because it raises an exception), the corresponding MIME part in `body` must carry `Content-Type: application/octet-stream`.

- Within each individual MIME part, the headers MUST appear in this exact order: when a Content-Transfer-Encoding header applies to that part it comes first, followed by the Content-Type header, followed by the Content-Disposition header.

- Base64-encoded part payloads MUST be line-wrapped at 76 characters per line (per RFC 2045); a single unwrapped line is NOT acceptable.

- Parts whose payload is supplied inline via `content` are emitted as raw bytes with no Content-Transfer-Encoding header, even when `filename` is also given; only parts read from disk are base64-encoded.

- A sub-mapping that provides `content` but neither `filename` nor `mime_type` must produce `Content-Type: application/octet-stream`, not `text/plain`.

- Call `mimetypes.guess_type(filename)` through the `mimetypes` module at call time (not via a bound alias imported at module load), and treat any exception it raises as an unknown type.
</change_description>

<questions>
[D1] What is the exact name of the new multipart helper function? In which source file and importable module path must it be defined? What is its exact signature, including the parameter name and type annotation and the return type annotation?

[F2] How does the number of MIME parts in the returned body relate to the input fields, and in what order must the parts appear in the body?

[F11] What reference implementation or serialization must the overall assembled body match, and to what degree of exactness? Which boundary string format must be used?

[F13] Exactly which headers may appear in each part's header block, and which fixture file defines the expected output? May the Content-Type value carry any parameters? What exact Content-Type header must a plain string field produce?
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

Give one entry for every question id: D1, F2, F11, F13.
