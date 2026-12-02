You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: Utilities package missing circular float64 buffer

### Description
A fixed-size circular buffer for float64 values is absent from the utilities package, making sliding-window numeric calculations unavailable.

## Requirements
- A public type representing a fixed-size circular buffer of float64 values must exist in `lib/utils/circular_buffer.go`.
- The constructor function must accept a size; when the size is less than or equal to zero it must return nil and an error.
- The type must include a method to insert a value. When the buffer has capacity for additional elements, it must store the value. When the buffer is full, it must replace the oldest stored value.
- There must be a method that takes a number n and returns the most recent n values in insertion order; if fewer than n values have been stored, it must return all stored values; if n is less than or equal to zero or the buffer is empty, it must return nil or an empty slice.

## New Interfaces
- Path: `lib/utils/circular_buffer.go`
- Name: `lib/utils/circular_buffer.go`
- Type: file
- Input: None
- Output: None
- Description: File implementing an in-memory circular buffer of predefined size.

- Path: `lib/utils/circular_buffer.go`
- Name: `CircularBuffer`
- Type: struct
- Input: None
- Output: None
- Description: Implements an in-memory fixed-size circular buffer for float64 values.

- Path: `lib/utils/circular_buffer.go`
- Name: `NewCircularBuffer`
- Type: function
- Input: `size int`
- Output: `*CircularBuffer, error`
- Description: Returns a new instance of a circular buffer that holds size elements before rotating.
</change_description>

<questions>
[F2] What should the buffer constructor return for a valid capacity, and how should the buffer's internal storage be represented (the exact internal field name and its initial length)?

[D3] What is the exact name and signature (parameter name and type, return values) of the method that inserts a value into the circular buffer?

[D4] What method should the circular buffer expose for reading back stored values, and what is its exact name, signature (parameter and return type) and what does it return?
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

Give one entry for every question id: F2, D3, D4.
