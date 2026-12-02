You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Add auditd integration


## Description
Teleport does not report its activity to the Linux Audit subsystem. On hosts where auditd is the system of record for security monitoring, events such as a user login, the end of a session and a failed or invalid-user authentication leave no trace in the host audit log, so operators cannot correlate Teleport activity with the rest of the audit trail and cannot meet organizational or regulatory requirements that depend on it. Reading Teleport's own logs separately does not integrate with auditd tooling and does not scale. The codebase has no component that talks to the kernel audit interface, so there is also no way to tell whether auditd is enabled on a host before attempting to record anything, and nothing to keep Teleport from emitting audit traffic on hosts where auditd is turned off.

## Requirements
- A new `auditd` package must declare an `EventType` whose constants `AuditGet`, `AuditUserEnd`, `AuditUserErr` and `AuditUserLogin` carry the kernel codes for AUDIT_GET, AUDIT_USER_END, AUDIT_USER_ERR and AUDIT_USER_LOGIN, whose numeric values are `1000`, `1106`, `1109` and `1112`.

- The package must declare a `ResultType` whose values `Success` and `Failed` serialize as `success` and `failed`.

- The package must expose an error value whose `Error()` returns exactly `auditd is disabled`, and that value must be the one returned when auditd reports it is turned off.

- A `Client` must hold its active netlink connection in an unexported field named `conn` of the package's netlink connector interface type, which may be nil until a connection is established.

- When the client's send method runs and the connection is already set, it must reuse it; otherwise it must obtain one using the netlink audit family and store it on the `Client`.

- Before emitting any event, the send method must issue a status query through the connection's `Execute` method, carrying a netlink header whose type is the AUDIT_GET code and no payload data, and must then read the reply through the connection's `Receive` method.

- Both the status query and the event must carry a netlink header whose flags equal `0x5`, the combination of the request and acknowledgement flags.

- For both messages, only the netlink header's type and flags must be set; the header's length, sequence number and process identifier must remain zero, since the netlink library fills them in.

- The status reply carries no distinguishing message type and is not followed by a separate acknowledgement, so the status must be decoded from the payload of the first message the connection returns, using the platform's native byte order.

- The status must be decoded into an internal fixed-size, binary-serializable structure named `auditStatus` whose fields are all fixed-size integers and which carries at least an `Enabled` field of type `uint32`.

- When the decoded status reports that auditd is not enabled, the send method must return the disabled error and must not emit an audit event.

- When auditd is enabled, the send method must emit exactly one audit event, carried in a netlink message whose header type is the kernel code of the requested event.

- The `op` field of the audit event payload must be `login` for `AuditUserLogin`, `session_close` for `AuditUserEnd` and `invalid_user` for `AuditUserErr`.

- Within the audit event payload only the `acct` and `exe` values are quoted, the pairs are separated by single spaces, and the Teleport user pair together with its trailing space must be omitted entirely when the Teleport user is empty.

- The file `lib/auditd/common.go` must exist and declare public identifiers matching the Linux audit interface: an `EventType` with the constants `AuditGet` (kernel code for AUDIT_GET), `AuditUserEnd` (AUDIT_USER_END), `AuditUserLogin` (AUDIT_USER_LOGIN) and `AuditUserErr` (AUDIT_USER_ERR), with numeric values matching the Linux audit interface; a `ResultType` with the values `Success` and `Failed` (which serialize as "success" and "failed"); an exported `UnknownValue` set to the string "?"; and an exported error value `ErrAuditdDisabled` whose `Error()` returns exactly "auditd is disabled".

- The file `lib/auditd/auditd_linux.go` must exist and export a public struct `Client` and a public function `NewClient(Message) *Client`.

- The `Client` struct must contain a `conn` field of the package's netlink connector interface type that holds the active netlink connection (which may be nil until a connection is established).

- A `Message` struct carrying the system user, Teleport user, remote endpoint of the connection, and TTY name must be defined to convey the user and connection information used to build the audit payload.

- The client's send method must, before emitting any event, establish a connection: if `conn` is already set it must reuse it, otherwise it must create the connection (using the netlink audit family) and store it on the `Client`.

- The send method must perform a status query before emitting any event by sending, via the connection's `Execute` method, a netlink message with header `Type` equal to `AuditGet`, header `Flags` equal to `0x5` (NLM_F_REQUEST | NLM_F_ACK), and no payload data, then reading the response via the connection's `Receive` method.

- The status response must be decoded into an internal `auditStatus` struct using the platform's native endianness. `auditStatus` must be a fixed-size, binary-serializable struct (only fixed-size integer fields, no variable-length fields) containing at least an `Enabled` field.

- When the decoded status reports auditd is not enabled, the send method must return `ErrAuditdDisabled` and must not emit an audit event.

- When auditd is enabled, the send method must emit exactly one audit event whose netlink header `Type` equals the kernel code for the given `event` (the numeric value of `AuditUserLogin`, `AuditUserEnd`, or `AuditUserErr`) and whose header `Flags` equal `0x5` (NLM_F_REQUEST | NLM_F_ACK).

