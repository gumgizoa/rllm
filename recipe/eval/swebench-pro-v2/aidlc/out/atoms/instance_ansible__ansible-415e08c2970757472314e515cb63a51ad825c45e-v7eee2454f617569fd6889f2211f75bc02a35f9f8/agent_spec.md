# Title: Add a helper to select the best available locale for parsing command output

## Description:

Ansible modules frequently invoke external tools and must parse their human-readable output. The correctness of that parsing depends on the active locale: the `C` locale often lacks proper Unicode handling, which can lead to incorrect decoding, parsing errors, or inconsistent behavior, whereas UTF-8 capable locales (for example `C.utf8` or `en_US.utf8`) handle that text reliably. When a UTF-8 capable locale is installed on the host but the code unconditionally selects `C`, modules can exhibit Unicode-related issues even though a better locale was available.

To address this, the common module utilities should provide a reusable helper that inspects the locales the system actually reports as installed (via the `locale` tool) and returns the most appropriate one for parsing output, preferring a UTF-8 capable locale when present and using `C` only as a last resort.

## Expected Behavior

A helper should enumerate the locales reported by the system and return a locale from an ordered list of preferences that is actually present among them. When the caller does not supply a preference list, a sensible default order should be used that favors UTF-8 capable locales.

## Requirements
- A helper named `get_best_parsable_locale` must exist at `ansible/module_utils/common/locale.py` and return a locale name (`str`) suitable for parsing command output when Unicode parameters are involved.

- Its signature must be `get_best_parsable_locale(module, preferences=None)`, where `module` is an `AnsibleModule`-compatible object exposing `get_bin_path` and `run_command`, and `preferences` is an optional ordered list of locale names.

- The helper must locate the `locale` executable via `module.get_bin_path("locale")` and enumerate the installed locales by running `module.run_command([locale, '-a'])`.

- Available locales must be parsed from the command's stdout by splitting on newlines; blank lines must be ignored.

- A caller-supplied `preferences` list must take precedence over the default list, so the first matching entry from the caller's list is returned.

## New Interfaces
- Path: `lib/ansible/module_utils/common/locale.py`
- Name: `locale.py`
- Type: file
- Input: N/A
- Output: N/A
- Description: New module providing locale-selection utilities for Ansible modules.

- Path: `lib/ansible/module_utils/common/locale.py`
- Name: `get_best_parsable_locale`
- Type: function
- Input: module: AnsibleModule-compatible object, preferences: list or None
- Output: str
- Description: Returns the first preferred locale that is actually installed on the system.
