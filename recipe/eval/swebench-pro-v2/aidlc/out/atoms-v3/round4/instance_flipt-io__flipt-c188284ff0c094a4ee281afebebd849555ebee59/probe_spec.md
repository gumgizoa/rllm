# Title: OCI storage cannot authenticate against AWS ECR registries


## Description
Currently OCI storage can only authenticate against a registry with a username and a password written into configuration by hand, so bundles kept in an AWS ECR registry stay out of reach for anyone relying on the credentials their AWS environment already provides, and syncing stops once the token behind the stored credentials expires. Authentication settings that cannot work are accepted in silence.

## Requirements
- OCI storage authentication should carry a mode, with `static` keeping the present username and password behavior and `aws-ecr` drawing credentials from the ambient AWS environment, and only those two should count as valid.

- Loading should read authentication given without a mode as static, should accept the AWS ECR mode with no credentials, and should leave authentication unset when none is given.

- An unrecognized mode should fail validation with exactly `oci authentication type is not supported`.

- Store options should hold registry credentials as a resolver answering per registry rather than as a fixed pair, so either supported mode should leave it able to serve any registry, while the manifest version option should keep behaving as it does.

- ECR resolution should retrieve an authorization token, and should fail when no AWS configuration can be loaded.

- OCI storage authentication configuration must support a `type` value with the supported authentication modes `static` and `aws-ecr`.

- When OCI authentication uses static credentials, existing username and password behavior must continue to work. When an `authentication` block provides `username` or `password` but omits `type`, configuration loading must materialize the resulting authentication's `Type` as the static authentication mode, so that a loaded config without an explicit `type` still reports as valid and passes validation (rather than being treated as an empty, unsupported authentication type).

- When OCI authentication uses `type: aws-ecr`, configuration loading must not require `username` or `password`, and the resulting configuration must use the AWS ECR authentication mode.

- OCI storage configuration must also load successfully when no `authentication` block is provided.

- Configuration validation must reject unsupported OCI authentication types with the exact error message `oci authentication type is not supported`.

- Three OCI configuration example files must exist on disk at the exact paths `internal/config/testdata/storage/oci_provided_aws_ecr.yml`, `internal/config/testdata/storage/oci_provided_no_auth.yml`, and `internal/config/testdata/storage/oci_provided_invalid_auth.yml`. All three use the repository `some.target/repository/abundle:latest`, bundles directory `/tmp/bundles`, and a poll interval of 5 minutes.

- Loading `oci_provided_aws_ecr.yml` (whose `authentication` block sets `type: aws-ecr` and provides no username or password) must yield an OCI authentication whose `Type` equals the AWS-ECR authentication mode with empty username and password. Loading `oci_provided_no_auth.yml` (which has no `authentication` block) must yield OCI storage with a nil authentication value. Loading `oci_provided_invalid_auth.yml` (whose `authentication` block sets `type: invalid`) must fail validation with the exact error `oci authentication type is not supported`.

- The authentication mode's validity check must return `true` for `static` and `aws-ecr`, and `false` for unsupported or empty authentication type values.

- `WithCredentials(kind, user, pass)` must support `static` authentication by producing credentials from the provided username and password, and support `aws-ecr` authentication by producing AWS ECR-backed credentials.

- Applying a successful credential option to `StoreOptions` must populate an internal credential-function-factory field on `StoreOptions` named `auth`, of shape `func(registry string) oras.land/oras-go/v2/registry/remote/auth.CredentialFunc`. After the option runs, that `auth` field must be non-nil, and invoking it with any registry string must return a non-nil `auth.CredentialFunc`.

- The ECR credential provider must return an error when AWS credentials cannot be loaded from the default AWS configuration chain.

- The `ECR` value must expose an internal (unexported) helper method with the exact signature `fetchCredential(ctx context.Context) (auth.Credential, error)` that performs the ECR token retrieval against its injected ECR API dependency. The public `ECR.Credential` method must reduce to loading AWS configuration, constructing the concrete ECR service from that config and storing it on the `ECR` value, then delegating to `fetchCredential`.

- Declare `github.com/aws/aws-sdk-go-v2/service/ecr` (and any needed sibling modules) as normal `require` entries in go.mod and import the real packages (e.g. `.../service/ecr/types`). Do NOT write local shims or `replace` directives: although your sandbox is offline, modules are fetched from the Go module proxy when the project is built and tested, so write the code against the real API from knowledge.

## New Interfaces
- Name: `WithStaticCredentials`

- Type: function

- Input: `user: string`, `pass: string`

- Output: `containers.Option[StoreOptions]`

- Description: Public function that creates an OCI store option using static registry credentials from the provided username and password.

- Name: `WithAWSECRCredentials`

- Type: function

- Input: NA

- Output: `containers.Option[StoreOptions]`

- Description: Public function that creates an OCI store option using AWS ECR-backed registry credential resolution.

- Path: `ecr.go` in the `ecr` package under `internal/oci`

- Name: `ECR`

- Type: struct

- Input: NA

- Output: NA

- Description: Public concrete type that provides AWS ECR-backed credential resolution for OCI registry authentication.

- Path: `ecr.go` in the `ecr` package under `internal/oci`

- Name: `ECR.CredentialFunc`

- Type: method

- Input: `registry: string`

- Output: `auth.CredentialFunc`

- Description: Public method that returns the ECR credential resolver as an ORAS credential function for the provided registry.

- Path: `ecr.go` in the `ecr` package under `internal/oci`

- Name: `ECR.Credential`

- Type: method

- Input: `ctx: context.Context`, `hostport: string`

- Output: `auth.Credential`, `error`

- Description: Public method that loads AWS configuration, resolves an ECR authorization token, and returns decoded registry credentials or a credential resolution error.
