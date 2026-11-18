# Title: Benchmark workloads cannot be generated across a range


## Description
Currently, benchmark runs are limited to one fixed request rate at a time, making it difficult to repeatedly measure performance at increasing load levels, compare results across those levels, and produce useful latency profiles for analysis.

## Requirements
- The linear generator must hold its initial settings in an unexported field named `config` of type pointer to the benchmark configuration struct.

- When the generator's next-benchmark method returns a configuration, the returned configuration must carry the same thread count, minimum window, minimum measurements, command and interactive values as the initial settings, and only its request rate must reflect the current point of the linear progression.

- When the next-benchmark method is called for the first time, the returned rate must equal the lower bound.

- When the next-benchmark method is called again, the returned rate must be the previously returned rate increased by the step.

- When the next increase would make the rate strictly greater than the upper bound, the next-benchmark method must return `nil`, including when the step does not divide the range evenly.

- A package-level function named `validateConfig` must be available, not defined as a method, that takes a pointer to the linear generator and returns an `error`.

- When the lower bound is greater than the upper bound, `validateConfig` must return an error.

- When the bounds, step and measurement values are otherwise valid, `validateConfig` must return no error, including when the minimum window is `0`.

- The linear generator should hold its starting settings in an unexported field named `config` of type pointer to the benchmark configuration struct, whose values seed every configuration it produces.

- Each call to the next-benchmark method should produce a configuration value that mirrors those initial settings, keeping the same thread count, minimum window, minimum measurements, command and interactive values, while only the request rate advances to reflect the current point of the linear progression.

- On the first call to the next-benchmark method, while the progression has not yet reached the lower limit, the returned rate should be the lower bound.

- On each following call to the next-benchmark method, the returned rate should advance by the step.

- The next-benchmark method should keep returning configurations until the next advance would push the rate strictly above the upper bound, at which point it should return nothing, and this should hold true even when the step does not divide the range evenly.

- When the lower bound ends up greater than the upper bound, `validateConfig` should report an error.

- As long as the remaining values stay valid, `validateConfig` should accept the configuration without error even when the minimum window is `0`.

- `validateConfig` must be a package-level function that takes a pointer to the linear generator and returns an `error` — it is invoked as `validateConfig(lg)` at the call site and must not be defined as a method on the generator type or any other receiver.

- `config` is a read-only seed; the next-benchmark method must never mutate it. Track the current rate in a separate unexported field (e.g. currentRPS) and return a newly allocated configuration each call.

## New Interfaces
- Path: `lib/benchmark/benchmark.go`

- Name: `benchmark.go`

- Type: file

- Input: NA

- Output: NA

- Description: Provides tools to run progressive or independent benchmarks against teleport services.

- Path: `lib/benchmark/linear.go`

- Name: `linear.go`

- Type: file

- Input: NA

- Output: NA

- Description: Implements the linear benchmark generator and its stepping/validation logic.

- Path: `examples/bench/example.go`

- Name: `example.go`

- Type: file

- Input: NA

- Output: NA

- Description: Provides an example program that runs a linear benchmark against a host and prints the result of each generated benchmark.

- Path: `lib/benchmark/benchmark.go`

- Name: `Result`

- Type: struct

- Input: NA

- Output: NA

- Description: Contains the result of a benchmark including requests originated, failed, histogram, and duration.

- Path: `lib/benchmark/benchmark.go`

- Name: `Run`

- Type: function

- Input: ctx context.Context, lg (pointer to the linear generator), cmd string, host string, login string, proxy string

- Output: []Result, error

- Description: Runs the benchmarks with the given generator and connection parameters.

- Path: `lib/benchmark/benchmark.go`

- Name: `ExportLatencyProfile`

- Type: function

- Input: path string, h *hdrhistogram.Histogram, ticks int32, valueScale float64

- Output: string, error

- Description: Exports the latency profile and returns the path as a string.

- Path: `lib/benchmark/benchmark.go`

- Name: `Benchmark`

- Type: method

- Input: ctx context.Context, tc *client.TeleportClient

- Output: Result, error

- Description: Connects to remote server and executes requests in parallel according to benchmark spec.

- Input: None

- Output: None
