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
