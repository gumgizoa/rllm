# Title: Configuration options for listed servers are not resolved consistently

## Description
Currently, the configuration options defined for each listed server are not recognized when settings are gathered, so default values such as timeouts are not applied and per-server options are not resolved, producing incomplete or inaccurate configuration results.

## Requirements
- When option definitions are registered for listed servers, empty or falsy entries should be skipped so that only real servers are taken into account.

- When the supported Galaxy server options are looked up, the names `url`, `username`, `password`, `token`, `auth_url`, `api_version`, `validate_certs`, `client_id`, and `timeout` should be discoverable through `GALAXY_SERVER_DEF` available from `ansible.config.manager`, with `url` treated as required.

- When optional defaults apply to a Galaxy server, the extra settings available from `ansible.config.manager` should make `token` default to `None`, and `timeout` take its default from `GALAXY_SERVER_TIMEOUT` unless one is already set.

## New Interfaces
- Path: `lib/ansible/config/manager.py`
- Name: `ConfigManager.load_galaxy_server_defs`
- Type: method
- Input: self, server_list (iterable of str)
- Output: None
- Description: Dynamically registers configuration definitions for each Galaxy server in the server_list.
