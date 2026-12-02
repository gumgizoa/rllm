# Title: OFREP single-flag evaluation and structured responses are missing


## Description
The feature-flag service lacks a working OFREP-style path to evaluate one boolean or variant flag and return a normalized result with key, variant, value, reason, and metadata. Clients also need predictable failures for a missing flag key, invalid input, a flag that does not exist, and authentication or authorization problems.

## Requirements
- Each request must target one flag through a non-empty flag key. When the request's flag key is empty, the single-flag evaluation method must return the error produced by the missing-flag-key error constructor called with no arguments.

- Errors returned by the bridge must be mapped by the single-flag evaluation method to OFREP error constructors with these correspondences: an invalid error and a validation error produce the bad-request error constructor called with the request's flag key and the error; a not found error produces the flag-not-found error constructor called with the request's flag key; an unauthenticated error produces the unauthenticated error constructor with no arguments; an unauthorized error produces the unauthorized error constructor with no arguments.
