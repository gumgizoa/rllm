# Title: Limited Extensibility and Standardization in Audit Log Sinking Mechanism


## Description
Flipt's configuration has no audit section, so a configuration cannot enable a log file audit sink, set its destination file or tune how audit events are buffered, and invalid audit settings are not rejected when the configuration loads. Flipt also has no audit event type and no pluggable sink abstraction, so audit events cannot travel through the OpenTelemetry span pipeline to external destinations, and successful create, update and delete operations on flags, variants, distributions, segments, constraints, rules and namespaces produce no audit event.

## Requirements
- A package named `audit`, imported as `go.flipt.io/flipt/internal/server/audit`, must provide the audit event type.

- When a create, update or delete call for a flag, variant, distribution, segment, constraint, rule or namespace completes without error, the audit unary interceptor must return the handler's response and record one audit event on the span carried by the call's context, so that exporting that span through the sink span exporter delivers the event to each configured sink exactly once.

- The equivalent environment variables for the audit configuration keys use the repository's standard `FLIPT_` prefix with underscore separators (e.g. `FLIPT_AUDIT_SINKS_LOG_ENABLED`, `FLIPT_AUDIT_BUFFER_FLUSH_PERIOD`).

- Default values for the audit configuration must be applied at configuration load-time (before validation runs), so that loading a YAML/ENV configuration that omits the entire `audit` section still yields the defaults. Defaults must apply unconditionally — they must not be gated on `Sinks.LogFile.Enabled` or on the presence of the `audit` key in the configuration source.

- The audit event type must have a `Valid() bool` method.

- The audit event constructor must construct an event with a fixed version string, carrying the given metadata and payload.

- Audit events are identified only by their attribute keys, never by the span event's name (which callers may set to any string), so the span exporter must not filter, gate, or skip events based on the event name.

- The audit unary interceptor must, upon successful handling of a mutating RPC call (create/update/delete for flag, variant, distribution, segment, constraint, rule, namespace), construct exactly one audit event via the event constructor with the corresponding type/action typed constants and attach it to the active OpenTelemetry span using `span.AddEvent` with the event's attributes. Non-mutating or unrelated requests must not emit an audit event.

## New Interfaces
No new interfaces are introduced.

- Path: `internal/server/audit/audit.go`

- Description: Pluggable audit destination, so new destinations can be added without changing event generation.
