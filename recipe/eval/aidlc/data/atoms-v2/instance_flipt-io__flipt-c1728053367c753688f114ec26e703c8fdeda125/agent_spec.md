# Title:

Add CUE-based validation of Flipt feature configuration YAML.

## Description:

Flipt feature configurations are expressed as YAML files (for example `features.yaml`), but there is currently no mechanism to check those files against the schema and constraints Flipt expects. As a result, invalid configurations may pass unnoticed until runtime, leading to errors that are harder to diagnose and resolve. Users cannot reliably confirm whether their configuration files adhere to the expected schema and value constraints before deployment.

## Actual Behavior:

When users provide YAML configuration files to Flipt, there is no way to validate them against a schema beforehand. Schema violations and invalid values (for example a rollout percentage outside the allowed range) are only discovered later during execution.

## Expected Behavior:

Flipt should embed a CUE schema describing the structure and constraints of feature configuration files and provide a core validation routine that compiles a YAML configuration against that schema. Validating a well-formed configuration should succeed with no error. Validating a configuration that violates a constraint should fail and surface the underlying CUE constraint-violation message verbatim, so detailed diagnostics (such as which field is out of bounds) are preserved for the caller.

## Requirements
- Each rule distribution must carry a `rollout` value constrained to the inclusive range 0 through 100, so that a rollout value outside this range is treated as a constraint violation.

- The new validation package must declare an unexported function with the exact signature `validate(b []byte, cctx *cue.Context) error`, where `cue.Context` comes from `cuelang.org/go/cue`: the YAML byte slice is the first parameter and the CUE context is the second, so the function is invoked as `validate(b, cctx)` with `b` of type `[]byte` and `cctx` of type `*cue.Context`.

- When the input YAML is well-formed and satisfies all schema constraints, `validate` must return `nil`.

- The `validate` function must preserve the original CUE validation error message verbatim, with no added prefix, suffix, newline, or other surrounding text, and the returned error must not be wrapped, joined, or replaced by any sentinel error.

- Test fixtures must be provided at `fixtures/valid.yaml` (a configuration that satisfies the schema) and `fixtures/invalid.yaml` (a configuration whose first flag has a first rule whose first distribution sets a rollout value outside the allowed range, violating the rollout constraint).

## New Interfaces
No new interfaces are introduced.
