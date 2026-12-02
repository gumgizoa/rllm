## Title: Collection operations repeatedly fetch the same metadata


### Description
Currently, installing or downloading collections can repeatedly retrieve the same server metadata while resolving available versions and dependencies, causing unnecessary network work and making collection operations slower than needed.

## Requirements
- Collection install and download should offer a way to skip using any existing cached server responses, and a separate way to discard existing cached responses before execution continues; these map to options on the `GalaxyAPI` initializer, the skip-cache option defaulting to `True` and the clear-cache option defaulting to `False`, whose cache lifecycle effects should apply on every construction, including when no galaxy context is supplied.

- The cache location should be taken from the configured `GALAXY_CACHE_DIR` value read at the moment the initializer runs, so an overridden default is honored rather than a value captured once at import time.

- With the default skip-cache setting (`True`), a freshly built `GalaxyAPI` should hold no in memory cache (its `_cache` attribute should be `None`) and should not create, read, or alter the cache store under `GALAXY_CACHE_DIR`.

- When the skip-cache option is `False`, the directory named by `GALAXY_CACHE_DIR` should be created with mode `0o700` when missing before any cache access, and when the cache store does not yet exist it should be created as a JSON object containing only a version field set to `1`, with mode `0o600`.

- When the clear-cache option is `True`, any existing cache store should be removed before any other cache action, regardless of the skip-cache option; afterward, with the skip-cache option `False` it should be recreated as a JSON object containing only a version field set to `1`, with mode `0o600`, and with the skip-cache option `True` it should remain absent.

- The cache store must be written with `json.dumps` default formatting, so a freshly created or reset store contains exactly the bytes `{"version": 1}` (no indent, no trailing newline).

- The world-writable warning must be emitted exactly once via `display.warning(msg)` with the message as the sole positional argument.

- During construction, the `warning` method of `Display` must be called exactly once, and only for the world-writable case; no other cache diagnostic may go through that method.

- `GALAXY_CACHE_DIR` must be a registered configuration setting present in the base configuration definitions (`C.config._base_defs`) with a usable default directory path, so that `GalaxyAPI(None, "test", "https://galaxy.ansible.com/api/")` can be constructed with no galaxy context and no explicit cache configuration.
