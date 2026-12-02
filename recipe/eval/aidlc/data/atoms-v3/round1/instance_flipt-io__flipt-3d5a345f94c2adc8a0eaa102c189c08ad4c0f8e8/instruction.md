You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title
Make tracing sampling ratio and context propagators configurable

## Description
Flipt's tracing setup is hard-coded: it always samples every trace and always uses a fixed W3C TraceContext + Baggage propagator composition. Operators have no way to reduce trace volume by sampling only a fraction of requests, nor to choose which trace-context propagation formats are used. The tracing configuration block exposes no sampling-ratio or `propagators` settings, so a configuration that contains them is neither validated nor honored, and the generated JSON configuration schema does not advertise them either.

In addition, the service-name and service-version attributes on the trace resource are produced through an outdated OpenTelemetry semantic-conventions API.

## Requirements
- When loading a configuration that omits the sampling ratio setting, the effective value must default to `1` (sample everything), and the loaded value must be carried through on the tracing configuration.

- Loading a configuration whose sampling ratio is less than 0 or greater than 1 must fail with an error whose message is exactly `sampling ratio should be a number between 0 and 1`, with no prefix added.

- The tracing configuration must support a `propagators` setting, held in a `Propagators` field typed as a list of propagator names, so a propagator name is written directly as one of its elements. When loading a configuration that omits it, the effective value must default to exactly the list of the W3C TraceContext propagator followed by the W3C Baggage propagator, in that order.

- Loading a configuration containing any propagator name other than the accepted ones must fail with an error whose message is exactly `invalid propagator option: <name>`, where `<name>` is the offending value, with no prefix added.

- A configuration file that explicitly sets the sampling ratio (for example to `0.5`) or that sets `propagators` (for example to the TraceContext and Baggage propagators) must load successfully and reflect those values in the resulting tracing configuration.

- The tracer provider must sample traces using a trace-ID ratio sampler driven by the configured sampling ratio, rather than always sampling.

- New Go module dependencies for propagator implementations may be added as ordinary module requirements, without vendoring or replace directives.

- The generated JSON configuration schema must describe the new tracing sampling ratio (a number between 0 and 1, defaulting to 1) and `propagators` (an array whose items are constrained to the accepted propagator names, defaulting to the TraceContext and Baggage propagators) so that schema validation of the documented configuration succeeds.

- The trace resource must produce its service-name and service-version attributes using the current OpenTelemetry semantic-conventions API (semconv v1.24.0), such that a resource built for a given service name and version exposes the corresponding service-name and service-version attribute key/value pairs.

- The configuration package's existing tracing sample `otlp.yml` must additionally set the sampling ratio to `0.5` under its `tracing` block, and the same directory must gain two samples: `wrong_sampling_ratio.yml`, enabling tracing and setting the sampling ratio to `1.1`, and `wrong_propagator.yml`, enabling tracing and setting `propagators` to the single entry `wrong_propagator`.

- When loading a configuration that omits the sampling ratio setting, the effective value must default to `1` (sample everything), and the loaded value must be carried through on the tracing configuration.

- Loading a configuration whose sampling ratio is less than 0 or greater than 1 must fail with the error message `sampling ratio should be a number between 0 and 1`.

- The tracing configuration must support a `propagators` setting expressed as a list of propagator names. When loading a configuration that omits it, the effective value must default to exactly the list of the TraceContext propagator followed by the Baggage propagator, in that order.

- Loading a configuration containing any propagator name other than the accepted ones must fail with the error message `invalid propagator option: <name>`, where `<name>` is the offending value (for example, `invalid propagator option: wrong_propagator`).

- The tracer provider must sample traces using a trace-ID ratio sampler driven by the configured sampling ratio, rather than always sampling.

- The tracing configuration must expose a `Propagators` field.

- The repository must carry the configuration samples the loader is exercised against: `internal/config/testdata/tracing/wrong_sampling_ratio.yml`, enabling tracing and setting the sampling ratio to `1.1`; `internal/config/testdata/tracing/wrong_propagator.yml`, enabling tracing and setting `propagators` to the single entry `wrong_propagator`; and `internal/config/testdata/tracing/otlp.yml`, which must additionally set the sampling ratio to `0.5` under its `tracing` block.

- New Go module dependencies for propagator implementations may be added as ordinary module requirements (no vendoring or replace directives); the build environment downloads modules.

- Tracing validation errors must be returned by `Load` unwrapped: the returned error's `Error()` must equal exactly `sampling ratio should be a number between 0 and 1` or `invalid propagator option: <name>`, with no prefix such as `tracing:`.
</change_description>

<questions>
[R2] What is the exact configuration key for the tracing sampling ratio setting, and what value type does it accept?

[D1] What is the exact Go field name and Go type of the field on the tracing configuration struct that holds the sampling ratio?

[D3] What Go type represents a single propagator name in the tracing configuration's `propagators` list? Give its exact name, its underlying type, whether it is exported, and the file it is declared in.

[D4] Which exported constants must be declared for the TraceContext and Baggage propagator names? Give each constant's exact name and the exact string value it holds.

[R4] What is the complete list of accepted propagator names for the `propagators` setting, spelled exactly as they must appear in configuration?

[R5] Besides the configuration file, what other source must the `propagators` list be loadable from? Give the exact name of that source.

[F6] When the propagators list is supplied through an environment variable, how is the value written, which decoding mechanism turns it into a list, and how is it validated compared to a list coming from a file?

[D5] What is the exact name of the tracer provider constructor, and what parameters must it take (order and Go types)? In particular, what kind of value does it receive for the tracing settings?

[F8] How must the tracer provider behave when the sampling ratio is set to the lowest value in the valid range? What sampling outcome results for root spans, and how does this interact with the default value?

[F9] How must the global OpenTelemetry text-map propagator be built from the configuration? How does each accepted propagator name map to an implementation, and which B3 header format does each of the B3-related names select?

[F10] Where in the server setup, and under which conditions (including when tracing is disabled and the rest of the config is zero-valued), must the propagator built from the configured propagators be installed as the global OpenTelemetry text-map propagator? What must the global propagator report as its fields afterwards?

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

Give one entry for every question id: R2, D1, D3, D4, R4, R5, F6, D5, F8, F9, F10, F11.
