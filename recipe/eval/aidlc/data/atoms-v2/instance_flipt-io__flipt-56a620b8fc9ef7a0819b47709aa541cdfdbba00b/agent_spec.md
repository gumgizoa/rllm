# Title: Audit events cannot be delivered to external systems


## Description
Currently, audit events are limited to local outputs and cannot be reliably delivered to external systems, making it harder to integrate audit activity with external monitoring workflows. There is no way to configure an HTTP endpoint (a webhook) as an audit sink, and the audit sink contract carries no request context that a network delivery could honour.

## Requirements
- When the webhook sink is turned on but no target URL is set, loading the configuration must fail with the error `url not provided`.

- When the exporter forwards a batch of events, it must pass its own context through to the batch-sending method on every registered sink.

- Checked-in helper implementations of the sink contract that are not part of the production build and still carry the previous batch-sending method signature must be left untouched and must not be treated as the contract; a compile error in those files while the contract changes is expected.

- A new package `webhook` under `internal/server/audit` must provide a webhook client.

- When a signing secret is configured, the webhook client must also send the header `x-flipt-webhook-signature` carrying the hex-encoded HMAC SHA256 of the JSON body computed with that secret; when the secret is empty, no such header is sent.

- When the endpoint answers with HTTP 200, the webhook client's send must return no error.

- When the request fails or the endpoint does not answer with HTTP 200, the webhook client must retry with exponential backoff until the maximum backoff duration is exhausted, and must then return an error whose message is `failed to send event to webhook url: <url> after <duration>`, where `<url>` is the configured target url and `<duration>` is the maximum backoff duration rendered as a Go `time.Duration` string.

- The same package must provide a webhook audit sink constructible through `NewSink` from a logger and any webhook client value, returning a value that satisfies the audit sink contract.

- The audit configuration should carry a webhook sink, surfaced on the loaded value as `Enabled`, `URL`, `MaxBackoffDuration`, and a signing secret field.

- Loading should fail with the error `url not provided` whenever the webhook is turned on but no target URL is set.

- The exporter should propagate its context to every registered sink when forwarding events.

- When a signing secret is configured, the webhook client should attach a webhook signature header named `x-flipt-webhook-signature` carrying the hex-encoded HMAC SHA256 of the JSON payload.

- On transient failures the webhook client should retry with exponential backoff bounded by the maximum backoff, and once that budget is exhausted it should return an error reading `"failed to send event to webhook url: https://respond.io/webhook after 5s"`.

- A webhook audit sink should be constructible through `NewSink` from a logger and any webhook client.

- Note on existing checked-in tests: some checked-in tests may still implement the audit sink contract with the previous batch-sending method signature. Those checked-in tests are updated by the grading harness and are not the contract, so they must be left untouched and their current signature must not be treated as a constraint. Implement strictly per the requirements above, even where checked-in code outside the source tree still implements the previous signature and would not compile against the new one.

## New Interfaces
No new interfaces are introduced.

- Path: `internal/server/audit/webhook/client.go`

- Name: `client`

- Type: file

- Description: HTTP client for sending audit events to a webhook URL with retry and signing support.

- Path: `internal/server/audit/webhook/webhook.go`

- Name: `webhook`

- Description: Audit sink implementation that forwards events to a configured webhook client.

- Path: `internal/config/audit.go`

- Name: `WebhookSinkConfig`

- Type: struct

- Input: NA

- Output: NA

- Description: Config struct for webhook sink with URL, signing secret and backoff duration fields.

- Name: `Client`

- Type: interface

- Description: Interface for sending a single audit event to a configured sink.

- Name: `Sink`

- Description: Struct that sends audit events to a configured webhook client.

- Name: `NewSink`

- Type: method

- Input: `logger *zap.Logger, webhookClient Client`

- Output: the audit sink contract

- Description: Constructor that returns a new webhook Sink.

- Description: Constructor that returns a new webhook HTTP client with default 5s timeout and 15s max backoff.
