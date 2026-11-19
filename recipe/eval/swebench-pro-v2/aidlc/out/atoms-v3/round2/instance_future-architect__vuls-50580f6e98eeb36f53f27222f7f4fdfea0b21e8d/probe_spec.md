# Title Support WPScan Enterprise fields in WordPress vulnerability ingestion

## Description
WordPress vulnerability ingestion currently handles the basic WPScan response shape, but enriched fields from WPScan Enterprise responses are not consistently represented in the generated vulnerability records.
When Enterprise data is available, converted records should preserve the vulnerability's descriptive text, proof-of-concept details, CVSS v3 scoring, vector, and severity, the introduced version, and fixed-version information, along with existing identifiers, public references, and vulnerability classification. The vulnerability record's publication timestamp is taken from the response's record-creation timestamp (`created_at`) and its last-modification timestamp from the response's record-update timestamp (`updated_at`); any separately reported issue-publication date is retained on the deserialized response model for completeness but must not overwrite these record timestamps.
When those Enterprise fields are absent or null, ingestion should still complete successfully and produce consistent vulnerability records without fabricating missing enriched data.

## Requirements
- The deserialized issue-publication date value is retained on the response model for completeness only and must not be propagated to the generated vulnerability record's publication timestamp.
- The generated vulnerability record's publication timestamp must be sourced from the response's `created_at` field, and its last-modification timestamp from `updated_at`.

- When `references.url` values are present, they must be preserved as vulnerability references.

- When the proof-of-concept or introduced-version values are present, they must be recorded in the generated CVE content optional fields map.

- When optional Enterprise fields are absent or null, conversion must complete without error and must not populate fabricated values.

- The generated vulnerability record must preserve the CVE identifier, title, vulnerability type, publication timestamp (sourced from the response's `created_at`), last-modification timestamp (sourced from the response's `updated_at`), confidence, package name, and fixed version information.

- The WPScan deserialization models used for this conversion must remain internal to the detector package, and no new public APIs or public interface changes should be introduced.

## New Interfaces
No new interfaces are introduced.
