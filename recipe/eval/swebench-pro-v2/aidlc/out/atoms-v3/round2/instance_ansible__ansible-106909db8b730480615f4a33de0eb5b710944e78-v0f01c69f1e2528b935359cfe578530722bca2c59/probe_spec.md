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
