You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: OFREP single-flag evaluation and structured responses are missing


## Description
The feature-flag service lacks a working OFREP-style path to evaluate one boolean or variant flag and return a normalized result with key, variant, value, reason, and metadata. Clients also need predictable failures for a missing flag key, invalid input, a flag that does not exist, and authentication or authorization problems.

## Requirements
- Each request must target one flag through a non-empty flag key. When the request's flag key is empty, the single-flag evaluation method must return the error produced by the missing-flag-key error constructor called with no arguments.

- Errors returned by the bridge must be mapped by the single-flag evaluation method to OFREP error constructors with these correspondences: an invalid error and a validation error produce the bad-request error constructor called with the request's flag key and the error; a not found error produces the flag-not-found error constructor called with the request's flag key; an unauthenticated error produces the unauthenticated error constructor with no arguments; an unauthorized error produces the unauthorized error constructor with no arguments.
</change_description>

<questions>
[R2] Besides the flag key, what other input may a single-flag evaluation request carry? Give its name and type. How must that input be passed on to evaluation, and what must happen when it is absent or empty?

[D1] What is the exact name of the protobuf-generated request message for evaluating one OFREP flag? In which generated Go file does it live, and what are its exported fields and their Go types?

[D2] What is the exact name of the protobuf-generated message that represents the result of an OFREP flag evaluation? In which generated Go file does it live, what interface does it implement, and what are its exported fields and their exact Go types?

[D3] What is the exact name of the enumeration type used for the reason in the OFREP evaluation result? Which values must it include, and what are the exact exported Go constant names for those values?

[D4] What is the exact name, receiver and file location of the OFREP server's single-flag evaluation method? What is its full Go signature, including parameters and return types?

[D5] In which file should the OFREP error constructors live? What are the exact names and Go signatures of the constructors for each case: missing flag key, bad request, flag not found, unauthenticated and unauthorized?

[D6] What is the exact name of the OFREP server constructor? Which parameters does it take, in what order, and what does it return?

[D7] What is the exact name and file location of the input type the OFREP server passes to the evaluation bridge? What are its exported fields and their Go types?

[D8] What is the exact name and file location of the output type the evaluation bridge returns to the OFREP server? What are its exported fields and their exact Go types?

[D9] What is the exact name and file location of the interface the OFREP server uses to evaluate flags through the bridge? What is the exact name and signature of the method it declares?

[D10] Where and how does the evaluation server implement the OFREP bridge entry point? Give the file path, receiver type, method name, and full Go signature with parameter and return types.

[F2] Which entry of the request's context attributes identifies the entity that evaluation targets? Give the exact key name. What must happen when the context does not contain that entry?

[F3] How is the namespace for evaluation determined? Which exact inbound metadata key is read, and what namespace is used when that metadata value is missing?

[F4] Which fields must a successful single-flag evaluation response always populate? What must the key field equal, and what must the metadata field be when there are no metadata entries?

[F5] In the single-flag evaluation response, how must the variant and value fields be populated for a boolean flag? How must they be populated for a variant flag, including when evaluation selects no variant?

[F6] How must the internal evaluation reasons (default evaluation, flag disabled, match) be mapped to the OFREP reason values in the response?

[F8] Which gRPC status code must each OFREP error constructor's error carry (missing flag key, bad request, flag not found, unauthenticated, unauthorized)? Are there any requirements on the error message contents?

[F9] What exactly must the evaluation server's bridge implementation do with the input it receives? What must each field of its returned output contain (flag key, reason, variant, value) for boolean flags and for variant flags?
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

Give one entry for every question id: R2, D1, D2, D3, D4, D5, D6, D7, D8, D9, D10, F2, F3, F4, F5, F6, F8, F9.
