## Title Parse locally reachable IPv4 and IPv6 routes on Linux

## Description

The Linux network facts class does not provide a helper for retrieving locally reachable addresses and prefixes from the Linux local routing tables. A helper is needed to query the IPv4 and IPv6 local route tables and return their `local` entries separated by address family.

## Requirements

- The Linux network facts class must provide a method that returns a dictionary with `ipv4` and `ipv6` keys, each containing a list of locally reachable addresses and prefixes.

- Each `run_command` invocation must receive only the command list as a single positional argument, without additional keyword arguments.

- Only output lines whose first token is `local` must be included, using the second token as the address or prefix.

- Lines beginning with other route types, including `broadcast` and `multicast`, must be excluded.
