## Title: Collection operations repeatedly fetch the same metadata


### Description
Currently, installing or downloading collections can repeatedly retrieve the same server metadata while resolving available versions and dependencies, causing unnecessary network work and making collection operations slower than needed.

## Requirements
- The `GalaxyAPI` initializer should accept a parameter for skipping cached server responses, defaulting to `True`, and a parameter for discarding existing cached responses, defaulting to `False`; their cache lifecycle effects should apply on every construction, including when no galaxy context is supplied.

- The cache location should be taken from the configured `GALAXY_CACHE_DIR` value read at the moment the initializer runs, so an overridden default is honored rather than a value captured once at import time.

- With the default skip-cache setting, a freshly built `GalaxyAPI` should hold no in memory cache (its `_cache` attribute should be `None`) and should not create, read, or alter the cache store under `GALAXY_CACHE_DIR`.

- When the parameter for discarding cached responses is enabled, any existing cache store should be removed before any other cache action, regardless of the skip-cache setting; afterward, with caching enabled it should be recreated as a freshly initialized store, and with the skip-cache setting enabled it should remain absent.

- The cache store must be written with `json.dumps` default formatting, so a freshly created or reset store contains exactly the bytes `{"version": 1}` (no indent, no trailing newline).

- The world-writable warning must be emitted exactly once via `display.warning(msg)` with the message as the sole positional argument.

- During construction, the `warning` method of `Display` must be called exactly once, and only for the world-writable case; no other cache diagnostic may go through that method.

- `GALAXY_CACHE_DIR` must be a registered configuration setting present in the base configuration definitions (`C.config._base_defs`) with a usable default directory path, so that `GalaxyAPI(None, "test", "https://galaxy.ansible.com/api/")` can be constructed with no galaxy context and no explicit cache configuration.
