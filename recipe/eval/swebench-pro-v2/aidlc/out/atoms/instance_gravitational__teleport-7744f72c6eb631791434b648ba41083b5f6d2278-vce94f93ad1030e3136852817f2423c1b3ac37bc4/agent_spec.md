# Title: Add auditd integration


## Description
Teleport does not report its activity to the Linux Audit subsystem. On hosts where auditd is the system of record for security monitoring, events such as a user sign-in, the end of a session and a failed or invalid-user authentication leave no trace in the host audit log, so operators cannot correlate Teleport activity with the rest of the audit trail and cannot meet organizational or regulatory requirements that depend on it. Reading Teleport's own logs separately does not integrate with auditd tooling and does not scale. The codebase has no component that talks to the kernel audit interface, so there is also no way to tell whether auditd is enabled on a host before attempting to record anything, and nothing to keep Teleport from emitting audit traffic on hosts where auditd is turned off.

## Requirements
- A new `auditd` package must declare an `EventType` whose constants `AuditGet`, `AuditUserEnd`, `AuditUserErr` and `AuditUserLogin` carry the kernel codes for AUDIT_GET, AUDIT_USER_END, AUDIT_USER_ERR and AUDIT_USER_LOGIN, whose numeric values are `1000`, `1106`, `1109` and `1112`.

- The package must declare a `ResultType` whose values `Success` and `Failed` serialize as `success` and `failed`.

- The package must expose an error value whose `Error()` returns exactly `auditd is disabled`, and that value must be the one returned when auditd reports it is turned off.

- The package must declare a `NetlinkConnector` interface with exactly the methods `Execute(m netlink.Message) ([]netlink.Message, error)`, `Receive() ([]netlink.Message, error)` and `Close() error`, so that any type providing those three can stand in for the netlink connection.

- A `Client` must hold its active netlink connection in an unexported field named `conn` of type `NetlinkConnector`, which may be nil until a connection is established.

- When the client's send method runs and the connection is already set, it must reuse it; otherwise it must obtain one through the client's connection-creating function using the netlink audit family and store it on the `Client`.

- Before emitting any event, the send method must issue a status query through the connection's `Execute` method, carrying a netlink header whose type is the AUDIT_GET code and no payload data, and must then read the reply through the connection's `Receive` method.

- When the decoded status reports that auditd is not enabled, the send method must return the disabled error and must not emit an audit event.

- When auditd is enabled, the send method must emit exactly one audit event, carried in a netlink message whose header type is the kernel code of the requested event.

- The audit event payload must be a single space-separated string of key=value pairs in this exact order: `op=<operation> acct="<account>" exe="<executable>" <host-key>=<host> addr=<addr> terminal=<terminal>` (where `<host-key>` is the word `host` immediately followed by `name`), optionally followed by a Teleport-user pair `<user-key>=<user>` (where `<user-key>` is `teleport` immediately followed by `User`), and ending with `res=<result>`, where `<result>` is `success` for `Success` and `failed` for `Failed`.

- Within that payload only the `acct` and `exe` values are quoted, the pairs are separated by single spaces, and the Teleport-user pair together with its trailing space must be omitted entirely when the Teleport user is empty.

- The file `lib/auditd/common.go` must exist and declare public identifiers matching the Linux audit interface: an `EventType` with the constants `AuditGet` (kernel code for AUDIT_GET), `AuditUserEnd` (AUDIT_USER_END), `AuditUserLogin` (AUDIT_USER_LOGIN) and `AuditUserErr` (AUDIT_USER_ERR), with numeric values matching the Linux audit interface; a `ResultType` with the values `Success` and `Failed` (which serialize as "success" and "failed"); an exported `UnknownValue` set to the string "?"; and an exported error value `ErrAuditdDisabled` whose `Error()` returns exactly "auditd is disabled".

- The file `lib/auditd/auditd_linux.go` must exist and export a public struct `Client` and a public function `NewClient(Message) *Client`.

- The `Client` struct must contain a `conn` field of type `NetlinkConnector` that holds the active netlink connection (which may be nil until a connection is established).

- The package must define a `NetlinkConnector` interface with the methods `Execute(m netlink.Message) ([]netlink.Message, error)`, `Receive() ([]netlink.Message, error)`, and `Close() error` to abstract netlink communication.

- A `Message` struct carrying the system user, Teleport user, connection endpoint, and TTY name must be defined to convey the user and connection information used to build the audit payload.

- The send method must, before emitting any event, establish a connection: if `conn` is already set it must reuse it, otherwise it must call the client's connection-creating function (using the netlink audit family) to create the connection and store it on the `Client`.

- The send method must perform a status query before emitting any event by sending, via the connection's `Execute` method, a netlink message with header `Type` equal to `AuditGet` and no payload data, then reading the response via the connection's `Receive` method.

- When the decoded status reports auditd is not enabled, the send method must return `ErrAuditdDisabled` and must not emit an audit event.

- When auditd is enabled, the send method must emit exactly one audit event whose netlink header `Type` equals the kernel code for the given `event` (the numeric value of `AuditUserLogin`, `AuditUserEnd`, or `AuditUserErr`).

- The audit event payload must be a single space-separated string of key=value pairs in this exact order: `op=<operation> acct="<account>" exe="<executable>" <host-key>=<host> addr=<addr> terminal=<terminal>` (where `<host-key>` is the word `host` immediately followed by `name`), optionally followed by the Teleport-user pair `<user-key>=<user>` (where `<user-key>` is `teleport` immediately followed by `User`) when the Teleport user is non-empty, and ending with `res=<result>` where `<result>` is "success" for `Success` and "failed" for `Failed`. Fields are separated by single spaces; only the `acct` and `exe` values are quoted; and the Teleport-user pair (including its trailing space) must be omitted entirely when the Teleport user is empty.

- go.sum entries are not necessary. Do NOT vendor the module or use `replace` directives pointing at hand-written local copies: modules are fetched from the Go module proxy at build/test time, and a shim will not provide the module's subpackages.

- The module source is not available in the sandbox, so write against its API from knowledge.

- The numeric values must be `AuditGet = 1000`, `AuditUserEnd = 1106`, `AuditUserErr = 1109` and `AuditUserLogin = 1112`.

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

- Description: Holds the system user, Teleport user, connection endpoint and TTY name used to compose an auditd event payload.

- Path: `lib/auditd/common.go`

- Name: `NetlinkConnector`

- Type: interface

- Input: NA

- Output: NA

- Description: Abstracts the netlink connection behind `Execute(m netlink.Message) ([]netlink.Message, error)`, `Receive() ([]netlink.Message, error)` and `Close() error`, so the auditd client can operate over any type providing those three methods.

- Path: `lib/auditd/common.go`

- Name: `Message.SetDefaults`

- Type: method

- Input: NA

- Output: NA

- Description: Fills the absent fields of the message with the values OpenSSH uses, leaving the system user and connection endpoint as the unknown-value marker and naming the terminal `teleport` when no TTY name is given.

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

- Description: Reports whether the current process has an audit user ID (auid) assigned, returning false when the process lacks the privileges to talk to auditd, when auditd is disabled or when the value is unset; on builds without the Linux audit subsystem it always returns false.

- Input: None

- Output: None

- Description: Holds the system user, Teleport user, connection endpoint, and TTY name used to compose an auditd event payload.

- Description: Interface abstracting the netlink Execute, Receive, and Close operations used by the auditd Client.

- Input: msg Message

- Output: *Client

- Description: Creates and initializes a new Linux auditd Client from the given message.
