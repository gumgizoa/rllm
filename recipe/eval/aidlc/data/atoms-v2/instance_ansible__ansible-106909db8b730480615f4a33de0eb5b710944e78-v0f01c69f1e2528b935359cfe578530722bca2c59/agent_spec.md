## Title: No option to control multipart encoding type in URI module


### Description
When using the URI module with form-multipart, the multipart body payload is always encoded as base64 without any option to change this encoding. Some platforms don't correctly handle base64-encoded multipart data. When uploading to OpenSearch using form-multipart, the operation fails because OpenSearch can't properly process base64-encoded content. The same upload works with curl.

## Requirements
- When a file's mapping value does not specify an encoding type, `prepare_multipart` must encode that file using `'base64'`.

- The new encoding-selection function must support `'base64'` and a 7-or-8-bit encoding type as valid encoding types.

- The encoding-selection function must raise a `ValueError` when called with an unsupported encoding type.

- Encoding (default base64, or the per-file encoding type) applies only to parts whose data is read from `filename`; parts supplied via `content` remain unencoded as before.

- The encoding-selection function must return a callable that takes a single `Message` (from `email.message`) whose payload has already been set and mutates that message in place; its return value is not used.

- For parts whose data is read from `filename`, the emitted headers must appear in the order: the transfer-encoding header, `Content-Type`, `Content-Disposition`.
