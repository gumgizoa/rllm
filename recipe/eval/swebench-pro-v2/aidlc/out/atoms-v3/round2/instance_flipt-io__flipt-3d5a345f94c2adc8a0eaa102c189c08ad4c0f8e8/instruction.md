You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title
Make tracing sampling ratio and context propagators configurable

## Description
Flipt's tracing setup is hard-coded: it always samples every trace and always uses a fixed W3C TraceContext + Baggage propagator composition. Operators have no way to reduce trace volume by sampling only a fraction of requests, nor to choose which trace-context propagation formats are used. The tracing configuration block exposes no sampling ratio or `propagators` settings, so a configuration that contains them is neither validated nor honored, and the generated JSON configuration schema does not advertise them either.

In addition, the service-name and service-version attributes on the trace resource are produced through an outdated OpenTelemetry semantic-conventions API.

## Requirements
- The tracing configuration must hold the sampling ratio in a `SamplingRatio` field of type `float64`. When loading a configuration that omits it, the effective value must default to `1` (sample everything), and the loaded value must be carried through on the tracing configuration.

- Loading a configuration whose sampling ratio is less than 0 or greater than 1 must fail with an error whose message is exactly `sampling ratio should be a number between 0 and 1`, with no prefix added.

- The tracing configuration must support a `propagators` setting, held in a `Propagators []TracingPropagator` field. When loading a configuration that omits it, the effective value must default to exactly the list of the TraceContext propagator followed by the Baggage propagator, in that order.

- The configuration package must declare an exported, string-based named type `TracingPropagator`, so a propagator name is written directly as one of the elements of the `propagators` list.

- Loading a configuration containing any propagator name other than the accepted ones must fail with an error whose message is exactly `invalid propagator option: <name>`, where `<name>` is the offending value, with no prefix added.

- The `propagators` list must also load from the environment variable `FLIPT_TRACING_PROPAGATORS`, written as a space-separated list of names, and is validated the same way as when it comes from a file.

- A configuration file that explicitly sets the sampling ratio (for example to `0.5`) or that sets `propagators` must load successfully and reflect those values in the resulting tracing configuration.

- The tracer provider constructor must sample traces using a trace-ID ratio sampler driven by the tracing configuration's `SamplingRatio`, rather than always sampling. A `SamplingRatio` of `0` is valid and means no trace is sampled; the provider must not substitute the default of `1` for a zero value.

- The global OpenTelemetry text-map propagator must be constructed from the configured `propagators` list, instead of being fixed to TraceContext and Baggage, and the gRPC server setup must install it whether or not tracing is enabled. Each accepted name must select the standard OpenTelemetry propagator known by that name, where the B3 names select the single-header B3 format and the multi-header B3 format respectively. New Go module dependencies for propagator implementations may be added as ordinary module requirements, without vendoring or replace directives.

- The generated JSON configuration schema must describe the new tracing sampling ratio setting (a number between 0 and 1, defaulting to 1) and `propagators` (an array whose items are constrained to the accepted propagator names, defaulting to the TraceContext and Baggage propagators) so that schema validation of the documented configuration succeeds.

- The trace resource must produce its service-name and service-version attributes using the current OpenTelemetry semantic-conventions API (semconv v1.24.0), such that a resource built for a given service name and version exposes the corresponding service-name and service-version attribute key/value pairs.

- The configuration package's existing tracing sample `otlp.yml` must additionally set the sampling ratio to `0.5` under its `tracing` block, and the same directory must gain two samples: `wrong_sampling_ratio.yml`, enabling tracing and setting the sampling ratio to `1.1`, and `wrong_propagator.yml`, enabling tracing and setting `propagators` to the single entry `wrong_propagator`.

- When loading a configuration that omits the sampling ratio, the effective value must default to `1` (sample everything), and the loaded value must be carried through on the tracing configuration.

- Loading a configuration whose sampling ratio is less than 0 or greater than 1 must fail with the error message `sampling ratio should be a number between 0 and 1`.

- The tracing configuration must support a `propagators` setting expressed as a list of propagator names. When loading a configuration that omits it, the effective value must default to exactly the list of the TraceContext propagator followed by the Baggage propagator, in that order.

- The list of propagator names must be typed: the configuration package must declare an exported, string-based named type `TracingPropagator`, and the `propagators` setting must be a list of that type, so a propagator name is written directly as one of its elements.

- Loading a configuration containing any propagator name other than the accepted ones must fail with the error message `invalid propagator option: <name>`, where `<name>` is the offending value (for example, `invalid propagator option: wrong_propagator`).

- The tracer provider constructor must sample traces using a trace-ID ratio sampler driven by the tracing configuration's `SamplingRatio`, rather than always sampling.

- The global OpenTelemetry text-map propagator must be constructed from the configured `propagators` list, instead of being fixed to TraceContext and Baggage.

- The tracing configuration must expose a `SamplingRatio` field and a `Propagators []TracingPropagator` field.

- The repository must carry the configuration samples the loader is exercised against: `internal/config/testdata/tracing/wrong_sampling_ratio.yml`, enabling tracing and setting the sampling ratio to `1.1`; `internal/config/testdata/tracing/wrong_propagator.yml`, enabling tracing and setting `propagators` to the single entry `wrong_propagator`; and `internal/config/testdata/tracing/otlp.yml`, which must additionally set the sampling ratio to `0.5` under its `tracing` block.

- The B3 multi-header propagator must be a genuine B3 multi-header propagator. New Go module dependencies for propagator implementations may be added as ordinary module requirements (no vendoring or replace directives); the build environment downloads modules.

- `SamplingRatio` must be declared as `float64`.

- Tracing validation errors must be returned by `Load` unwrapped: the returned error's `Error()` must equal exactly `sampling ratio should be a number between 0 and 1` or `invalid propagator option: <name>`, with no prefix such as `tracing:`.

- A sampling ratio of `0` is valid and means no trace is sampled (root spans are non-recording); the provider must not substitute the default of `1` for a zero value.

- The gRPC server setup must install the propagator built from `cfg.Tracing.Propagators` as the global OpenTelemetry text-map propagator unconditionally, including when `tracing.enabled` is false and the rest of the config is zero-valued, so that `otel.GetTextMapPropagator().Fields()` afterwards reports exactly the configured propagators' fields.

- The `propagators` list must also load from the environment variable `FLIPT_TRACING_PROPAGATORS`, written as a space-separated list of names, through the existing string-to-slice decoding.

## New Interfaces
- Path: internal/config/tracing.go

- Name: TracingPropagator

- Type: type

- Input: NA

- Output: NA

- Description: String-based named type for a trace-context propagator name used in the tracing configuration's `propagators` list.

No new interfaces are introduced.
</change_description>

<questions>
[R2] What is the exact configuration key for the tracing sampling ratio setting, and what value type does it accept?

[D4] Which exported constants must be declared for the TraceContext and Baggage propagator names? Give each constant's exact name and the exact string value it holds.

[R4] What is the complete list of accepted propagator names for the `propagators` setting, spelled exactly as they must appear in configuration?

[D5] What is the exact name of the tracer provider constructor, and what parameters must it take (order and Go types)? In particular, what kind of value does it receive for the tracing settings?

[F11] What exact text-map header field names must the resulting propagator report for each of these cases: the default TraceContext plus Baggage combination, the B3 multi-header propagator, and the Jaeger propagator?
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

Give one entry for every question id: R2, D4, R4, D5, F11.
