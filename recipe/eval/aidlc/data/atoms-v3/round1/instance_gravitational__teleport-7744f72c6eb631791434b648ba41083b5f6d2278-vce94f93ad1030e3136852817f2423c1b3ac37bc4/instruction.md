You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Add Linux audit daemon integration


## Description
Teleport does not report its activity to the Linux Audit subsystem. On hosts where the Linux audit daemon is the system of record for security monitoring, events such as a user sign-in, the end of a session and an unsuccessful or invalid-user authentication leave no trace in the host audit log, so operators cannot correlate Teleport activity with the rest of the audit trail and cannot meet organizational or regulatory requirements that depend on it. Reading Teleport's own logs separately does not integrate with audit daemon tooling and does not scale. The codebase has no component that talks to the kernel audit interface, so there is also no way to tell whether the audit daemon is turned on on a host before attempting to record anything, and nothing to keep Teleport from emitting audit traffic on hosts where the audit daemon is turned off.

## Requirements
- The package must declare an exported `UnknownValue` set to the string "?" and an exported error value `ErrAuditdDisabled`.

- The package must export a public function `NewClient` that takes a `Message` and returns a pointer to the new client.

- A `Message` struct carrying the system user, Teleport user, connection origin, and TTY name must be defined to convey the user and connection information used to build the audit payload.

- When the decoded status reports the audit daemon is not active, the client's send method must return `ErrAuditdDisabled` and must not emit an audit event.

- When the audit daemon is active, the client's send method must emit exactly one audit event, carried in a netlink message whose header type equals the kernel code of the requested event (the AUDIT_USER_LOGIN, AUDIT_USER_END or AUDIT_USER_ERR code).

- Within the audit payload only the `acct` and `exe` values are quoted, the pairs are separated by single spaces, and the Teleport-user pair together with its trailing space must be omitted entirely when the Teleport user is empty.

- go.sum entries are not necessary. Do NOT vendor the module or use `replace` directives pointing at hand-written local copies: modules are fetched from the Go module proxy at build/test time, which a shim will not provide.

- The module source is not available in the sandbox, so write against its API from knowledge.

- The kernel codes for AUDIT_GET, AUDIT_USER_END, AUDIT_USER_ERR and AUDIT_USER_LOGIN must be `1000`, `1106`, `1109` and `1112`, matching the Linux audit interface.

## New Interfaces
- Name: `Message`

- Type: struct

- Input: NA

- Output: NA

- Description: Holds the system user, Teleport user, connection origin and TTY name used to compose an audit event payload.

- Name: `Message.SetDefaults`

- Type: method

- Input: NA

- Output: NA

- Description: Fills the absent fields of the message with the values OpenSSH uses, leaving the system user and connection origin as the unknown-value marker and naming the terminal `teleport` when no TTY name is given.

- Name: `NewClient`

- Type: function

- Input: `msg Message`

- Output: pointer to the new client

- Description: Creates and initializes a new Linux audit-daemon client from the given message, applying the message defaults and resolving the executable name and host name; the returned client is not connected yet.

- Name: `Close`

- Type: method

- Input: NA

- Output: `error`

- Description: Closes the underlying netlink connection, clears it from the client and resets the cached state of whether the audit daemon is active so the client can be reused.

- Path: `lib/auditd/auditd.go`

- Name: `lib/auditd/auditd.go`

- Type: file

- Input: NA

- Output: NA

- Description: Non-Linux build of the package, providing inert versions of the package's entry points so callers compile and run unchanged on systems without the Linux audit subsystem.

- Path: `lib/auditd/auditd.go`

- Name: `SendEvent`

- Type: function

- Input: event kind, result kind, `msg Message`

- Output: `error`

- Description: Sends a single audit event over a fresh connection, reporting no error when the process lacks the privileges to talk to the audit daemon or when the audit daemon is disabled; on builds without the Linux audit subsystem it does nothing and reports no error.

- Path: `lib/auditd/auditd.go`

- Name: `IsLoginUIDSet`

- Type: function

- Input: NA

- Output: `bool`

- Description: Reports whether the current process has a loginuid assigned, returning false when the process lacks the privileges to talk to the audit daemon, when the audit daemon is disabled or when the value is unset; on builds without the Linux audit subsystem it always returns false.

- Input: None

- Output: None

- Description: Holds the system user, Teleport user, connection origin, and TTY name used to compose an audit event payload.

- Input: msg Message

- Output: pointer to the new client

- Description: Creates and initializes a new Linux audit-daemon client from the given message.
</change_description>

<questions>
[F1] What exact text should the Error() method of ErrAuditdDisabled return?

[D6] What interface should the package define to abstract the netlink connection used by the client? Give its exact name, the file it lives in, and its exact method set with full signatures.

[D8] On the client struct, what are the exact names, types and visibility of the fields that hold the values used to compose the audit payload?

[D9] How should the client struct store the function that creates its netlink connection? Give the field's exact name, its visibility, its exact function signature, and what the returned value must implement.

[D10] For the client's method that sends an audit event, what are its exact name, receiver, parameters with their types, and return type, and in which file is it defined?

[F7] Before the client's send method emits an event, how should it obtain its netlink connection? When should it reuse an existing connection and when should it create a new one, which function and protocol family should it use, and where is the connection stored?

[F8] How should the client's send method query the audit daemon status before emitting an event? Which connection methods are used, in what order, and what message header type and payload does the status request carry?

[F9] What exact netlink header flags value must the status query message and the audit event message carry?

[F10] Which netlink header fields should the code set explicitly on the status request and on the event message, and what should happen with the remaining header fields?

[F11] How should the status reply be picked from the received netlink messages and decoded? Which message and which part of it holds the status, what byte order is used, should received messages be filtered by type, and should a separate acknowledgement be awaited?

[D18] What internal type should the audit status reply be decoded into? Give its name, the layout constraints on its fields, and the name and type of the field that indicates whether the daemon is enabled.

[F12] What exact condition on the decoded status determines whether the audit daemon counts as active?

[F13] What error should the client's send method return when the connection cannot be established or the status query or its reply fails? Give the exact message format, including how the underlying error is included.

[F16] When the audit event message itself is sent, what counts as a successful send, and how should the messages returned by that call be handled?

[F18] What is the exact format of the audit event payload string? Give the keys in their exact order and how each value is written, how the Teleport user is included, and how each result kind is rendered.

[D19] Which external netlink module (exact module path and version) should be used, how should it be declared in go.mod, and which of its subpackages must also be importable?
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

Give one entry for every question id: F1, D6, D8, D9, D10, F7, F8, F9, F10, F11, D18, F12, F13, F16, F18, D19.
