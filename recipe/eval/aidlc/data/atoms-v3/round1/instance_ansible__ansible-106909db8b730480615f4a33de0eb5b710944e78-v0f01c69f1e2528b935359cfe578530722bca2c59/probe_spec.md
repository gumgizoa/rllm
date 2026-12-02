## Title: No option to control multipart encoding type in URI module


### Description
When using the URI module with form-multipart, the multipart body payload is always encoded as base64 without any option to change this encoding. Some platforms don't correctly handle base64-encoded multipart data. When uploading to OpenSearch using form-multipart, the operation fails because OpenSearch can't properly process base64-encoded content. The same upload works with curl.

## Requirements
- When a file's mapping value does not specify an encoding type, `prepare_multipart` must encode that file using `'base64'`.

- The new encoder-selection function must support `'base64'` and `'7or8bit'` as valid encoding types.

- The new encoder-selection function must raise a `ValueError` when called with an unsupported encoding type.
