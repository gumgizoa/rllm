# Title: Configuration options for listed servers are not resolved consistently

## Description
Currently, the configuration options defined for each listed server are not recognized when settings are gathered, so default values such as timeouts are not applied and per-server options are not resolved, producing incomplete or inaccurate configuration results.

## Requirements
- When servers are named in `GALAXY_SERVER_LIST`, the option definitions for each one should be registered, skipping empty or falsy entries so that only real servers are taken into account.

- When a required Galaxy server option such as `url` has no configured value, resolving that server's configuration should fail by raising a dedicated required-option exception, so that a missing required option is reported distinctly from other configuration errors.

- When the supported Galaxy server options are looked up, the names `url`, `username`, `password`, `token`, `auth_url`, `api_version`, `validate_certs`, `client_id`, and `timeout` should be discoverable, with `url` treated as required.

- When optional defaults apply to a Galaxy server, the extra settings should make `token` default to `None`.

- When a galaxy server timeout is resolved, an explicit command value should take precedence over a per-server setting, which should in turn take precedence over the global Galaxy server timeout fallback, settling on 60 when nothing is configured.

- When the `ansible-galaxy` collection command builds its server connections, each server's resolved options such as `client_id` should be applied so that a configured value like `galaxy-ng` reaches the matching server.

## New Interfaces
- Type: class
- Output: N/A (exception)
- Description: Exception class raised when a required configuration option is missing for plugins or Galaxy server definitions.
