You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: OCI storage cannot authenticate against AWS ECR registries


## Description
Currently OCI storage can only authenticate against a registry with a username and a password written into configuration by hand, so bundles kept in an AWS ECR registry stay out of reach for anyone relying on the credentials their AWS environment already provides, and syncing stops once the token behind the stored credentials expires. Authentication settings that cannot work are accepted in silence.

## Requirements
- OCI storage authentication should carry a mode, with `static` keeping the present username and password behavior and `aws-ecr` drawing credentials from the ambient AWS environment, and only those two should count as valid.

- Loading should accept the AWS ECR mode with no credentials, and should leave authentication unset when none is given.

- An unrecognized mode should fail validation with exactly `oci authentication type is not supported`.

- OCI storage authentication configuration must support a `type` value with the supported authentication modes `static` and `aws-ecr`.

- When OCI authentication uses `type: aws-ecr`, configuration loading must not require username or password, and the resulting configuration must use the AWS ECR authentication mode.

- OCI storage configuration must also load successfully when no `authentication` block is provided.

- Configuration validation must reject unsupported OCI authentication types with the exact error message `oci authentication type is not supported`.

- Three OCI configuration example files must exist on disk at the exact paths `internal/config/testdata/storage/oci_provided_aws_ecr.yml`, `internal/config/testdata/storage/oci_provided_no_auth.yml`, and `internal/config/testdata/storage/oci_provided_invalid_auth.yml`. All three use the repository `some.target/repository/abundle:latest`, bundles directory `/tmp/bundles`, and a poll interval of 5 minutes.

- Loading `oci_provided_aws_ecr.yml` (whose `authentication` block sets `type: aws-ecr` and provides no username or password) must yield an OCI authentication whose type equals the AWS-ECR authentication mode with empty username and password. Loading `oci_provided_no_auth.yml` (which has no `authentication` block) must yield OCI storage with a nil authentication value. Loading `oci_provided_invalid_auth.yml` (whose `authentication` block sets `type: invalid`) must fail validation with the exact error `oci authentication type is not supported`.

- The authentication type's validity check must return `true` for `static` and `aws-ecr`, and `false` for unsupported or empty authentication type values.

- The general credential option function must support `static` authentication by producing credentials from the provided username and password, and support `aws-ecr` authentication by producing AWS ECR-backed credentials.

- Declare `github.com/aws/aws-sdk-go-v2/service/ecr` (and any needed sibling modules) as normal `require` entries in go.mod and import the real packages (e.g. `.../service/ecr/types`). Do NOT write local shims or `replace` directives: although your sandbox is offline, modules are fetched from the Go module proxy when the project is built and tested, so write the code against the real API from knowledge.

## New Interfaces
- Name: `WithStaticCredentials`

- Type: function

- Input: `user: string`, `pass: string`

- Output: a `containers.Option` for the OCI store options

- Description: Public function that creates an OCI store option using static registry credentials from the provided username and password.

- Name: `WithAWSECRCredentials`

- Type: function

- Input: NA

- Output: a `containers.Option` for the OCI store options

- Description: Public function that creates an OCI store option using AWS ECR-backed registry credential resolution.

- Name: `ECR.CredentialFunc`

- Type: method

- Input: `registry: string`

- Output: an ORAS credential function

- Description: Public method that returns the ECR credential resolver as an ORAS credential function for the provided registry.
</change_description>

<questions>
[D1] What is the exact name of the Go type that represents the OCI authentication mode, in which file is it defined, and what is the exact name and signature of its validity-check method?

[D2] What is the exact name of the general credential option function that selects credentials by authentication mode? What are its parameters, in order and with their types, and what does it return?

[F6] What should the general credential option function do when it is called with an authentication mode it does not recognize? What exact error message should it return, including how the message is built from the offending mode value?

[F7] After a successfully created credential option (for either supported mode) is applied to the OCI store options, what state must the store options' authentication field be in? What must that field return when it is invoked with an arbitrary registry string?

[F8] What should happen to the existing manifest version store option as part of this change?

[D6] Which public type provides AWS ECR-backed credential resolution and owns the CredentialFunc method? Give its exact name, its kind of declaration, and its package and file location.

[D9] How should the ECR type obtain authorization tokens from AWS in a way that can be substituted? Give the exact name, visibility and type of the field that holds the AWS ECR API dependency. Also give the exact name, package location and full method signature of the interface that field is typed with.

[D10] What is the exact name and full signature of the unexported helper method on the ECR type that performs the actual token retrieval against its injected AWS dependency?

[F9] Which steps should the public credential-resolving method of the ECR type perform, and in what order?

[F10] What should ECR credential resolution do when the ambient AWS environment provides no usable configuration or credentials?

[D11] What is the exact name of the error value used to report that the ECR token response contains no authorization data?

[F11] How should the ECR token-retrieval helper map each possible outcome of the AWS token request to its return values? Cover failures of the request, the various ways the response or token can be missing or malformed, and the success case. For each, say which specific error is returned, and on success how the username and password are extracted from the token.

[D12] What generated test double should exist for the AWS ECR API dependency interface? Give its exact file path, its type name and what it embeds or wraps, which methods it implements, the exact signature of its constructor, and the tool and command used to generate it.
</questions>

How to work:
- Investigate the repository: read the code around the change, existing similar features, naming and
  error conventions, configuration and registration patterns, documentation and existing tests. You may
  run read-only commands (search, list, print, git log, language tooling that does not write files).
- Do NOT implement the change and do NOT create, modify or delete any file in the repository. Scratch
  files may go only under /tmp/atom_probe/.
- There is no network access and the tests that will grade the change are not available.
- Answer from what the repository and the description show, as an engineer new to this project would.
  Do not rely on any memory you may have of this project's later versions or of this particular change
  (for example how the upstream project eventually implemented it). If an answer comes from such memory
  rather than from evidence in the repository, give it but set its basis to "recall".
- For every question give your best concrete answer, the exact form you would implement (exact names,
  signatures, file paths, messages, values, rules), even when you are not sure. Then say what it is based
  on and how confident you are.

When you are done, write /tmp/atom_probe/answers.json with the file editor tool, in exactly this
structure. Check that the file exists and parses as JSON (in a separate step), and only then finish:

{
  "answers": [
    {
      "question_id": "<id of the question>",
      "answer": "<your concrete answer>",
      "basis": "existing_code | visible_spec | convention | language_default | guess | recall",
      "evidence": "<files, lines or reasoning that support the answer>",
      "confidence": <number from 0 to 1>
    }
  ]
}

Give one entry for every question id: D1, D2, F6, F7, F8, D6, D9, D10, F9, F10, D11, F11, D12.
