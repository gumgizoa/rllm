**Title:** Server host enumeration lacks CIDR expansion and IP exclusion support

**Description:**
The target-enumeration logic accepts only single IP addresses or hostnames and does not support CIDR notation or excluding specific addresses or subranges. As a result, ranges are not expanded into individual targets, and exclusions cannot be applied or validated.

**Current Behavior:**
Providing a CIDR is treated as a literal value rather than expanded into addresses. Ignore values cannot be used to exclude specific IPs or subranges, and invalid ignore entries are not validated.

**Expected Behavior:**
Enumeration should accept IPv4/IPv6 CIDR notation and deterministically enumerate discrete targets from the range, while a list of ignore values should remove listed IPs or CIDR subranges from that set. Invalid ignore entries should cause a clear validation error.

**Steps to Reproduce:**

- Enumerate from a CIDR with optional ignore entries and observe that the range is not expanded and exclusions are not applied.

- Repeat with an IPv6 CIDR and observe missing or incorrect enumeration.

## New Interfaces

No new interfaces are introduced.
