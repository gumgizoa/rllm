You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Database connection settings can only be expressed as a single connection URL


## Description
Flipt reads its database connection from one connection URL and nothing else, so an operator who wants to state the protocol, host, port, database name, user and password as individual settings has no way to do it, and a configuration written that way is ignored in favour of the default URL. Validation compounds the problem: it says nothing about database settings, so a configuration that carries no usable connection is accepted and the failure only appears later when a connection is attempted. Opening a connection is driven by the connection URL alone, so settings expressed as individual fields never reach the driver for SQLite, PostgreSQL or MySQL.

## Requirements
- When the configuration sets any of the discrete keys `db.protocol`, `db.host`, `db.port`, `db.user`, `db.password` or `db.name` and no `db.url`, loading must populate the database Protocol, Host, Port, User, Password and Name from those keys and must leave the connection URL empty.

- `DatabaseConfig` must gain exactly the fields `Protocol` of the new database protocol type, `Host`, `Port` as an integer, `User`, `Password` and `Name`, with no other new field and no new non-zero default.

- A database protocol that was never configured must remain distinguishable from all supported protocol values.

- When server protocol is HTTPS and a certificate setting is invalid, validation must report that certificate error even when the database settings are empty.

- The unexported `parse` and `open` helpers that derive a driver connection must each take a `config.Config` value, not a pointer, in place of their connection URL string parameter.

- When the connection URL is empty and the protocol is Postgres or MySQL, connection parsing must accept an optional port and an optional password and must produce the same driver and DSN as the equivalent URL configuration.

- When the connection URL is empty, the protocol is MySQL and no port is set, connection parsing must use port 3306.

- Database configuration must accept either a connection URL or the discrete keys `db.protocol`, `db.host`, `db.port`, `db.user`, `db.password` and `db.name`, and when a connection URL is present it must take precedence over the discrete keys.

- When only discrete keys are provided, they must populate the corresponding fields and the connection URL must remain empty, while a configuration that provides neither a URL nor any discrete key must keep the built in defaults unchanged.

- Loading discrete database keys must populate Protocol, Host, Port, User, Password, and Name from the configured values.

- A database protocol that was never configured must remain distinguishable from all supported protocol values.

- Connection opening must continue to work from existing URLs for SQLite, Postgres, and MySQL.

- Deriving a driver connection from configuration must start from the complete configuration value rather than from a connection URL string: the unexported `parse` and `open` helpers must each take that value in place of their URL string parameter, so that a configuration carrying only discrete database fields reaches the point where the connection string is built.

- When discrete fields are used instead of a URL, connection parsing must derive a valid driver connection: Postgres and MySQL must support optional port and password, applying port 3306 as the MySQL default when port is omitted; and the resulting DSN must match exactly the DSN produced from an equivalent URL configuration for the same engine and credential scenarios (with and without port, with and without password).

- Database validation runs after the existing server/TLS validation; an HTTPS config with a missing cert must report the cert error even if database settings are empty.

- The helper signatures must be `parse(cfg config.Config, migrate bool)` and `open(cfg config.Config, migrate bool)`, taking the configuration by value (not `*config.Config`).

- `DatabaseConfig` must gain exactly the fields `Protocol` (of the new database protocol type), `Host`, `Port`, `User`, `Password`, `Name` (plus the existing `URL`, `MigrationsPath`, `MaxIdleConn`, etc.); do not add any other new field or any new non-zero default. Existing defaults (`MigrationsPath` `/etc/flipt/config/migrations`, `MaxIdleConn` `2`) stay as they are.

## New Interfaces
- Path: `config/config.go`

- Name: `String` method of the database protocol type

- Type: method

- Input: NA

- Output: string

- Description: Returns the wire-format protocol name of a database protocol value: `file` for SQLite, `postgres` for Postgres and `mysql` for MySQL.

- Description: Returns the wire-format protocol name for a database protocol value (for example `"file"` for SQLite, `"postgres"` for Postgres, and `"mysql"` for MySQL). Used when building connection URLs from discrete database configuration fields.
</change_description>

<questions>
[R3] Which example configuration file must ship to show the discrete database keys in use? Give its exact file name and repository path, which sections are active in it, the exact value of each database setting, and what loading it must produce for the connection URL and for all other settings.

[D2] What is the exact Go type name for the database protocol? What are the exact names of the constants for SQLite, Postgres and MySQL, and how are they made available outside the configuration package?

[F6] Which strings accepted in `db.protocol` map to each supported protocol value (SQLite, Postgres and MySQL)? Give the exact mapping for every accepted string.

[F8] When the database connection URL is empty, how must validation check the discrete database settings? Which fields are checked, in what order, and what exact error message is returned for each missing field? What happens when the protocol is unset and all discrete fields are empty?

[F9] When the server protocol is HTTPS and the certificate file setting or the certificate key setting is empty, what exact error message must validation return in each case?

[F10] When the server protocol is HTTPS and the configured certificate file or certificate key does not exist on disk, what exact error message must validation return in each case, including how the path is shown?

[F12] When the connection URL is empty and the protocol is SQLite, which discrete field supplies the database file path during connection parsing? What driver and DSN must result?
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

Give one entry for every question id: R3, D2, F6, F8, F9, F10, F12.
