# Title: Configuration options for listed servers are not resolved consistently

## Description
Currently, the configuration options defined for each listed server are not recognized when settings are gathered, so default values are not applied and per-server options are not resolved, producing incomplete or inaccurate configuration results.

## Requirements
- When the supported Galaxy server options are looked up, the server address option should be treated as required.
