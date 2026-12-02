###Title: Add port scan configuration with scan-technique interpretation.

##Body:
The configuration layer needs a structured way to describe how a host's ports should be scanned, so that more advanced scanning options can later be driven from `config.toml`. This update introduces a per-server port scan configuration type that holds the settings a user supplies.

Users describe scan techniques in the configuration as short string codes. The configuration layer must translate those string codes into a well-defined set of internal scan-technique values so the rest of the system can reason about them consistently. The translation must clearly signal when a code is not one of the supported techniques.

The supported techniques are:
TCP SYN, Connect(), ACK, Window, Maimon scans
TCP Null, FIN, and Xmas scans

The configuration type also needs a cheap way to report whether it carries any settings at all, so that an unconfigured (empty) value can be distinguished from one a user has populated.

Example Configuration:
```
[servers.192-168-0-238.portscan]
scannerBinPath = "/usr/bin/nmap"
hasPrivileged = true
scanTechniques = [...]
sourcePort = "443"
```

## Requirements
- A port scan configuration type must be defined that holds the port scan settings a user supplies, including a scanner binary path, a privilege flag, a list of scan techniques given as string codes, and a source port.

- The conversion of the configured scan-technique string codes into the corresponding internal scan-technique values must preserve the order and count of the input entries, so a single recognized input yields a single-element slice and multiple recognized inputs yield one element per input.

- When the configured scan-technique list is empty, the conversion must return an empty (zero-length) slice rather than a slice containing the not-supported technique value.

- For each configured entry that does not match any supported string code, the conversion must append the not-supported technique value to the result in that entry's position.

- The emptiness check on the port scan configuration must return `true` only when the scanner binary path is empty, the scan-technique list is empty, the source port is empty, and the privilege flag is unset; it must return `false` when any of those fields is set.
