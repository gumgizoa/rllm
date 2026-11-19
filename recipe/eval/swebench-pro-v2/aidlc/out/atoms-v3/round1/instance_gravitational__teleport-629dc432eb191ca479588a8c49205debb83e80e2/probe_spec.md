# Title
Add a concurrent queue utility to support concurrent processing in Teleport

## Description
Teleport has no general-purpose, reusable mechanism for processing a stream of work items concurrently with a pool of workers. Code that needs this today has no way to submit items, have a configurable number of workers process them in parallel, and read the results back in the same order the items were submitted, regardless of which worker finishes first. There is also no way to bound how much work is held in flight, so a slow worker or a slow consumer cannot exert backpressure on the producer and memory use can grow without limit. The concurrency level and the buffering of the submission and result channels are not configurable either.

## Requirements
- `Queue` must provide concurrent processing of work items, applying a user-supplied function to each item using a configurable number of worker goroutines.

- Supported configuration options must include setting the number of concurrent workers, the maximum number of in-flight items (capacity), the input channel buffer size, and the output channel buffer size.

- When the capacity is not specified, the queue must use a positive default capacity.

- Results received from the output channel must be emitted in the exact order corresponding to the submission order of items, regardless of processing completion order among workers.

- An item must be read from the input channel only when capacity is available for it, and it must count against capacity from that moment until it is emitted to the output channel; finishing its processing does not free its capacity.

- When no consumer is reading from output (external backpressure), the effective number of items accepted before the producer blocks must equal `capacity + input buffer size + output buffer size`, because completed items fill the output buffer before emission stalls. For example, with unbuffered input and output and a capacity of 1, exactly one item is accepted.

- When workers are blocked (internal backpressure, whether only the next item in output order is blocked or every worker is blocked), the effective number of items accepted before the producer blocks must equal `capacity + input buffer size`, because unfinished items cannot reach the output buffer. Items that hold capacity but are still waiting for a free worker count toward this number.

- An item must remain "in flight" from the moment capacity is acquired (before dispatching to a worker) until the moment the item is emitted to the output channel. The capacity semaphore must not be released when processing completes; it must be released only after emission to output.

- When no consumer is reading from output (external backpressure), the effective number of items accepted before the producer blocks must equal `capacity + input buffer size + output buffer size`, because completed items fill the output buffer before emission stalls.

- When workers are blocked (internal backpressure, whether head-of-line or deadlock), the effective number of items accepted before the producer blocks must equal `capacity + input buffer size`, because unfinished items cannot reach the output buffer.

- Acquire a capacity slot before receiving the next item from the input channel, so that with an unbuffered input and a capacity of 1 exactly one item is accepted before the producer blocks.

- When the capacity is not specified it must default to a positive value of `64`.

## New Interfaces
- Name: `Queue`

- Type: struct

- Input: NA

- Output: NA

- Description: A concurrent queue that processes items with a pool of workers while preserving input order and applying backpressure.

- Name: `Done`

- Type: method

- Input: NA

- Output: <-chan struct{}

- Description: Returns a channel that is closed when the queue is terminated.

- Input: None

- Output: None
