# Title: OFREP single-flag evaluation and structured responses are missing


## Description
The feature-flag service lacks a working OFREP-style path to evaluate one boolean or variant flag and return a normalized result with key, variant, value, reason, and metadata. Clients also need predictable failures for a missing flag key, invalid input, a flag that does not exist, and authentication or authorization problems.

## Requirements
- The OFREP server must introduce protobuf messages named `EvaluateFlagRequest` and `EvaluatedFlag`. `EvaluateFlagRequest` must carry exported fields `Key` (`string`) and `Context` (`map[string]string`). `EvaluatedFlag` must implement `proto.Message` and must carry exported fields `Key` (`string`), `Reason` (`EvaluateReason`), `Variant` (`string`), `Metadata` (`*structpb.Struct`), and `Value` (`*structpb.Value`).

- The OFREP server must expose a method `EvaluateFlag` that accepts an `*ofrep.EvaluateFlagRequest`, evaluates a single flag through the evaluation bridge, and returns an `*ofrep.EvaluatedFlag` carrying `Key`, `Reason`, `Variant`, `Value`, and `Metadata`.

- Each request must target one flag through a non-empty `Key`. When `EvaluateFlagRequest.Key` is empty, `EvaluateFlag` must return the error produced by `NewTargetingKeyMissing()` called with no arguments.

- A successful response must always carry `Key`, `Reason`, `Variant`, `Value`, and `Metadata`. `Key` must equal the evaluated flag key. `Metadata` must be a non-nil struct when it carries no entries.

- `Reason` must be a value of an enumeration named `EvaluateReason` whose values include `DISABLED`, `TARGETING_MATCH`, and `DEFAULT`, exported as `EvaluateReason_DISABLED`, `EvaluateReason_TARGETING_MATCH`, and `EvaluateReason_DEFAULT`. The internal default-evaluation reason must map to `DEFAULT`, the internal flag-disabled reason must map to `DISABLED`, and the internal match reason must map to `TARGETING_MATCH`.

- Errors returned by the bridge must be mapped by `EvaluateFlag` to OFREP error constructors with these correspondences: an invalid error and a validation error produce `NewBadRequestError(key, err)` carrying the request's flag key; a not found error produces `NewFlagNotFoundError(key)` carrying the request's flag key; an unauthenticated error produces `NewUnauthenticatedError()` with no arguments; an unauthorized error produces `NewUnauthorizedError()` with no arguments.

- The errors returned by those constructors must carry a gRPC status code: `NewTargetingKeyMissing` and `NewBadRequestError` must use `codes.InvalidArgument`; `NewFlagNotFoundError` must use `codes.NotFound` and its message must contain the flag key it was called with; `NewUnauthenticatedError` must use `codes.Unauthenticated`; `NewUnauthorizedError` must use `codes.PermissionDenied`.

- The OFREP server must introduce an evaluation bridge output type named `EvaluationBridgeOutput` with exported fields `FlagKey` (`string`), `Reason` (`rpcevaluation.EvaluationReason`), `Variant` (`string`), and `Value` (`any`).

- The OFREP server must introduce a `Bridge` interface whose method `OFREPEvaluationBridge` accepts `ctx context.Context` and the evaluation bridge input and returns `(EvaluationBridgeOutput, error)`.

- The OFREP server must introduce `EvaluateFlag` with input `ctx context.Context, r *ofrep.EvaluateFlagRequest` and output `(*ofrep.EvaluatedFlag, error)`, and must introduce the error constructors `NewTargetingKeyMissing`, `NewBadRequestError`, `NewFlagNotFoundError`, `NewUnauthenticatedError`, and `NewUnauthorizedError` used by that method.

- `EvaluatedFlag` must be a protobuf message that implements `proto.Message`.

## New Interfaces
N/A

- Path: `rpc/flipt/ofrep/ofrep.pb.go`

- Name: `EvaluateFlagRequest`

- Type: struct

- Input: N/A

- Output: N/A

- Description: Protobuf-generated request for evaluating one OFREP flag. Exported fields: `Key` (`string`), `Context` (`map[string]string`).

- Name: `EvaluatedFlag`

- Description: Protobuf-generated result of an OFREP flag evaluation. Exported fields: `Key` (`string`), `Reason` (`EvaluateReason`), `Variant` (`string`), `Metadata` (`*structpb.Struct`), `Value` (`*structpb.Value`).

- Path: the OFREP server package

- Name: `EvaluationBridgeOutput`

- Description: Output the evaluation bridge returns to the OFREP server. Exported fields: `FlagKey` (`string`), `Reason` (`rpcevaluation.EvaluationReason`), `Variant` (`string`), `Value` (`any`).

- Name: `Bridge`

- Type: interface

- Description: Dependency the OFREP server evaluates flags through. Declares the single method `OFREPEvaluationBridge`, which takes `ctx context.Context` and the evaluation bridge input and returns `(EvaluationBridgeOutput, error)`.

- Path: `internal/server/ofrep/evaluation.go`

- Name: `Server.EvaluateFlag`

- Type: method

- Input: `ctx context.Context, r *ofrep.EvaluateFlagRequest`

- Output: `(*ofrep.EvaluatedFlag, error)`

- Description: Evaluates one flag through the bridge and returns the normalized OFREP result.

- Path: `internal/server/ofrep/errors.go`

- Name: `NewTargetingKeyMissing`

- Type: function

- Output: `error`

- Description: Builds the error reported when a request carries no flag key.

- Name: `NewBadRequestError`

- Input: `key string, err error`

- Description: Builds the error reported when evaluation rejects the request as invalid, carrying the flag key and the underlying cause.

- Name: `NewFlagNotFoundError`

- Input: `key string`

- Description: Builds the error reported when the requested flag does not exist, carrying the flag key.

- Name: `NewUnauthenticatedError`

- Description: Builds the error reported when evaluation rejects the request as unauthenticated.

- Name: `NewUnauthorizedError`

- Description: Builds the error reported when evaluation rejects the request as unauthorized.
