# Title: Benchmark workloads cannot be generated across a range


## Description
Currently, benchmark runs are limited to one fixed request rate at a time, making it difficult to repeatedly measure performance at increasing load levels, compare results across those levels, and produce useful latency profiles for analysis.

## Requirements
- When the linear generator's next-configuration method returns a configuration, the returned configuration must carry the same thread count, minimum window, minimum measurements, command and interactive values as the initial settings, and only its request rate must reflect the current point of the linear progression.

- When the next-configuration method is called for the first time, the returned rate must equal the lower bound.

- When the next-configuration method is called again, the returned rate must be the previously returned rate increased by the step.

- When the next increase would make the rate strictly greater than the upper bound, the next-configuration method must return `nil`, including when the step does not divide the range evenly.

- When the rate held in the initial settings changes between calls, the sequence of rates returned by the next-configuration method must not be affected.

- When the lower bound is greater than the upper bound, the validation function must return an error.

- When the minimum measurements value is `0`, the validation function must return an error.

- When the bounds, step and measurement values are otherwise valid, the validation function must return no error, including when the minimum window is `0` and when the initial settings are not set.

- Each call to the next-configuration method should produce a configuration value that mirrors the initial settings, keeping the same thread count, minimum window, minimum measurements, command, and interactive setting, while only the request rate advances to reflect the current point of the linear progression.

- On the first call to the next-configuration method, while the progression has not yet reached the lower limit, the returned rate should be the lower bound.

- On each following call to the next-configuration method, the returned rate should advance by the step.

- The next-configuration method should keep returning configurations until the next advance would push the rate strictly above the upper bound, at which point it should return nothing, and this should hold true even when the step does not divide the range evenly.

- When the lower bound ends up greater than the upper bound, the validation function should report an error.

- A minimum measurements value of `0` should likewise cause the validation function to report an error.

- As long as the remaining values stay valid, the validation function should accept the configuration without error even when the minimum window is `0`.

- The initial settings are a read-only seed; the next-configuration method must never mutate them. Track the current rate in a separate unexported field (e.g. currentRPS) and return a newly allocated configuration each call.

- The validation function must inspect only the exported bound/step/measurement fields of the linear generator (lower bound, upper bound, step, minimum measurements, minimum window, threads) and must return `nil` for an otherwise-valid generator whose initial-settings field is `nil`; it must not dereference the initial-settings field or validate the command.

- The rate progression must ignore the rate in the initial settings entirely: track the current rate in a separate unexported counter starting from its zero value, and never read the initial settings' rate to decide the next rate.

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

- Input: ctx context.Context, lg (a pointer to the linear generator), cmd string, host string, login string, proxy string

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
