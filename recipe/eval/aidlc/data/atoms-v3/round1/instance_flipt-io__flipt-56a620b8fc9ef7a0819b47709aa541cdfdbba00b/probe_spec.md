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
