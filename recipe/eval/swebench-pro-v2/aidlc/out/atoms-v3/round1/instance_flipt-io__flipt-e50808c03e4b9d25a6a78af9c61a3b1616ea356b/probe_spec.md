# Title: Limited Extensibility and Standardization in Activity Record Delivery Mechanism


## Description
Flipt's configuration has no section for activity recording, so a configuration cannot enable a file-based recording destination, set its destination file or tune how recorded events are buffered, and invalid recording settings are not rejected when the configuration loads. Flipt also has no recorded-event type and no pluggable destination abstraction, so these events cannot travel through the OpenTelemetry span pipeline to external destinations, and successful create, update and delete operations on flags, variants, distributions, segments, constraints, rules and namespaces produce no such event.

## Requirements
- The recorded-event type must have a `Valid() bool` method.

- The event constructor must construct an event with a fixed version string, carrying the given metadata and payload.

- Non-mutating or unrelated requests must not emit an event from the new gRPC interceptor.

- New destinations can be added without changing event generation.
