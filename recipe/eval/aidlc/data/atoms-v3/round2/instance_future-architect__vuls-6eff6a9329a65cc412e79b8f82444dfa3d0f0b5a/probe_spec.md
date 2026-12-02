# Title
No canonical OS End-of-Life (EOL) lookup, and major version parsing is duplicated across packages.

## Description
There is no way to ask, for a given operating system family and release, whether that release is still supported. Nothing records when the standard support and the extended support of a release end, or whether its support has ended entirely, so callers cannot tell whether a scanned target has reached its End-of-Life, and cannot distinguish a release that only has extended support left from one that has no extended support at all. In addition, the helper that extracts the major version from a version string is unexported and lives in a single package, so other packages cannot reuse it and carry their own copies of the same logic.

## Requirements
- When the new EOL lookup function in package `config` is called with an OS family and a release that have a known mapping, it must return that release's EOL information together with `true`.

- When the lookup function is called with a family and release that have no known mapping, it must return a zero `EOL` value together with `false`.

- The family passed to the lookup function must be the OS family name already used by package `config` (the values of its exported family constants, such as `RedHat` or `Ubuntu`).

- When the standard-support check method is called with a point in time on the value the lookup function returns, it must report `true` when the release's support has ended entirely, when the release only has extended support left (its standard support is already over), or when the given time is after the end of its standard support; otherwise it must report `false`.

- When the extended-support check method is called with a point in time on the value the lookup function returns, it must report `true` when the release's support has ended entirely, when the given time is after the end of its extended support, or, for a release that has no extended support, when the given time is after the end of its standard support.

- When the extended-support check method is called on a release that records no end date for standard support and none for extended support, and whose support has not ended entirely, it must report `false`.

- When the exported `Major` function of package `util` is called with an empty string, it must return the empty string.

- When `Major` is called with a version string, it must return the portion that precedes the first dot, after discarding an optional epoch prefix that ends with a colon.

- The lookup function must return the `EOL` information for the given OS family and release together with a boolean indicating whether a mapping was found; when no mapping exists for the family/release it must report not found and return a zero-value `EOL`.

- `EOL` must be a struct with fields `StandardSupportUntil` of type `time.Time`, `ExtendedSupportUntil` of type `time.Time`, and `Ended` of type `bool`, plus a method checking whether standard support has ended and a method checking whether extended support has ended.

- The standard-support check, given a time `now`, must return `true` when `Ended` is true, or when `ExtendedSupportUntil` is set but `StandardSupportUntil` is zero (meaning the distro has moved past standard into extended-only support), or when `StandardSupportUntil` is set and `now` is after it; otherwise it must return `false`.

- The extended-support check, given a time `now`, must return `true` when `Ended` is true. When both `StandardSupportUntil` and `ExtendedSupportUntil` are zero, it must return `false`. Otherwise it must return `true` when `ExtendedSupportUntil` is set and `now` is after it, or when only `StandardSupportUntil` is set (no extended support exists) and `now` is after it.

- The OS family name constants used to address the mapping (such as `Amazon`, `RedHat`, `CentOS`, `Oracle`, `Ubuntu`, `Debian`, `Alpine`, `FreeBSD`) must be available as exported identifiers in package `config`, keeping their existing string values (for example `RedHat` is `"redhat"`, `Ubuntu` is `"ubuntu"`, `Alpine` is `"alpine"`).

- All EOL dates set on `StandardSupportUntil`/`ExtendedSupportUntil` must use the time `23:59:59` UTC on the given day.

- An exported `Major(version string) string` function must be added in `util/util.go` that returns the major version of a version string: an empty input returns the empty string, an optional epoch prefix before a `:` is stripped, and the result is the portion preceding the first `.` (for example `"4.1"` and `"0:4.1"` both yield `"4"`). Existing callers that previously used package-local major-version helpers must be updated to use this shared function.

## New Interfaces
- Name: `EOL`

- Type: struct

- Input: NA

- Output: NA

- Description: Holds the End-of-Life information of an OS release: when its standard support ends, when its extended support ends, and whether its support has ended entirely.

- Path: `util/util.go`

- Name: `Major`

- Type: function

- Input: `version string`

- Output: `string`

- Description: Returns the major version component of a version string, stripping an optional epoch prefix before a colon and truncating at the first dot.

- Input: None

- Output: None

- Description: Models OS End-of-Life information with `StandardSupportUntil` (`time.Time`), `ExtendedSupportUntil` (`time.Time`), and `Ended` (`bool`) fields.

- Description: Reports whether standard support has ended at the given time, accounting for the `Ended` flag and extended-only distros.

- Description: Reports whether extended support has ended at the given time, returning false when no support dates are set.
