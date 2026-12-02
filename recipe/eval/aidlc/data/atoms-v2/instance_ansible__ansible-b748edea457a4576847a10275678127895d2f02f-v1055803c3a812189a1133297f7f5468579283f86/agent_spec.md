# Title
Lack of a public helper to build `multipart/form-data` request bodies

# Description
The shared URL utilities module does not expose a function to assemble a `multipart/form-data` request body from a mapping of form entries. Callers that need to send a `multipart/form-data` payload have no shared public surface that returns the `Content-Type` header (including the `boundary`) together with the prepared byte-string body.

The helper is not available to return a tuple whose first element is a `multipart/form-data` value with a `boundary`.
Input validation is not available either: invalid input types do not raise `TypeError`. When an explicit MIME type is omitted and the type cannot be guessed, `application/octet-stream` is not applied as a fallback.

## Requirements
- The helper must return a tuple whose first element is a string parsable as `multipart/form-data` with a non-empty `boundary` parameter, and whose second element `body` is a byte-string containing the assembled multipart payload.

- Each MIME part in the returned `body` must carry `Content-Disposition: form-data; name="<field>"`, adding a parameter carrying the file's basename when the field provides a file name.

- For a sub-mapping field that names a file but provides no inline payload, the part payload must be read from the file on disk and the part must include `Content-Transfer-Encoding: base64` together with the corresponding `Content-Type` header.

- The helper must raise `TypeError` when any value in the input mapping is neither a string nor a mapping (for example, when a value is `None`).

- When a sub-mapping field omits an explicit MIME type and the MIME type cannot be inferred (either because guessing the type returns `None` or because it raises an exception), the corresponding MIME part in `body` must carry `Content-Type: application/octet-stream`.

- Within each individual MIME part, the headers MUST appear in this exact order: when a Content-Transfer-Encoding header applies to that part it comes first, followed by the Content-Type header, followed by the Content-Disposition header.

- Base64-encoded part payloads MUST be line-wrapped at 76 characters per line (per RFC 2045); a single unwrapped line is NOT acceptable.

- The overall assembled body MUST be byte-identical (after boundary substitution) to the multipart body produced by Python's standard-library email.mime.multipart.MIMEMultipart('form-data') serialized with email.policy.HTTP on Python 3, including its default `===============N==` boundary format.

- Parts whose payload is supplied inline are emitted as raw bytes with no Content-Transfer-Encoding header, even when a file name is also given; only parts read from disk are base64-encoded.

- A sub-mapping that provides an inline payload but neither a file name nor an explicit MIME type must produce `Content-Type: application/octet-stream`, not `text/plain`.
