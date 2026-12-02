## Title: Collection operations repeatedly fetch the same metadata


### Description
Currently, installing or downloading collections can repeatedly retrieve the same server metadata while resolving available versions and dependencies, causing unnecessary network work and making collection operations slower than needed.

## Requirements
- Cache behaviour maps to `no_cache` and `clear_response_cache` on the `GalaxyAPI` initializer.

- The cache location should be taken from the configured cache directory setting read at the moment the initializer runs, so an overridden default is honored rather than a value captured once at import time; the cache is a single store, named `api.json`, located directly under that directory, shared across Galaxy servers and not separated per server.

- With `no_cache=True`, a freshly built `GalaxyAPI` should hold no in memory cache (its `_cache` attribute should be `None`) and should not create, read, or alter the `api.json` store under the cache directory.

- When `no_cache=False`, the configured cache directory should be created with mode `0o700` when missing before any cache access, and when the `api.json` store does not yet exist it should be created as a JSON object containing only a version field set to `1`, with mode `0o600`.

- When `no_cache=False` and the `api.json` store already exists, a valid JSON object whose top level version field equals `1` should be left untouched in both content and permissions, including when its permissions are `0o655`; otherwise the content should be rewritten in place to a JSON object containing only a version field set to `1`, preserving the existing permissions such as `0o664` without applying any mode change.

- When the `api.json` store has any world writable bit set, as with permissions `0o666`, a single warning should be emitted with the exact text `Galaxy cache has world writable access (<path>), ignoring it as a cache source.` where `<path>` is the full path to the store file; the content and permissions should remain unchanged, and the resulting `GalaxyAPI` should hold no in memory cache (its `_cache` attribute should be `None`).

- The `api.json` store must be written with `json.dumps` default formatting, so a freshly created or reset store contains exactly the bytes `{"version": 1}` (no indent, no trailing newline).

- The cache directory setting must have a usable default directory path, so that `GalaxyAPI(None, "test", "https://galaxy.ansible.com/api/")` can be constructed with no galaxy context and no explicit cache configuration.
