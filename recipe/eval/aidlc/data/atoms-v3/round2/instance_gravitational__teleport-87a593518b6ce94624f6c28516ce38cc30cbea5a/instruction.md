You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title
SQL Server database connections cannot be diagnosed by the database connection check

## Description
Currently, the database connection check cannot verify connections to SQL Server databases, so users are unable to determine or categorize why their SQL Server connection attempts fail, leaving connectivity problems hard to troubleshoot.

## Requirements
- A SQL Server pinger `SQLServerPinger` must be available so connectivity to a SQL Server database can be verified.

- `SQLServerPinger.Ping` must connect to the SQL Server at the host and port given in its `PingParams`, as the given username and with the given database name, and must return no error when the server accepts the connection.

- `SQLServerPinger.IsConnectionRefusedError` must report a refused connection for an error whose message contains `unable to open tcp connection with host`, and must return false for any other error.

- `SQLServerPinger.IsInvalidDatabaseUserError` must report an invalid database user.

- `SQLServerPinger.IsInvalidDatabaseNameError` must report an invalid database name.

- The existing MySQL and Postgres pingers and their error categorization must keep their current behavior.

- A SQL Server connection tester `SQLServerPinger` should be available so connectivity to a SQL Server database can be verified; given a reachable server reached with its host, port, username, and database name, `SQLServerPinger.Ping` should finish without error when the connection is accepted.

- When given an error whose message contains `unable to open tcp connection with host`, `SQLServerPinger.IsConnectionRefusedError` should report the failure as a refused connection.

- The pre-existing MySQL and Postgres pingers and their error-categorization predicates must keep working; their tests build and run in the same package.

## New Interfaces
- Path: `lib/client/conntest/database/sqlserver.go`

- Name: `sqlserver.go`

- Type: file

- Input: NA

- Output: NA

- Description: Implements SQL Server database connectivity checks and error categorization.

- Path: `lib/client/conntest/database/sqlserver.go`

- Name: `SQLServerPinger`

- Type: struct

- Input: NA

- Output: NA

- Description: Implements the DatabasePinger interface for SQL Server protocol.

- Path: `lib/client/conntest/database/sqlserver.go`

- Name: `Ping`

- Type: method

- Input: ctx context.Context, params PingParams

- Output: error

- Description: Tests the connection to a SQL Server database.

- Path: `lib/client/conntest/database/sqlserver.go`

- Name: `IsConnectionRefusedError`

- Type: method

- Input: err error

- Output: bool

- Description: Returns whether the error is due to a refused connection.

- Path: `lib/client/conntest/database/sqlserver.go`

- Name: `IsInvalidDatabaseUserError`

- Type: method

- Input: err error

- Output: bool

- Description: Returns whether the error indicates an invalid database user.

- Path: `lib/client/conntest/database/sqlserver.go`

- Name: `IsInvalidDatabaseNameError`

- Type: method

- Input: err error

- Output: bool

- Description: Returns whether the error indicates an invalid database name.

- Input: None

- Output: None
</change_description>

<questions>
[F3] What exact rule (including any specific error message text) should the SQL Server pinger use to decide that an error is due to an invalid database user, and what should it return for other errors?

[F4] What exact rule (including any specific error message text) should the SQL Server pinger use to decide that an error is due to an invalid database name, and what should it return for other errors?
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

Give one entry for every question id: F3, F4.
