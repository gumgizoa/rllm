You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Benchmark workloads cannot be generated across a range


## Description
Currently, benchmark runs are limited to one fixed request rate at a time, making it difficult to repeatedly measure performance at increasing load levels, compare results across those levels, and produce useful latency profiles for analysis.

## Requirements
- The linear generator `Linear` must be configurable through the exported fields `LowerBound` (`int`), `UpperBound` (`int`), `Step` (`int`), and exported fields for the minimum number of measurements (`int`), the minimum measurement window (`time.Duration`) and the thread count (`int`).

- When the generator's next-configuration method returns a configuration, the returned configuration must carry the same thread count, minimum window, minimum measurements, command and interactive values as the initial settings, and only its rate must reflect the current point of the linear progression.

- When the next-configuration method is called for the first time, the returned rate must equal `LowerBound`.

- When the next-configuration method is called again, the returned rate must be the previously returned rate increased by `Step`.

- When the next increase would make the rate strictly greater than `UpperBound`, the next-configuration method must return `nil`, including when `Step` does not divide the range evenly.

- When the rate held in the initial settings changes between calls, the sequence of rates returned by the next-configuration method must not be affected.

- When `LowerBound` is greater than `UpperBound`, the validation function must return an error.

- When the minimum measurements value is `0`, the validation function must return an error.

- When the bounds, step and measurement values are otherwise valid, the validation function must return no error, including when the minimum window is `0` and when the initial settings are not set.

- The linear generator should be configurable through exported fields `LowerBound` (`int`), `UpperBound` (`int`), `Step` (`int`), and exported fields for the minimum number of measurements (`int`), the minimum measurement window (`time.Duration`), and the thread count (`int`).

- Each call to the next-configuration method should produce a configuration value that mirrors the initial settings, keeping the same thread count, minimum window, minimum measurements, command, and interactive values, while only the rate advances to reflect the current point of the linear progression.

- On the first call to the next-configuration method, while the progression has not yet reached the lower limit, the returned rate should be `LowerBound`.

- On each following call to the next-configuration method, the returned rate should advance by `Step`.

- The next-configuration method should keep returning configurations until the next advance would push the rate strictly above `UpperBound`, at which point it should return nothing, and this should hold true even when `Step` does not divide the range evenly.

- When `LowerBound` ends up greater than `UpperBound`, the validation function should report an error.

- A minimum measurements value of `0` should likewise cause the validation function to report an error.

- As long as the remaining values stay valid, the validation function should accept the configuration without error even when the minimum window is `0`.

- The initial settings are a read-only seed; the next-configuration method must never mutate them. Track the current rate in a separate unexported field (e.g. currentRPS) and return a newly allocated configuration each call.

- The validation function must inspect only the exported bound/step/measurement fields of `Linear` (`LowerBound`, `UpperBound`, `Step`, and the minimum measurements, minimum window and thread count fields) and must return `nil` for an otherwise-valid `Linear` whose initial settings field is `nil`; it must not dereference the initial settings or validate the command.

- The rate progression must ignore the rate held in the initial settings entirely: track the current rate in a separate unexported counter starting from its zero value, and never read the rate held in the initial settings to decide the next rate.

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

- Path: `lib/benchmark/linear.go`

- Name: `Linear`

- Type: struct

- Input: NA

- Output: NA

- Description: Linear benchmark generator with configurable bounds, step, and measurement settings.

- Path: `lib/benchmark/benchmark.go`

- Name: `Run`

- Type: function

- Input: ctx context.Context, lg *Linear, cmd string, host string, login string, proxy string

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
</change_description>

<questions>
[D5] How does the linear generator store the initial settings that seed every configuration it produces? Give the exact field name, its visibility and its Go type.

[D6] What is the exact name and file location of the struct describing a single benchmark configuration (the value returned by the benchmark-retrieval method)? List its complete set of fields with exact names and Go types, and say whether it has any fields beyond those.

[D11] What is the exact name and full signature of the benchmark-retrieval method on the linear generator, including its receiver, parameters and return type, and in which file is it defined?

[D12] What is the exact name and full signature of the function that validates the linear generator's settings? How is it declared (including any receiver), and how is it invoked?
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

Give one entry for every question id: D5, D6, D11, D12.
