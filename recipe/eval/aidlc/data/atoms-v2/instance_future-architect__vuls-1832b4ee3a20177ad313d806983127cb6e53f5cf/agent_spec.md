# Title: Apple hosts are not supported by Vuls scanning and vulnerability detection


## Description
Vuls currently supports vulnerability scanning on Linux, FreeBSD, and Windows, but it does not treat Apple hosts as a supported platform. When run against an Apple host, Vuls fails to recognize the operating system, does not capture OS family and release information, does not collect installed application metadata, and cannot provide the Apple-specific platform and application identifiers needed for vulnerability matching.

## Requirements
- The `constant` package must expose four Apple platform family identifiers named `MacOSX`, `MacOSXServer`, `MacOS` and `MacOSServer`, covering the legacy client and server product lines and the modern client and server product lines respectively.

- When the family is `MacOSX` or `MacOSXServer`, `config.GetEOL` must match the release by its major and minor version only, ignoring any further component, and must report versions 10.0 through 10.15 as found with standard support already ended.

- When the family is `MacOS` or `MacOSServer`, `config.GetEOL` must match the release by its major version only, ignoring any further component, and must report versions 11, 12 and 13 as found with standard support not ended.

- A dedicated Apple host scanning implementation must be provided, backed by an unexported concrete type named `macos` that carries the distro and family information for the Apple platform.

- The collected application metadata output must be read as a sequence of records separated by blank lines, and the final record must be emitted even when no trailing blank line follows it.

- Trailing tab or whitespace on a value must be trimmed.

- Each discovered application must produce a package entry keyed by the resolved name, whose own name field equals that key, whose version comes from the application's short version string and whose repository comes from its bundle identifier.

- When the short version string or bundle identifier could not be read for an application, the corresponding package field must be empty rather than carrying the unread-value text.

- Parsing of `ifconfig` output into global-unicast IPv4 and IPv6 addresses must be available on the shared base type under the name `parseIfconfig`, and must no longer be defined on the FreeBSD implementation, which must reuse that shared behavior while preserving its existing behavior.

- Existing Linux, Windows and FreeBSD behavior must be preserved, except for FreeBSD reusing the shared `parseIfconfig` behavior.

- Introduce Apple platform family constants in the `constant` package: `MacOSX`, `MacOSXServer`, `MacOS`, and `MacOSServer`, representing legacy and modern client and server product lines.

- `config.GetEOL` must handle Apple families: versions 10.0 through 10.15 under `MacOSX` and `MacOSXServer` must be marked as ended, while versions 11, 12, and 13 under `MacOS` and `MacOSServer` must be treated as supported.

- Add an Apple host detector that runs `sw_vers`, parses `ProductName` and `ProductVersion`, maps recognized product names to the Apple family constants, and returns the product version as the release.

- Implement dedicated Apple host scanning using the unexported concrete type `macos`, which holds the distro and family information for the Apple platform.

- The collected application metadata stdout is a sequence of blank-line-separated records. Trailing tab or whitespace on any value line must be trimmed.

- An unrecognised line tag (anything other than the five record tags) or a line that lacks a `:` separator must produce an error return.

- Each discovered application must produce a `models.Package` entry keyed by the resolved name, with `Version` set from the application's short version string and `Repository` set from its bundle identifier.

- When extraction of the short version string or bundle identifier fails for an application, the corresponding package field must be empty rather than containing error text.

- Move `parseIfconfig` into the shared base type and make it parse `/sbin/ifconfig` output into only global-unicast IPv4 and IPv6 addresses.

- Update FreeBSD to use the shared `parseIfconfig` behavior while preserving existing FreeBSD behavior.

- Preserve existing Linux, Windows, and FreeBSD behavior, except for FreeBSD reusing the shared `parseIfconfig` implementation.

- The installed-application parsing must emit the final record at end of input even when no trailing blank line follows it.

- Each `models.Package` must have its `Name` field set to the resolved package name (identical to its key in the returned map).

- `config.GetEOL` must look up `MacOSX`/`MacOSXServer` by the major.minor of the release (`10.15.7` matches `10.15`) and `MacOS`/`MacOSServer` by the major version (`13.4.1` matches `13`); supported versions must return `found=true` with an EOL entry whose standard support has not ended.

## New Interfaces
No new interfaces are introduced.

No new interfaces are introduced
