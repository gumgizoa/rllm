# Title: Add a helper to select the best available locale for parsing command output

## Description:

Ansible modules frequently invoke external tools and must parse their human-readable output. The correctness of that parsing depends on the active locale: the C locale often lacks proper Unicode handling, which can lead to incorrect decoding, parsing errors, or inconsistent behavior, whereas UTF-8 capable locales (for example `C.utf8` or `en_US.utf8`) handle that text reliably. When a UTF-8 capable locale is installed on the host but the code unconditionally selects the C locale, modules can exhibit Unicode-related issues even though a better locale was available.

To address this, the common utilities shared by Ansible modules should provide a reusable helper that inspects the locales the system actually reports as installed (via the `locale` tool) and returns the most appropriate one for parsing output, preferring a UTF-8 capable locale when present and using the C locale only as a last resort.

## Expected Behavior

A helper should enumerate the locales reported by the system and return the first locale, from an ordered list of preferred locales, that is actually present among them.

## Requirements
- A caller-supplied preference list must take precedence over the default list, so the first matching entry from the caller's list is returned.
