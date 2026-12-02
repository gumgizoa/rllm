You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title Add a concurrent fanout buffer for ordered event distribution to multiple consumers


## Description
Teleport needs a reusable buffer utility that can distribute appended events to multiple independent consumers while preserving event order for each consumer. Each consumer should be able to read at its own pace without blocking other consumers, and the buffer should handle slow consumers by retaining backlog temporarily before reporting that the consumer has fallen too far behind. The buffer should also support explicit cursor cleanup, automatic cleanup for leaked cursors, and clear error behavior when a cursor is closed, the buffer is closed, or the backlog grace period is exceeded.

## Requirements
- The package must provide a generic `Buffer[T]` that allows appended events to be read by multiple independent cursors while preserving the order and completeness of events for each cursor.

- The buffer constructor must initialize a buffer using the configuration's `SetDefaults()` method. When unset, the capacity must default to `512`, the grace period must default to `30 seconds`, and the clock must default to a real-time clock.

- Appending one or more items to the buffer must append them in order and make them available to all currently open cursors.

- Each cursor created from the buffer must start reading from the end of the buffer at the time the cursor is created, so it receives only items appended after its creation.

- When a cursor falls behind beyond the configured capacity, the buffer must retain unread backlog temporarily.

- If a cursor is garbage collected without being explicitly closed, its finalizer must release the cursor in the same way as explicitly closing it and decrement unread wait counts for items the cursor has not observed.

- Blocked reads must be woken when more items are appended later, and after the buffer is closed (which permanently closes it and terminates associated cursors) cursor operations must not block or panic.

- The buffer's internal storage must be preallocated with length equal to the configured capacity and the write index must start at `0`, so the first two appended items occupy the first two storage slots.

- Backlog that has not expired must remain readable: appending twice the configured capacity in items and reading them all back without advancing the clock must return every item in order.

## New Interfaces
- Name: `SetDefaults` (method on the configuration type)
- Type: method
- Input: NA
- Output: NA
- Description: Public method that fills unset configuration fields with default values before a buffer is created.

- Name: `Buffer`
- Type: struct
- Input: NA
- Output: NA
- Description: Public generic fanout buffer type that stores appended items and lets multiple cursors consume the event stream independently.

- Name: `TryRead` (method on the cursor type)
- Type: method
- Input: an output slice of items
- Output: the number of items read and an error
- Description: Public method that attempts a non-blocking read from the cursor into the output slice.
</change_description>

<questions>
[D1] In which Go package and at what exact file path should the fanout buffer and all its related types, constructor and methods be declared?

[D3] What is the exact name of the public configuration struct, what are the exact names of its fields for capacity, grace period and clock, and what exact type must the clock field have?

[D5] What is the exact name and full signature (type parameters, parameter and return type) of the public constructor that creates a new buffer from a configuration?

[D7] What is the exact name and signature (including return type) of the method on the buffer that creates a new cursor?

[D8] What is the exact name and type-parameter form of the public cursor type that consumers use to read items from the buffer?

[F3] What is the exact name and signature of the cursor's blocking read method, under which conditions does it block versus return, and what exactly does it copy into the output slice and return as the count when some items are available (e.g. does it wait to fill the slice)?

[F5] What is the exact signature of the cursor's TryRead method, and what exactly does it return when no items are currently available to read?

[D11] What is the exact name and signature (including return type) of the method used to explicitly close a cursor?

[F6] What exactly must explicitly closing a cursor do to the buffer's bookkeeping for items the cursor has not yet observed, and how must repeated calls to close the same cursor behave?

[F8] What kind of reference may the buffer hold to the cursors it creates with respect to garbage collection, and within what timeframe (in terms of garbage collection cycles) must a leaked, unclosed cursor's finalizer run, with what observable effect on the per-entry unread counts?

[D12] What is the exact name and signature of the method that closes the buffer itself?

[R5] What concurrency guarantees must the buffer provide when many cursors read the same appended stream concurrently with appends, in terms of loss, duplication and ordering of events per cursor?

[D13] What is the exact identifier of the error reported to a cursor that has fallen too far behind, and how must callers be able to detect it?

[F10] Exactly when does a lagging cursor's retained backlog expire (measured from which event and which time source), at what point is that expiry evaluated, and when does the slow cursor first observe the resulting error?

[D14] What synchronization field, with which exact name and which locking methods, must the buffer expose within its package so that package-level code can safely inspect the buffer's internal state?

[F12] What does each internal storage entry's unread counter represent, what is the exact accessor expression used to read it, and what exact value should newly appended entries hold when a given number of cursors are open?

[F13] What is the retention policy for storage entries once all open cursors have observed them: when, if ever, are they removed or trimmed, and what does an unread counter of zero on an entry signify about its storage?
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

Give one entry for every question id: D1, D3, D5, D7, D8, F3, F5, D11, F6, F8, D12, R5, D13, F10, D14, F12, F13.
