# Title
SQL Server database connections cannot be diagnosed by the database connection check

## Description
Currently, the database connection check cannot verify connections to SQL Server databases, so users are unable to determine or categorize why their SQL Server connection attempts fail, leaving connectivity problems hard to troubleshoot.

## Requirements
- A SQL Server pinger must be available so connectivity to a SQL Server database can be verified.

- The SQL Server pinger's `Ping` must connect to the SQL Server at the host and port given in its `PingParams`, as the given username and with the given database name, and must return no error when the server accepts the connection.

- The SQL Server pinger's refused-connection check must report a refused connection for an error whose message contains `unable to open tcp connection with host`, and must return false for any other error.

- The SQL Server pinger must report an invalid database user.

- The SQL Server pinger must report an invalid database name.

- The existing MySQL and Postgres pingers and their error categorization must keep their current behavior.

- A SQL Server connection tester should be available so connectivity to a SQL Server database can be verified; given a reachable server reached with its host, port, username, and database name, the pinger's `Ping` should finish without error when the connection is accepted.

- When given an error whose message contains `unable to open tcp connection with host`, the pinger's refused-connection check should report the failure as a refused connection.

- The pre-existing MySQL and Postgres pingers and their error-categorization predicates must keep working; their tests build and run in the same package.

## New Interfaces
- Name: `Ping`

- Type: method

- Input: ctx context.Context, params PingParams

- Output: error

- Description: Tests the connection to a SQL Server database.

- Input: None

- Output: None
