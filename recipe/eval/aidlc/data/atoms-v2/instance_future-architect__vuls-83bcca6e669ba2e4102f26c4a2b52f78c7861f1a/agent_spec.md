# Title: Reachable ports are not reported for affected processes

## Description
Currently, affected processes can show listening ports without indicating which addresses are actually reachable from a scan, making it harder to assess whether a vulnerable package is exposed through an accessible network service.

## Requirements
- A listening endpoint should be described by `ListenPort`, carrying the values `Address`, `Port`, and `PortScanSuccessOn`, where `PortScanSuccessOn` holds the IPs on which that port was confirmed reachable.

- When a process exposes several ports, all of them should be retained, so the existing `AffectedProcess.ListenPorts` field holds them as a collection of `ListenPort` entries.

- The scanner should make available, as an operation on the scanner itself, `detectScanDest`, which gathers the listening destinations across all packages and returns them as a list of plain `address:port` texts, with duplicates removed.

- Given that list of reachable `address:port` texts, the scanner should make available, as an operation on the scanner itself, `updatePortStatus`, which records on each `ListenPort` the addresses on which that port was confirmed reachable, matching by plain text comparison with no network access: a `ListenPort` with a specific address takes only the exact `Address` and `Port` match, and a port that matches nothing gets an empty (non-nil) list.

- The scanner should make available an operation which turns one `address:port` text into a structured listening endpoint where `Port` is the part after the final colon and `Address` the rest, preserving IPv6 brackets such as `[::1]`, and yielding an empty `Address` and `Port` for empty input.

## New Interfaces
- Path: `/app/models/packages.go`
- Name: `models.ListenPort`
- Type: class
- Input: N/A
- Output: N/A
- Description: Represents a structured endpoint with address, port, and successful port scan results.

- Description: Checks whether any of the package's affected processes has a listening port confirmed reachable by the port scan.
