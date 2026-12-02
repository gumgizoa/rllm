# Title
No canonical OS End-of-Life (EOL) lookup.

## Description
There is no way to ask, for a given operating system family and release, whether that release is still supported. Nothing records when the standard support and the extended support of a release end, or whether its support has ended entirely, so callers cannot tell whether a scanned target has reached its End-of-Life, and cannot distinguish a release that only has extended support left from one that has no extended support at all.

## Requirements
- When the EOL lookup function is called with an OS family and a release that have a known mapping, it must return that release's EOL information together with `true`.

- When the EOL lookup function is called with a family and release that have no known mapping, it must return a zero `EOL` value together with `false`.

- For Red Hat Enterprise Linux, release `6` must be found with standard support ending on `2020-11-30` and extended support ending on `2024-06-30`; releases `7` and `8` must be found, still within standard support and with no extended support; release `9` must not be found.

- For the RHEL-compatible OL distribution, release `6` must be found with standard support ending on `2021-03-01` and extended support ending on `2024-03-01`; releases `7` and `8` must be found, still within standard support and with no extended support; release `9` must not be found.

- For the Canonical distribution, release `14.04` must be found with its standard support already over and extended support ending on `2022-04-01`; release `14.10` must be found with its support ended entirely; release `16.04` must be found with standard support ending on `2021-04-01` and extended support ending on `2024-04-01`; release `18.04` must be found with standard support ending on `2023-04-01` and extended support ending on `2028-04-01`; release `21.04` must be found with standard support ending on `2022-01-01`; release `12.10` must not be found.

- For the musl-based minimal distribution, version `3.9` must be found with its support ended entirely; versions `3.10`, `3.11` and `3.12` must be found, still within standard support; version `3.13` must not be found.

- For the BSD family, version `10` must be found with its support ended entirely; version `11` must be found with standard support ending on `2021-09-30`; version `12` must be found with standard support ending on `2024-06-30`.

- The EOL lookup function must return the `EOL` information for the given OS family and release together with a boolean indicating whether a mapping was found; when no mapping exists for the family/release it must report not found and return a zero-value `EOL`.

- `EOL` must be a struct with fields `StandardSupportUntil` of type `time.Time`, `ExtendedSupportUntil` of type `time.Time`, and `Ended` of type `bool`, plus methods `IsStandardSupportEnded` and `IsExtendedSuppportEnded` (note: three p's in `Suppport`).

- All EOL dates set on `StandardSupportUntil`/`ExtendedSupportUntil` must use the time `23:59:59` UTC on the given day.

- For Red Hat Enterprise Linux (keyed on major version), releases 3, 4 and 5 must be `Ended: true`; release 6 must have `StandardSupportUntil` of `2020-11-30` and `ExtendedSupportUntil` of `2024-06-30`; releases 7 and 8 must have a `StandardSupportUntil` and no extended date (supported); release 9 must be not found.

- For the RHEL-compatible OL distribution (keyed on major version), releases 3, 4 and 5 must be `Ended: true`; release 6 must be found with `StandardSupportUntil` of `2021-03-01` and `ExtendedSupportUntil` of `2024-03-01`; releases 7 and 8 must have a `StandardSupportUntil` and no extended date (supported); release 9 must be not found.

- For the Canonical distribution (keyed on the full release string), `14.04` must have only `ExtendedSupportUntil` set (`2022-04-01`, no `StandardSupportUntil`) so that `IsStandardSupportEnded` returns `true` for any date; `14.10` must be `Ended: true`; `16.04` must have `StandardSupportUntil` of `2021-04-01` and `ExtendedSupportUntil` of `2024-04-01`, and `18.04` must have `StandardSupportUntil` of `2023-04-01` and `ExtendedSupportUntil` of `2028-04-01`; `21.04` must have `StandardSupportUntil` of `2022-01-01`; `12.10` must be not found.

- For the musl-based minimal distribution (keyed on the full release string), versions 3.9 and earlier must be `Ended: true`; versions 3.10, 3.11 and 3.12 must be found and supported (a `StandardSupportUntil` set, not ended); version 3.13 must be not found (absent from the map).

- For the BSD family (keyed on major version), version 10 and earlier must be `Ended: true`; version 11 must have `StandardSupportUntil` of `2021-09-30`; version 12 must have `StandardSupportUntil` of `2024-06-30` (supported).

## New Interfaces
- Name: `EOL`

- Type: struct

- Input: NA

- Output: NA

- Description: Holds the End-of-Life information of an OS release: when its standard support ends, when its extended support ends, and whether its support has ended entirely.

- Name: `EOL.IsStandardSupportEnded`

- Type: method

- Input: `now time.Time`

- Output: `bool`

- Description: Reports whether standard support has ended at the given time.

- Name: `EOL.IsExtendedSuppportEnded`

- Type: method

- Input: `now time.Time`

- Output: `bool`

- Description: Reports whether extended support has ended at the given time (name intentionally spelled with three p's in `Suppport`).

- Input: None

- Output: None

- Description: Models OS End-of-Life information with `StandardSupportUntil` (`time.Time`), `ExtendedSupportUntil` (`time.Time`), and `Ended` (`bool`) fields.

- Description: Reports whether standard support has ended at the given time.

- Description: Reports whether extended support has ended at the given time (name intentionally spelled with three p's in `Suppport`).
