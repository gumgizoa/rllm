You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Audit events cannot be delivered to external systems


## Description
Currently, audit events are limited to local outputs and cannot be reliably delivered to external systems, making it harder to integrate audit activity with external monitoring workflows. There is no way to configure an HTTP endpoint (a webhook) as an audit sink, and the audit sink contract carries no request context that a network delivery could honour.

## Requirements
- When the exporter forwards a batch of events, it must pass its own context through to the batch-send method on every registered sink.

- Checked-in helper implementations of the sink contract that are not part of the production build and still carry the previous signature of the batch-send method must be left untouched and must not be treated as the contract; a compile error in those files while the contract changes is expected.

- When the endpoint answers with HTTP 200, the webhook client's single-event send method must return no error.

- The audit configuration should carry a webhook sink whose settings are surfaced on the loaded value as `Enabled`, `URL`, `MaxBackoffDuration`, and a signing secret field.

- Note on existing checked-in tests: some checked-in tests may still implement the audit sink contract with a batch-send method that takes no leading `context.Context`. Those checked-in tests are updated by the grading harness and are not the contract, so they must be left untouched and their current signature must not be treated as a constraint. Implement strictly per the requirements above, even where checked-in code outside the source tree still implements the previous signature and would not compile against the new one.

## New Interfaces
No new interfaces are introduced.

- Path: `internal/config/audit.go`

- Name: `WebhookSinkConfig`

- Type: struct

- Input: NA

- Output: NA

- Description: Config struct for webhook sink with URL, signing secret and backoff duration fields.

- Description: Constructor for the webhook HTTP client that returns a new client with default 5s timeout and 15s max backoff.
</change_description>

<questions>
[R2] Under which exact configuration key path is the webhook audit sink configured, what are the exact configuration keys for each of its settings (and which of them are optional), and which decoding formats must this configuration support?

[F1] What are the default values of the webhook sink's enabled flag and its maximum backoff duration when the configuration does not mention the webhook at all?

[F2] What validation must happen when the webhook sink is enabled but no target URL is provided, and what exact error message must loading the configuration return in that case?

[D2] What is the exact name of the audit sink interface (including its package), and what is the exact new signature of its batch-send method, including argument order and types? Which sink implementations must be updated to match it?

[D3] In which package and in which exact files should the new webhook HTTP client and the webhook audit sink be placed?

[D4] What are the exact name of the webhook client type, the exact name and full signature of its constructor (parameters, variadic options and return type), the name and kind of the option type used to configure it, and the exact name and signature of the option function that overrides the maximum retry backoff duration?

[D5] What is the exact name and full signature (parameters and return type) of the webhook client's method that sends a single audit event?

[F5] How should the webhook client build the HTTP request for a single event: which HTTP method, what body encoding, which target, and which content-type header name and value must be set?

[F6] How should outgoing webhook requests be signed: what exact header name carries the signature, which algorithm and encoding are used to compute it and over what data, and when is the header included or omitted?

[F8] What must the webhook client's single-event send do when the request fails or the endpoint does not answer with the expected success status: what retry strategy applies, when does it stop, and what is the exact format of the returned error message (including how the URL and duration are rendered)?

[F9] How must the webhook sink's batch-send method deliver the events of a batch, how are delivery errors handled across the batch, and what does it return when all deliveries succeed?

[F10] Besides the batch-send method, which other methods must the webhook sink implement to satisfy the sink contract, and what exactly must each return?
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

Give one entry for every question id: R2, F1, F2, D2, D3, D4, D5, F5, F6, F8, F9, F10.
