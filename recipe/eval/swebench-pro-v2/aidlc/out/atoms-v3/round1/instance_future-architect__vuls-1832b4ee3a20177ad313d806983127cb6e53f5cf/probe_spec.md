# Title: macOS hosts are not supported by Vuls scanning and vulnerability detection


## Description
Vuls currently supports vulnerability scanning on Linux, FreeBSD, and Windows, but it does not treat macOS as a supported platform. When run against an Apple host, the scanner fails to recognize the operating system, does not capture OS family and release information, does not collect installed application metadata, and cannot provide the Apple-specific platform and application identifiers needed for vulnerability matching.

## Requirements
- The metadata output supplied to the installed-application parser must be read as a sequence of records separated by blank lines.

- When the application's version or bundle identifier could not be read for an application, the corresponding package field must be empty rather than carrying the unread-value text.

- Parsing of `ifconfig` output must be available on the shared base scanner type under the name `parseIfconfig`, and must no longer be defined on the FreeBSD scanner, which must reuse that shared behavior while preserving its existing behavior.

- Existing Linux, Windows and FreeBSD behavior must be preserved, except for FreeBSD reusing the shared `parseIfconfig` behavior.

- Add a macOS detector that runs `sw_vers`, parses `ProductName` and `ProductVersion`, maps recognized product names to the Apple family constants, and returns the product version as the release.

- An unrecognised line tag (anything other than the five record tags) or a line that lacks a separator must produce an error return.

- Move `parseIfconfig` into the shared base scanner type.

- Update FreeBSD to use the shared `parseIfconfig` behavior while preserving existing FreeBSD behavior.

- Preserve existing Linux, Windows, and FreeBSD behavior, except for FreeBSD reusing the shared `parseIfconfig` implementation.

## New Interfaces
No new interfaces are introduced.

No new interfaces are introduced
