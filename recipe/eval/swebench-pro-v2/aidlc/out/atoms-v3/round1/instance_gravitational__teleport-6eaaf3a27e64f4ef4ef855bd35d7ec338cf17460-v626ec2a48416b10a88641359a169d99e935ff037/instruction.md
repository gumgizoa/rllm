You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Benchmark workloads cannot be generated across a range


## Description
Currently, benchmark runs are limited to one fixed request rate at a time, making it difficult to repeatedly measure performance at increasing load levels, compare results across those levels, and produce useful latency profiles for analysis.

## Requirements
- When the generator's benchmark-retrieval method returns a configuration, the returned configuration must carry the same thread count, minimum window, minimum measurements, command and interactive values as the initial settings, and only its request rate must reflect the current point of the linear progression.

- When the benchmark-retrieval method is called for the first time, the returned rate must equal the lower bound.

- When the benchmark-retrieval method is called again, the returned rate must be the previously returned rate increased by the step.

- When the next increase would make the rate strictly greater than the upper bound, the benchmark-retrieval method must return `nil`, including when the step does not divide the range evenly.

- Each call to the benchmark-retrieval method should produce a configuration value that mirrors the initial settings, keeping the same thread count, minimum window, minimum measurements, command (a `[]string` of command tokens), and interactive setting (controls whether the benchmark runs an interactive session), while only the request rate (requests-per-second) advances to reflect the current point of the linear progression.

- On the first call to the benchmark-retrieval method, while the progression has not yet reached the lower limit, the returned rate should be the lower bound.

- On each following call to the benchmark-retrieval method, the returned rate should advance by the step.

- The benchmark-retrieval method should keep returning configurations until the next advance would push the rate strictly above the upper bound, at which point it should return nothing, and this should hold true even when the step does not divide the range evenly.

- The initial settings are a read-only seed; the benchmark-retrieval method must never mutate them. Track the current rate in a separate unexported field (e.g. currentRPS) and return a newly allocated configuration each call.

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
</change_description>

<questions>
[D4] What is the exact name of the linear benchmark generator type, which file does it live in, and what exported configuration fields (exact names and Go types) does it expose for the bounds, step, measurement and threading settings?

[D5] How does the linear generator store the initial settings that seed every configuration it produces? Give the exact field name, its visibility and its Go type.

[D6] What is the exact name and file location of the struct describing a single benchmark configuration (the value returned by the benchmark-retrieval method)? List its complete set of fields with exact names and Go types, and say whether it has any fields beyond those.

[D11] What is the exact name and full signature of the benchmark-retrieval method on the linear generator, including its receiver, parameters and return type, and in which file is it defined?

[D12] What is the exact name and full signature of the function that validates the linear generator's settings? How is it declared (including any receiver), and how is it invoked?

[F6] What role, if any, does the request-rate value stored in the generator's initial settings play in computing the sequence of rates returned by the benchmark-retrieval method? What value does the generator's internal current-rate tracking start from, and what happens if the initial settings' rate is changed between calls?

[F7] What validation rule must the linear generator's settings validation enforce regarding the relationship between the lower bound and the upper bound?

[F8] What validation rule must the linear generator's settings validation enforce on the minimum measurements value?

[F9] What should the settings validation return for a linear generator whose bounds, step and measurement values are valid, and which values of the minimum window are accepted?

[F10] Exactly which fields of the linear generator does the settings validation inspect? How must it behave when the generator's initial settings have not been set, and should it validate anything inside those initial settings, such as the command?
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

Give one entry for every question id: D4, D5, D6, D11, D12, F6, F7, F8, F9, F10.
