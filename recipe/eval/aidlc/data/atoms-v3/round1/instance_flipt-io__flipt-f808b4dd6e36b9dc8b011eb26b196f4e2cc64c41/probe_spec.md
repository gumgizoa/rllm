# Title: Database connection settings can only be expressed as a single connection URL


## Description
Flipt reads its database connection from one connection URL and nothing else, so an operator who wants to state the protocol, host, port, database name, user and password as individual settings has no way to do it, and a configuration written that way is ignored in favour of the default URL. Validation compounds the problem: it says nothing about database settings, so a configuration that carries no usable connection is accepted and the failure only appears later when a connection is attempted. Establishing a connection is driven by the connection URL alone, so settings expressed as individual fields never reach the driver for SQLite, PostgreSQL or MySQL.

## Requirements
- When the configuration sets any of the discrete keys `db.protocol`, `db.host`, `db.port`, `db.user`, `db.password` or `db.name` and no `db.url`, loading must populate the corresponding database fields from those keys and must leave the connection URL empty.

- A database protocol that was never configured must remain distinguishable from all three supported values (SQLite, Postgres and MySQL).

- Database configuration must accept either a connection URL or the discrete keys `db.protocol`, `db.host`, `db.port`, `db.user`, `db.password` and `db.name`, and when a connection URL is present it must take precedence over the discrete keys.

- When only discrete keys are provided, they must populate the corresponding fields and the connection URL must remain empty.

- Loading discrete database keys must populate the corresponding database fields from the configured values.

- Connection establishment must continue to work from existing URLs for SQLite, Postgres, and MySQL.

## New Interfaces
- Path: `config/config.go`

- Method: `String` on the database protocol type

- Type: method

- Input: NA

- Output: string

- Description: Returns the wire-format protocol name of a database protocol value: `file` for SQLite, `postgres` for Postgres and `mysql` for MySQL. Used when building connection URLs from discrete database configuration fields.
