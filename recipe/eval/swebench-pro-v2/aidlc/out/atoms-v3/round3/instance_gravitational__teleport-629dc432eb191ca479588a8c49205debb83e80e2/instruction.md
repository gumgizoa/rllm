You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title
Add a concurrent queue utility to support concurrent processing in Teleport

## Description
Teleport has no general-purpose, reusable mechanism for processing a stream of work items concurrently with a pool of workers. Code that needs this today has no way to submit items, have a configurable number of workers process them in parallel, and read the results back in the same order the items were submitted, regardless of which worker finishes first. There is also no way to bound how much work is held in flight, so a slow worker or a slow consumer cannot exert backpressure on the producer and memory use can grow without limit. The concurrency level and the buffering of the submission and result channels are not configurable either.

## Requirements
- A new package `lib/utils/concurrentqueue` must be introduced, with its implementation defined in `queue.go` under package name `concurrentqueue`.

- `Queue` must provide concurrent processing of work items, applying a user-supplied function to each item using a configurable number of worker goroutines.

- Construction of a `Queue` must be performed using `New(workfn func(interface{}) interface{}, opts ...Option)` that accepts functional options for configuration.

- Supported configuration options must include setting the number of concurrent workers, the maximum number of in-flight items (capacity), the input channel buffer size, and the output channel buffer size.

- When capacity is not specified, the queue must use a positive default capacity.

- Closing the queue must return immediately: it signals termination and returns without waiting for workers or in-progress work-function calls to finish.

- Results received from the output channel must be emitted in the exact order corresponding to the submission order of items, regardless of processing completion order among workers.

- An item must be read from the input channel only when capacity is available for it, and it must count against capacity from that moment until it is emitted to the output channel; finishing its processing does not free its capacity.

- When no consumer is reading from output (external backpressure), the effective number of items accepted before the producer blocks must equal capacity + input buffer size + output buffer size, because completed items fill the output buffer before emission stalls. For example, with unbuffered input and output and a capacity of 1, exactly one item is accepted.

- When workers are blocked (internal backpressure, whether only the next item in output order is blocked or every worker is blocked), the effective number of items accepted before the producer blocks must equal capacity + input buffer size, because unfinished items cannot reach the output buffer. Items that hold capacity but are still waiting for a free worker count toward this number, so with 2 workers, a capacity of 4 and every worker blocked, 4 + input buffer size items are still accepted.

- An item must remain "in flight" from the moment capacity is acquired (before dispatching to a worker) until the moment the item is emitted to the output channel. The capacity semaphore must not be released when processing completes; it must be released only after emission to output.

- When no consumer is reading from output (external backpressure), the effective number of items accepted before the producer blocks must equal capacity + input buffer size + output buffer size, because completed items fill the output buffer before emission stalls.

- When workers are blocked (internal backpressure, whether head-of-line or deadlock), the effective number of items accepted before the producer blocks must equal capacity + input buffer size, because unfinished items cannot reach the output buffer.

- Acquire a capacity slot before receiving the next item from the input channel, so that with an unbuffered input and a capacity of 1 exactly one item is accepted before the producer blocks.

- Handing an item to the worker pool must never block acceptance of further input: items that already hold a capacity slot but are waiting for a free worker must be queued (a worker-input channel buffered to at least `capacity`), so with 2 workers, a capacity of 4 and every worker blocked, 4 + input buffer size items are still accepted.

- Closing the queue must return immediately: signal termination and return without waiting for workers or in-progress work-function calls to finish.

- When capacity is not specified it must default to a positive value of `64`.

## New Interfaces
- Path: `lib/utils/concurrentqueue/queue.go`

- Name: `queue.go`

- Type: file

- Input: NA

- Output: NA

- Description: Contains the implementation of a concurrent, order-preserving worker queue utility.

- Path: `lib/utils/concurrentqueue/queue.go`

- Name: `Queue`

- Type: struct

- Input: NA

- Output: NA

- Description: A concurrent queue that processes items with a pool of workers while preserving input order and applying backpressure.

- Path: `lib/utils/concurrentqueue/queue.go`

- Name: `Done`

- Type: method

- Input: NA

- Output: <-chan struct{}

- Description: Returns a channel that is closed when the queue is terminated.

- Path: `lib/utils/concurrentqueue/queue.go`

- Name: `New`

- Type: function

- Input: workfn func(interface{}) interface{}, opts ...Option

- Output: *Queue

- Description: Constructs and initializes a new Queue instance with the given work function and options.

- Input: None

- Output: None
</change_description>

<questions>
[D4] What are the exact names and signatures of the configuration option functions for setting the number of workers, the capacity (max in-flight items), the input channel buffer size, and the output channel buffer size, and what type do they return?

[D5] Besides Done, which methods must Queue expose for submitting items, for receiving processed results in submission order, and for terminating the queue? Give their exact names and full signatures, including the channel directions and element types.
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

Give one entry for every question id: D4, D5.
