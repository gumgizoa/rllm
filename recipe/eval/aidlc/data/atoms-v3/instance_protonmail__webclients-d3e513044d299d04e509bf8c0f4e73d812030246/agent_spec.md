# Standardizing mail metrics helper functions.

## Description.

The mail web application includes helper functions used to prepare data for metrics. Currently, mailbox identifiers and page size configuration may not be consistently standardized, which could lead to incorrect or unclear metric labels. To ensure reliable metrics, these helpers must normalize mailbox IDs and page size values.

## Actual Behavior.

Mailbox identifiers may be inconsistent for user-defined labels or built-in system labels, and the page size configuration may produce non-standard string values or fail when the configuration is missing or undefined.

## Expected Behavior. 

Mailbox identifiers and page size values should be consistent and produce predictable outputs, even when the mail configuration is missing or when labels are custom, ensuring metrics can be accurately interpreted and used for analysis.

## Requirements
- Implement a helper function that normalizes mailbox identifiers for metrics by returning "custom" for user-defined labels/folders and returning the original label ID unchanged (cast as `MAILBOX_LABEL_IDS`) for built-in system mailboxes.

- Implement a helper function that converts the mail configuration page size to the standardized string values "50", "100", or "200", returning "50" when the mail configuration is missing or the page size is undefined.
