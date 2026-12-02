You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Limited Extensibility and Standardization in Audit Log Sinking Mechanism


## Description
Flipt's configuration has no audit section, so a configuration cannot enable a log file audit sink, set its destination file or tune how audit events are buffered, and invalid audit settings are not rejected when the configuration loads. Flipt also has no audit event type and no pluggable sink abstraction, so audit events cannot travel through the OpenTelemetry span pipeline to external destinations, and successful create, update and delete operations on flags, variants, distributions, segments, constraints, rules and namespaces produce no audit event.

## Requirements
- The configuration's `Config` struct must carry an `Audit` field of type `AuditConfig`, where `AuditConfig` carries `Sinks` of type `SinksConfig` and `Buffer` of type `BufferConfig`, `SinksConfig` carries `LogFile` of type `LogFileSinkConfig`, `LogFileSinkConfig` carries a boolean `Enabled` and a string `File`, and `BufferConfig` carries an integer `Capacity` and a `FlushPeriod` of type `time.Duration`.

- When a configuration is loaded, the audit settings must be read from the keys `audit.sinks.log.enabled`, `audit.sinks.log.file`, `audit.buffer.capacity` and `audit.buffer.flush_period`.

- A package named `audit`, imported as `go.flipt.io/flipt/internal/server/audit`, must provide an `Event` struct with `Version` and `Metadata` fields and a `Metadata` struct with `Type`, `Action` and `IP` fields.

- The `audit` package must provide a `Sink` interface whose methods are `SendAudits`, which receives a `[]Event` and returns an `error`, `Close`, which returns an `error`, and the `String` method of `fmt.Stringer`, so that any type with those three methods is a sink.

- When a span that carries an event whose attributes come from the audit event is exported through the sink span exporter, each configured sink must receive, through `SendAudits`, an event with the same `Version` and `Metadata` as the recorded one, whatever name the span event was given.

- The gRPC middleware package that provides `ValidationUnaryInterceptor` must also provide an `AuditUnaryInterceptor` function that takes a logger and returns a `grpc.UnaryServerInterceptor`.

- When a create, update or delete call for a flag, variant, distribution, segment, constraint, rule or namespace completes without error, `AuditUnaryInterceptor` must return the handler's response and record one audit event on the span carried by the call's context, so that exporting that span through the sink span exporter calls `SendAudits` on each configured sink exactly once.

- The `Config` struct in `internal/config/config.go` must include an `Audit AuditConfig` field. The `AuditConfig` struct (in `internal/config/audit.go`) must contain `Sinks SinksConfig` and `Buffer BufferConfig` fields.

- `SinksConfig` must contain a `LogFile LogFileSinkConfig` field. `LogFileSinkConfig` must have `Enabled bool` and `File string` fields. `BufferConfig` must have `Capacity int` and `FlushPeriod time.Duration` fields.

- The audit configuration must be read from the following observable YAML/ENV configuration keys, which are independent of the Go field names: `audit.sinks.log.enabled` (bool), `audit.sinks.log.file` (path string), `audit.buffer.capacity` (int), and `audit.buffer.flush_period` (duration string, e.g. `2m`). The log-file sink lives under the key `log` (not `logfile`) and the flush-period key is `flush_period` (not `flushperiod` or `flushPeriod`), so configuration parsing must map the `LogFile` and `FlushPeriod` fields to those keys rather than to the default lowercased field names. The equivalent environment variables use the repository's standard `FLIPT_` prefix with underscore separators (e.g. `FLIPT_AUDIT_SINKS_LOG_ENABLED`, `FLIPT_AUDIT_BUFFER_FLUSH_PERIOD`).

- Default values for the `Audit` configuration must be applied at configuration load-time (before validation runs), so that loading a YAML/ENV configuration that omits the entire `audit` section still yields the defaults. Defaults must apply unconditionally — they must not be gated on `Sinks.LogFile.Enabled` or on the presence of the `audit` key in the configuration source.

- An `Event` struct must be defined with fields `Version string`, `Metadata Metadata`, and `Payload interface{}`. The `Metadata` struct must include `Type` and `Action` fields and an `IP string` field.

- `Event` must have a `Valid() bool` method.

- The event constructor must construct an Event with a fixed version string.

- The sink-backed span exporter must decode audit events from the attributes of span events (added via `span.AddEvent`, using the attributes produced from the `Event`); any decoded event that satisfies `Valid()` must be dispatched to every configured sink via `SendAudits`. Audit events are identified only by their attribute keys, never by the span event's name (which callers may set to any string), so the exporter must not filter, gate, or skip events based on the event name.

- `AuditUnaryInterceptor`, which takes a logger and returns a `grpc.UnaryServerInterceptor`, must be defined in package `grpc_middleware` at `internal/server/middleware/grpc/middleware.go` (alongside the existing gRPC interceptors such as `ValidationUnaryInterceptor` and `CacheUnaryInterceptor`). It must, upon successful handling of a mutating RPC call (create/update/delete for flag, variant, distribution, segment, constraint, rule, namespace), construct exactly one `audit.Event` via the event constructor with the corresponding `Type`/`Action` values and attach it to the active OpenTelemetry span using `span.AddEvent` with the event's attributes. Non-mutating or unrelated requests must not emit an audit event.

## New Interfaces
No new interfaces are introduced.

- Path: `internal/server/audit/audit.go`

- Name: `Sink`

- Type: interface

- Input: N/A

- Output: N/A

- Description: Pluggable audit destination. Declares `SendAudits([]Event) error` and `Close() error`, and embeds `fmt.Stringer`, so new destinations can be added without changing event generation.
</change_description>

<questions>
[D7] How are the kind-of-resource and kind-of-operation values in the event metadata represented in code, and what are the exact names of the typed constants (for example, the one for flags and the one for creation operations)?

[D8] What is the exact name and full signature of the event constructor, including its parameter types and return type?

[D9] What is the exact name and signature of the method on the recorded-event type that encodes the event into a form that can be attached to OpenTelemetry spans, and what does it return?

[D12] What exact type does the activity-recording package provide for exporting recorded events through the OpenTelemetry span pipeline? Is it an interface or a concrete type, and what is its full method set with exact signatures? How does it relate to the OpenTelemetry SDK's span exporter type?

[D13] What is the exact name and signature of the constructor that builds the destination-backed span exporter, including its parameter types? What static type does it return?

[F1] When a configuration contains no activity-recording values, what default value does each setting take: the file destination's enabled flag, its file path, the buffer capacity and the buffer flush period?

[F3] What should happen when the configuration enables the file-based recording destination but sets no file path? Give the exact error message.

[F4] What is the valid range for the buffer capacity setting, and what exact error message is returned when the value falls outside it?

[F5] What is the valid range for the buffer flush period setting, and what exact error message is returned when the value falls outside it?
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

Give one entry for every question id: D7, D8, D9, D12, D13, F1, F3, F4, F5.
