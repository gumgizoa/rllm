You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Limited Extensibility and Standardization in Activity Record Delivery Mechanism


## Description
Flipt's configuration has no section for activity recording, so a configuration cannot enable a file-based recording destination, set its destination file or tune how recorded events are buffered, and invalid recording settings are not rejected when the configuration loads. Flipt also has no recorded-event type and no pluggable destination abstraction, so these events cannot travel through the OpenTelemetry span pipeline to external destinations, and successful create, update and delete operations on flags, variants, distributions, segments, constraints, rules and namespaces produce no such event.

## Requirements
- The recorded-event type must have a `Valid() bool` method.

- The event constructor must construct an event with a fixed version string, carrying the given metadata and payload.

- Non-mutating or unrelated requests must not emit an event from the new gRPC interceptor.

- New destinations can be added without changing event generation.
</change_description>

<questions>
[D1] Where does the new activity-recording section go in Flipt's configuration? Give the exact field name and type to add to the top-level configuration struct, the file each new struct lives in, and the exact names and types of the sub-fields of the new section (one for the recording destinations, one for buffering).

[D2] What are the exact Go field names and types inside the recording-destinations sub-struct and the buffering sub-struct of the new configuration section? Include the name and type of the struct describing the file-based destination and that struct's own fields.

[D3] What exact YAML configuration keys are used for the activity-recording settings: enabling the file-based destination, its destination file path, the buffer capacity and the buffer flush period? Also, what value format does the flush period use, and how do these keys map onto the Go struct fields?

[D4] Which environment variable names correspond to the activity-recording configuration keys, and what naming convention (prefix and separators) do they follow?

[D5] What is the name of the new Go package that holds the recorded-event types, what is its full import path, and which file contains it?

[D6] What are the exact names of the recorded-event struct and its metadata struct, and what are the exact names and types of each struct's fields?

[D7] How are the kind-of-resource and kind-of-operation values in the event metadata represented in code, and what are the exact names of the typed constants (for example, the one for flags and the one for creation operations)?

[D8] What is the exact name and full signature of the event constructor, including its parameter types and return type?

[D9] What is the exact name and signature of the method on the recorded-event type that encodes the event into a form that can be attached to OpenTelemetry spans, and what does it return?

[D11] What is the exact name of the pluggable destination abstraction for recorded events, what kind of Go type is it, and what is its complete method set, including any embedded interfaces?

[D12] What exact type does the activity-recording package provide for exporting recorded events through the OpenTelemetry span pipeline? Is it an interface or a concrete type, and what is its full method set with exact signatures? How does it relate to the OpenTelemetry SDK's span exporter type?

[D13] What is the exact name and signature of the constructor that builds the destination-backed span exporter, including its parameter types? What static type does it return?

[D14] What is the exact name and signature of the new gRPC interceptor that emits recorded events? Which Go package and file must it be defined in, and which existing interceptors does it sit alongside?

[F1] When a configuration contains no activity-recording values, what default value does each setting take: the file destination's enabled flag, its file path, the buffer capacity and the buffer flush period?

[F2] At what point during configuration loading are the activity-recording defaults applied, relative to validation? Under what conditions, if any, should applying those defaults be skipped?

[F3] What should happen when the configuration enables the file-based recording destination but sets no file path? Give the exact error message.

[F4] What is the valid range for the buffer capacity setting, and what exact error message is returned when the value falls outside it?

[F5] What is the valid range for the buffer flush period setting, and what exact error message is returned when the value falls outside it?

[F7] How does the destination-backed span exporter get recorded events out of exported spans? Specifically: where on the span does it read them from, how are they decoded, which events are forwarded, to which destinations, through which method, and which parts of the event must the destinations receive unchanged?

[F8] How does the span exporter decide which span events are recorded activity events? What role, if any, does the span event's name play in that decision?

[F9] What exactly must the new gRPC interceptor do when a mutating call on a flag, variant, distribution, segment, constraint, rule or namespace completes without error? Cover what it returns, how many events it builds and how, and how it attaches them to the call's OpenTelemetry span, including which span API it uses.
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

Give one entry for every question id: D1, D2, D3, D4, D5, D6, D7, D8, D9, D11, D12, D13, D14, F1, F2, F3, F4, F5, F7, F8, F9.
