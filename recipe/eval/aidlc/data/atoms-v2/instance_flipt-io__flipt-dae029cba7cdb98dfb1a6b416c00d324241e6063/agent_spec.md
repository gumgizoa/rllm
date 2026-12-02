## Title: importing flags and segments fails when some already exist in the database

### Description
Currently, importing flags and segments that already exist in the database causes the import to fail, leaving no way to add only the new items to an existing configuration.

## Requirements
- The import should accept a new argument that lets it continue without dropping data, leaving already present flags and segments in place instead of failing on conflicts. All callers (including the CLI import command and any benchmark/fuzz helpers) must pass this argument.

- When this setting is active, flags and segments whose key already exists in the target namespace should be left untouched rather than recreated, and only the genuinely new ones should end up created.

- With the setting disabled the import should behave exactly as it did before and issue no calls listing the existing flags and segments.

- The CLI import command should expose a `--skip-existing` boolean flag (default `false`, described as importing only new data) whose value is forwarded as the new argument to the import method.
