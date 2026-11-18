**Title:** Server host enumeration lacks CIDR expansion and IP exclusion support

**Description:**
The target-enumeration logic accepts only single IP addresses or hostnames and does not support CIDR notation or excluding specific addresses or subranges. As a result, ranges are not expanded into individual targets, and exclusions cannot be applied or validated.

**Current Behavior:**
Providing a CIDR is treated as a literal value rather than expanded into addresses. Ignore values cannot be used to exclude specific IPs or subranges, and invalid ignore entries are not validated.

**Expected Behavior:**
Enumeration should accept IPv4/IPv6 CIDR notation and deterministically enumerate discrete targets from the range, while a list of ignore values should remove listed IPs or CIDR subranges from that set. Non-IP host strings should be treated as a single literal target. Invalid ignore entries should cause a clear validation error, and excessively broad IPv6 masks that cannot be safely enumerated should also error.

**Steps to Reproduce:**

- Enumerate from a CIDR with optional ignore entries and observe that the range is not expanded and exclusions are not applied.

- Repeat with a non-IP host string (e.g., `ssh/host`) and observe inconsistent treatment as a single literal target.

- Repeat with an IPv6 CIDR and with a broader mask (e.g., `/32`), and observe missing or incorrect enumeration and lack of validation errors.

## Requirements
- A helper (`isCIDRNotation`) must determine whether a host string is CIDR notation.

- `enumerateHosts(host string) ([]string, error)` must return a single-element slice containing the input when `host` is a plain address or a non-IP hostname; for a valid CIDR it must return the addresses of the network; it must return an error for an invalid CIDR or for a mask too broad to enumerate.

- `hosts(host string, ignores []string) ([]string, error)` must return the host addresses after removing the ignored ones.

- When the resulting set of addresses is empty, `hosts` must return an initialized empty slice (`[]string{}`), never a nil slice, and must not return an error.

- `hosts` must return an error when `host` is an invalid CIDR or when its mask is too broad to enumerate.

- A non-IP value such as `ssh/host` must be treated as a single literal target.

- An IPv6 mask too broad to enumerate safely, such as `/32`, must return an error.

## New Interfaces

No new interfaces are introduced.
