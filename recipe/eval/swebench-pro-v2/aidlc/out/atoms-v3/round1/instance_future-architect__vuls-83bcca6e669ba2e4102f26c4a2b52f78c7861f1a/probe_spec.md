# Title: Reachable ports are not reported for affected processes

## Description
Currently, affected processes can show listening ports without indicating which addresses are actually reachable from a scan, making it harder to assess whether a vulnerable package is exposed through an accessible network service.

## Requirements
- When a process exposes several ports, all of them should be retained.

- The scanner should make available an operation which gathers the listening destinations across all packages and returns them as a list of plain `address:port` texts.

- Given that list of reachable `address:port` texts, the scanner should make available an operation which records on each listening endpoint the addresses on which that port was confirmed reachable.

- The scanner should make available an operation which turns one `address:port` text into a structured listening endpoint.

## New Interfaces
- Description: Checks whether any of the package's affected processes has a listening port confirmed reachable by the port scan.
