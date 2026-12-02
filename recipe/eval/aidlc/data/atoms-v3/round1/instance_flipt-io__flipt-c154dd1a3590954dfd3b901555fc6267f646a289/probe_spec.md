# Flipt Configuration Lacks a metadata Section for Version Check Preferences

## Description

Flipt's configuration structure has no metadata section for application-level settings. In particular, there is no way to express whether the application should check for newer versions of Flipt at startup, so that preference cannot be represented in the configuration model.

## Current Behavior

The top-level `Config` structure exposes sections such as log, ui, cors, cache, server, and database, but it has no metadata section and no option describing version-check behavior.

## Expected Behavior

`Config` should gain a metadata section that holds application-level options, starting with a preference for whether the startup version check should run.

The deliverable is the configuration model only: the metadata section on `Config`, its option, and its default value. Wiring an actual runtime version check, or reading a user-supplied value out of a config file, is not part of this task.

## Requirements

- Add a metadata section to `Config`.

- The configuration package must continue to build, load, and validate without regression.
