# Title: Reachable ports are not reported for affected processes

## Description
Currently, affected processes can show listening ports without indicating which addresses are actually reachable from a scan, making it harder to assess whether a vulnerable package is exposed through an accessible network service.

## Requirements
- A listening endpoint should be described by `ListenPort`, carrying the values `Address`, `Port`, and `PortScanSuccessOn`, where `PortScanSuccessOn` holds the IPs on which that port was confirmed reachable.

- When a process exposes several ports, all of them should be retained, so the existing `AffectedProcess.ListenPorts` field holds them as a collection of `ListenPort` entries.

- The scanner should gather the listening destinations across all packages and return them as a list of plain `address:port` texts, with an `Address` of `"*"` expanded into the server's IPv4 addresses, and duplicates removed.

- Given that list of reachable `address:port` texts, the scanner should record on each `ListenPort` the addresses on which that port was confirmed reachable, matching by plain text comparison with no network access: a `ListenPort` whose `Address` is `"*"` takes every reachable IP whose `Port` matches, a `ListenPort` with a specific address takes only the exact `Address` and `Port` match, and any package or process without listening endpoints is left untouched.

- The scanner should be able to turn one `address:port` text into a `ListenPort` where `Port` is the part after the final colon and `Address` the rest, preserving IPv6 brackets such as `[::1]`, keeping `"*"` as the `Address`, leaving `PortScanSuccessOn` unset, and yielding an empty `Address` and `Port` for empty input.

## New Interfaces
- Path: `/app/models/packages.go`
- Name: `models.ListenPort`
- Type: class
- Input: N/A
- Output: N/A
- Description: Represents a structured endpoint with address, port, and successful port scan results.

- Path: `/app/models/packages.go`
- Name: `models.Package.HasPortScanSuccessOn`
- Type: method
- Input: none
- Output: bool
- Description: Checks if any ListenPort in the package's AffectedProcs has a non-empty PortScanSuccessOn slice.
