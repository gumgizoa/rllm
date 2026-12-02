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
