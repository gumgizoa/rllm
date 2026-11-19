## Title Parse locally reachable IPv4 and IPv6 routes on Linux

## Description

The Linux network facts class does not provide a helper for retrieving locally reachable addresses and prefixes from the Linux local routing tables. A helper is needed to query the IPv4 and IPv6 local route tables and return their `local` entries separated by address family.

## Requirements

- The method must call `self.module.run_command` with `[<ip executable path>, '-4', 'route', 'show', 'table', 'local']` for IPv4 and `[<ip executable path>, '-6', 'route', 'show', 'table', 'local']` for IPv6.

- Only output lines whose first token is `local` must be included, using the second token as the address or prefix.

- Lines beginning with other route types, including `broadcast` and `multicast`, must be excluded.

- IPv4 entries must be returned in the IPv4 list and IPv6 entries in the IPv6 list, preserving their order in the command output.
