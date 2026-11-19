# Title: Configurable log encoding (console / json)

## Describe the bug:

Flipt's configuration does not model the log output format. There is no configuration option in `config.yml` or via environment variables that lets an operator declare whether logs should use the human-readable `console` format or a structured `json` format, and the configuration loader has no typed representation of the chosen encoding.

## Actual Behavior

The `log` section of the configuration has no `encoding` setting. There is no way to express `"json"` (or explicitly `"console"`) as the desired log output format, and the parsed configuration carries no field describing the encoding.

## Expected behavior:

- It must be possible to configure the log output format to `"console"` or `"json"`.

- The configured value must be parsed into a typed value on the loaded configuration so that downstream code can select the appropriate logger behavior in a type-safe way.

- When the encoding setting is omitted, the configuration must default to the `console` encoding.

## Additional context:

Introducing a typed log encoding on the configuration is the foundation for emitting structured logs that integrate with log aggregation pipelines, and keeps the encoding value consistent across deployment environments.

## Requirements
- The console and json encoding constants must be ordered such that the console constant precedes the json constant, reserving the zero value so it is not assigned to either valid encoding.

- The configuration loader must read the encoding setting and, when present, map its string value ("console" or "json") to the corresponding typed encoding constant and store it on the parsed `LogConfig`; an encoding of "json" must resolve to the json constant.

- When the encoding is not provided through either the configuration file or the environment, the default configuration must leave the encoding on `LogConfig` set to the console constant.
