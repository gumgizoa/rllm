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
