You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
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
</change_description>

<questions>
[D1] What is the exact name of the protobuf-generated request message for evaluating one OFREP flag? In which generated Go file does it live, and what are its exported fields and their Go types?

[D2] What is the exact name of the protobuf-generated message that represents the result of an OFREP flag evaluation? In which generated Go file does it live, what interface does it implement, and what are its exported fields and their exact Go types?

[D3] What is the exact name of the enumeration type used for the reason in the OFREP evaluation result? Which values must it include, and what are the exact exported Go constant names for those values?

[D4] What is the exact name, receiver and file location of the OFREP server's single-flag evaluation method? What is its full Go signature, including parameters and return types?

[D5] In which file should the OFREP error constructors live? What are the exact names and Go signatures of the constructors for each case: missing flag key, bad request, flag not found, unauthenticated and unauthorized?

[D7] What is the exact name and file location of the input type the OFREP server passes to the evaluation bridge? What are its exported fields and their Go types?

[D8] What is the exact name and file location of the output type the evaluation bridge returns to the OFREP server? What are its exported fields and their exact Go types?

[D9] What is the exact name and file location of the interface the OFREP server uses to evaluate flags through the bridge? What is the exact name and signature of the method it declares?

[D10] Where and how does the evaluation server implement the OFREP bridge entry point? Give the file path, receiver type, method name, and full Go signature with parameter and return types.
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

Give one entry for every question id: D1, D2, D3, D4, D5, D7, D8, D9, D10.
