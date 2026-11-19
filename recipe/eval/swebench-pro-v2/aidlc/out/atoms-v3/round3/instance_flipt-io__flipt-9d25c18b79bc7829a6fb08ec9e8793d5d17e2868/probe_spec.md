# Title: OFREP single-flag evaluation and structured responses are missing


## Description
The feature-flag service lacks a working OFREP-style path to evaluate one boolean or variant flag and return a normalized result with key, variant, value, reason, and metadata. Clients also need predictable failures for a missing flag key, invalid input, a flag that does not exist, and authentication or authorization problems. Evaluation must respect the namespace from inbound metadata when present and otherwise use a default namespace. Optional request context attributes must be forwarded to evaluation without being dropped or changed.

## Requirements
- Each request must target one flag through a non-empty flag key. When the request's flag key is empty, the OFREP single-flag evaluation method must return the error for a missing flag key.

- The request may carry an optional context map of `string` to `string`. Every supplied pair must be forwarded to evaluation unchanged. A request whose context map is absent or empty must be evaluated and must return an evaluated flag.

- Within the context map, the value stored under the key `targetingKey` must be used as the entity that evaluation targets. A request whose context map holds no `targetingKey` must be evaluated and must return an evaluated flag.

- The evaluation namespace must be the `x-flipt-namespace` value of the inbound metadata. When the inbound metadata carries no `x-flipt-namespace` value, the namespace must be `default`.

- A successful response must always carry the flag key, reason, variant, value, and metadata. The key must equal the evaluated flag key. The metadata must be a non-nil struct when it carries no entries.

- For a boolean flag, the response variant must be `"true"` or `"false"` and the response value must be the boolean outcome. For a variant flag, the response variant and value must both be the selected variant key as a string, and must both be the empty string when evaluation selects no variant.

- The internal default-evaluation reason must map to the OFREP default reason, the internal flag-disabled reason must map to the OFREP disabled reason, and the internal match reason must map to the OFREP targeting-match reason.

- Errors returned by the bridge must be mapped by the OFREP single-flag evaluation method to OFREP error constructors with these correspondences: an invalid error and a validation error produce the bad-request error carrying the request's flag key; a not found error produces the flag-not-found error carrying the request's flag key; an unauthenticated error produces the unauthenticated error with no arguments; an unauthorized error produces the unauthorized error with no arguments.

- The errors returned by those constructors must carry a gRPC status code: the missing-flag-key error and the bad-request error must use `codes.InvalidArgument`; the flag-not-found error must use `codes.NotFound` and its message must contain the flag key it was called with; the unauthenticated error must use `codes.Unauthenticated`; the unauthorized error must use `codes.PermissionDenied`.

- The OFREP server constructor `New` must take a logger, a cache configuration, and an evaluation bridge as three positional parameters in that order, and must return `*Server`.

- The evaluation server must implement the OFREP bridge entry point, which evaluates the flag named by the input in the input's namespace using the input's context, according to the flag's type. The returned flag key must equal the flag key it was given, and the returned reason must be the reason produced by evaluation. For a boolean flag, the returned variant must be `"true"` or `"false"` and the returned value must be the boolean outcome. For a variant flag, the returned variant and value must both be the selected variant key.
