# Title: Limited Extensibility and Standardization in Audit Log Sinking Mechanism


## Description
Flipt's configuration has no audit section, so a configuration cannot enable a log file audit sink, set its destination file or tune how audit events are buffered, and invalid audit settings are not rejected when the configuration loads. Flipt also has no audit event type and no pluggable sink abstraction, so audit events cannot travel through the OpenTelemetry span pipeline to external destinations, and successful create, update and delete operations on flags, variants, distributions, segments, constraints, rules and namespaces produce no audit event.

## Requirements
- The configuration's `Config` struct must carry an `Audit` field of type `AuditConfig`, where `AuditConfig` carries `Sinks` of type `SinksConfig` and `Buffer` of type `BufferConfig`.

- When the buffer capacity is below 2 or above 10, loading the configuration must fail with the error "buffer capacity below 2 or above 10".

- When the flush period is below 2 minutes or above 5 minutes, loading the configuration must fail with the error "flush period below 2 minutes or greater than 5 minutes".

- A package named `audit`, imported as `go.flipt.io/flipt/internal/server/audit`, must provide an `Event` struct with `Version` and `Metadata` fields and a `Metadata` struct with `Type`, `Action` and `IP` fields.

- The event returned by the event constructor must have a `DecodeToAttributes` method that returns the event encoded as a slice of OpenTelemetry attribute key values.

- The `audit` package must provide a `Sink` interface whose methods are `SendAudits`, which receives a `[]Event` and returns an `error`, `Close`, which returns an `error`, and the `String` method of `fmt.Stringer`, so that any type with those three methods is a sink.

- The `audit` package must provide an `EventExporter` interface that includes the methods of the OpenTelemetry SDK span exporter, so that an `EventExporter` value, or a struct that embeds one, can be registered as a span exporter, and a `NewSinkSpanExporter` function that takes a `*zap.Logger` and a `[]Sink` and returns an `EventExporter`.

- When a span that carries an event whose attributes come from `DecodeToAttributes` is exported through the exporter returned by `NewSinkSpanExporter`, each configured sink must receive, through `SendAudits`, an event with the same `Version` and `Metadata` as the recorded one, whatever name the span event was given.

- The `Config` struct in `internal/config/config.go` must include an `Audit AuditConfig` field. The `AuditConfig` struct (in `internal/config/audit.go`) must contain `Sinks SinksConfig` and `Buffer BufferConfig` fields.

- Default values for the `Audit` configuration must be applied at configuration load-time (before validation runs), so that loading a YAML/ENV configuration that omits the entire `audit` section still yields the defaults. Defaults must apply unconditionally — they must not be gated on whether the log file sink is enabled or on the presence of the `audit` key in the configuration source.

- Validation must reject buffer capacity below 2 or above 10 with error "buffer capacity below 2 or above 10", and flush period below 2 minutes or greater than 5 minutes with error "flush period below 2 minutes or greater than 5 minutes".

- An `Event` struct must be defined with fields `Version string`, `Metadata Metadata`, and `Payload interface{}`. The `Metadata` struct must include `Type` and `Action` fields and an `IP string` field.

- `Event` must have a `DecodeToAttributes() []attribute.KeyValue` method that encodes the event into OpenTelemetry attributes, and a `Valid() bool` method.

- The event constructor must construct an Event with a fixed version string.

- The `EventExporter` returned by `NewSinkSpanExporter(logger *zap.Logger, sinks []Sink)` must decode audit events from the attributes of span events (using the attributes produced by `Event.DecodeToAttributes`); any decoded event that satisfies `Valid()` must be dispatched to every configured sink via `SendAudits`. Audit events are identified only by their attribute keys, never by the span event's name (which callers may set to any string), so the exporter must not filter, gate, or skip events based on the event name.

- Non-mutating or unrelated requests must not emit an audit event.

## New Interfaces
No new interfaces are introduced.

- Path: `internal/server/audit/audit.go`

- Name: `Sink`

- Type: interface

- Input: N/A

- Output: N/A

- Description: Pluggable audit destination. Declares `SendAudits([]Event) error` and `Close() error`, and embeds `fmt.Stringer`, so new destinations can be added without changing event generation.

- Name: `EventExporter`

- Description: Interface (not a concrete struct) whose method set is the method set of `trace.SpanExporter` (`ExportSpans(ctx context.Context, spans []trace.ReadOnlySpan) error` and `Shutdown(ctx context.Context) error`) together with `SendAudits([]Event) error`, so that an `EventExporter` value is itself a valid `trace.SpanExporter`.

- Name: `NewSinkSpanExporter`

- Type: function

- Input: `logger *zap.Logger, sinks []Sink`

- Output: `EventExporter`

- Description: Constructs the sink-backed span exporter and returns it as the `EventExporter` interface static type (not a pointer to a struct), so callers can embed `EventExporter` as an anonymous field on their own types and assign the result directly to that field.
