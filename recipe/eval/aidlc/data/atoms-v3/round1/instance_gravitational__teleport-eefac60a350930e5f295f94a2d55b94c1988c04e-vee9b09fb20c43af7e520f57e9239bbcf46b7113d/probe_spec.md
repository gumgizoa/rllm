# Title: Lack of utility functions for extracting system metadata


## Description
Teleport has no reusable way to obtain the identifying metadata a Linux host publishes about itself. The device identifiers exposed under the DMI directory are not read at all, and the distribution fields exposed in the operating system release file are only read ad hoc by the one caller that needs them, so neither is available as a structured value that other code can consume.

Nothing carries either set of values in a defined shape. Internal features that depend on system metadata, such as device verification for trust and provisioning, have nothing to build on.

## Requirements
- `DMIInfoFromSysfs()` should delegate to the filesystem-based DMI reading function using a filesystem rooted at `/sys/class/dmi/id`.

- `ParseOSRelease()` should open `/etc/os-release`, read its contents, and return a populated OS release structure and any error encountered.

## New Interfaces
- Name: `DMIInfoFromSysfs`

- Type: function

- Input: NA

- Output: a pointer to the DMI information structure, and an error

- Description: Reads DMI info from /sys/class/dmi/id/.

- Name: `ParseOSRelease`

- Type: function

- Input: NA

- Output: a pointer to the OS release structure, and an error

- Description: Reads the /etc/os-release contents.

- Input: None

- Output: None
