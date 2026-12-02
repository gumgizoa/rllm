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
