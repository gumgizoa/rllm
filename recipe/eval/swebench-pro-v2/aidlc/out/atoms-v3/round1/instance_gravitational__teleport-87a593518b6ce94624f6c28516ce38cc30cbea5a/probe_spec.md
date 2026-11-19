# Title
SQL Server database connections cannot be diagnosed by the database connection check

## Description
Currently, the database connection check cannot verify connections to SQL Server databases, so users are unable to determine or categorize why their SQL Server connection attempts fail, leaving connectivity problems hard to troubleshoot.

## Requirements
- A SQL Server pinger must be available so connectivity to a SQL Server database can be verified.

- The SQL Server pinger must be able to report a refused connection.

- The SQL Server pinger must be able to report an invalid database user.

- The SQL Server pinger must be able to report an invalid database name.

- The existing MySQL and Postgres pingers and their error categorization must keep their current behavior.

- A SQL Server connection tester should be available so connectivity to a SQL Server database can be verified.

- The pre-existing MySQL and Postgres pingers and their error-categorization predicates must keep working; their tests build and run in the same package.
