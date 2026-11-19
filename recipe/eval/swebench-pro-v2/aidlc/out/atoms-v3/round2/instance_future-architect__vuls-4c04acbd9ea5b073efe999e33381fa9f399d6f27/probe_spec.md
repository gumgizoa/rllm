# Tittle 
Distinguish New, Changed, and Resolved Vulnerabilities in Diff Reports

## Description
When comparing current vulnerability scan results with previous results, diff reports do not clearly distinguish newly detected or changed vulnerabilities from vulnerabilities that have been resolved. This makes it difficult to understand whether the security posture is improving or degrading. Users need diff output that identifies newly detected or changed CVEs with a `+` marker and resolved CVEs with a `-` marker, with options to show only new or changed vulnerabilities, only resolved vulnerabilities, or both.

## Requirements
- Diff reporting must support separately including newly detected or changed vulnerabilities, resolved vulnerabilities, or both.

- CVEs that are present only in the current scan result must be treated as newly detected and marked with the plus (newly detected or changed) status.

- CVEs that are present in both current and previous scan results but have updated vulnerability information must be treated as changed and marked with the plus (newly detected or changed) status.

- CVEs that are present only in the previous scan result must be treated as resolved and marked with the minus (resolved) status.

- Unchanged CVEs must be excluded from diff results.

- When only plus diff is requested, the result must include only newly detected or changed CVEs marked with the plus status.

- When only minus diff is requested, the result must include only resolved CVEs marked with the minus status.

- When both plus and minus diff are requested, the result must include newly detected or changed CVEs marked with the plus status and resolved CVEs marked with the minus status in the same result set.

- The `report` package must end up with exactly one diff comparison entry point: it accepts current scan results, previous scan results, a plus-enable boolean, and a minus-enable boolean, and returns the filtered `models.ScanResults` directly with no error return.

- The pre-existing two-parameter diff comparison that returns an error must be reshaped in place into that four-parameter form. It must not be preserved, wrapped, shimmed, or delegated to alongside a new comparator: no two-parameter diff comparison may remain in the `report` package once the change is complete.

- For each diffed `ScanResult`, the resulting `Packages` map must contain entries only for packages referenced by retained CVEs. Packages for plus-status CVEs must come from the current scan result, and packages for minus-status CVEs must come from the previous scan result.

- Existing full diff behavior must continue to include both plus and minus changes, while separate plus-only and minus-only options must allow users to limit the diff output to one change type.