- The `op` field of the audit event payload must resolve to: "login" for `AuditUserLogin`, "session_close" for `AuditUserEnd`, "invalid_user" for `AuditUserErr`, and `UnknownValue` for any other event value.

- Fields of the audit event payload are separated by single spaces; only the `acct` and `exe` values are quoted; and the Teleport user pair (including its trailing space) must be omitted entirely when the Teleport user is empty.

- go.sum entries are not necessary. Do NOT vendor the netlink module or use `replace` directives pointing at hand-written local copies: modules are fetched from the Go module proxy at build/test time, and the module's subpackages must be importable as well, which a shim will not provide.

- The module source is not available in the sandbox, so write against its API from knowledge. Both the status request and the event message must carry a header `Flags` value equal to `0x5`.

- The numeric values must be `AuditGet = 1000`, `AuditUserEnd = 1106`, `AuditUserErr = 1109` and `AuditUserLogin = 1112`.

- For both the status request and the event message, set only `Header.Type` and `Header.Flags`; `Header.Length`, `Header.Sequence` and `Header.PID` must stay zero (the netlink library fills them in).

- `auditStatus.Enabled` must be a `uint32`. Decode the status from the `Data` of the first message returned by `Receive()` directly; do not filter the received messages by header type and do not wait for a separate ACK message.

- For the event send, any non-error return from `Execute` counts as success; do not inspect or validate the messages it returns.

## New Interfaces
- Path: `lib/auditd/auditd_linux.go`

- Name: `Client`

- Type: struct

- Input: NA

- Output: NA

- Description: Linux client that queries auditd status and emits a single formatted audit event over netlink.

- Path: `lib/auditd/common.go`

- Name: `Message`

- Type: struct

- Input: NA

- Output: NA

- Description: Holds the system user, Teleport user, remote endpoint of the connection and TTY name used to compose an auditd event payload.

- Path: `lib/auditd/common.go`

- Name: `Message.SetDefaults`

- Type: method

- Input: NA

- Output: NA

- Description: Fills the absent fields of the message with the values OpenSSH uses, leaving the system user and remote endpoint of the connection as the unknown-value marker and naming the terminal `teleport` when no TTY name is given.

- Path: `lib/auditd/auditd_linux.go`

- Name: `NewClient`

- Type: function

- Input: `msg Message`

- Output: `*Client`

- Description: Creates and initializes a new Linux auditd client from the given message, applying the message defaults and resolving the executable name and host name; the returned client is not connected yet.

- Path: `lib/auditd/auditd_linux.go`

- Name: `Close`

- Type: method

- Input: NA

- Output: `error`

- Description: Closes the underlying netlink connection, clears it from the client and resets the cached enabled state so the client can be reused.

- Path: `lib/auditd/auditd.go`

- Name: `lib/auditd/auditd.go`

- Type: file

- Input: NA

- Output: NA

- Description: Non-Linux build of the auditd package, providing inert versions of the package's entry points so callers compile and run unchanged on systems without the Linux audit subsystem.

- Path: `lib/auditd/auditd.go`

- Name: `SendEvent`

- Type: function

- Input: `event EventType, result ResultType, msg Message`

- Output: `error`

- Description: Sends a single auditd event over a fresh connection, reporting no error when the process lacks the privileges to talk to auditd or when auditd is disabled; on builds without the Linux audit subsystem it does nothing and reports no error.

- Path: `lib/auditd/auditd.go`

- Name: `IsLoginUIDSet`

- Type: function

- Input: NA

- Output: `bool`

- Description: Reports whether the current process has a login UID assigned, returning false when the process lacks the privileges to talk to auditd, when auditd is disabled or when the value is unset; on builds without the Linux audit subsystem it always returns false.

- Input: None

- Output: None

- Description: Holds the system user, Teleport user, remote endpoint of the connection, and TTY name used to compose an auditd event payload.

- Input: msg Message

- Output: *Client

- Description: Creates and initializes a new Linux auditd Client from the given message.
</change_description>

<questions>
[D6] What interface should the package define to abstract the netlink connection used by the client? Give its exact name, the file it lives in, and its exact method set with full signatures.

[D8] On the client struct, what are the exact names, types and visibility of the fields that hold the values used to compose the audit payload?

[D9] How should the client struct store the function that creates its netlink connection? Give the field's exact name, its visibility, its exact function signature, and what the returned value must implement.

[D10] For the client's method that sends an audit event, what are its exact name, receiver, parameters with their types, and return type, and in which file is it defined?

[F12] What exact condition on the decoded status determines whether the audit daemon counts as active?

[F13] What error should the client's send method return when the connection cannot be established or the status query or its reply fails? Give the exact message format, including how the underlying error is included.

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

Give one entry for every question id: D6, D8, D9, D10, F12, F13, F18, D19.
