# Title Support WPScan Enterprise fields in WordPress vulnerability ingestion

## Description
WordPress vulnerability ingestion currently handles the basic WPScan response shape, but enriched fields from WPScan Enterprise responses are not consistently represented in the generated vulnerability records.
When Enterprise data is available, converted records should preserve the vulnerability summary text, proof-of-concept details, CVSS v3 rating, vector, and severity, the introduced version, and fixed-version information, along with existing identifiers, public references, and vulnerability classification. Any separately reported issue-publication date is retained on the deserialized response model for completeness but must not overwrite the vulnerability record's publication or last-modification timestamps.

## Requirements
- The deserialized issue-publication date value is retained on the response model for completeness only and must not be propagated to the generated vulnerability record's publication timestamp.

- The WPScan deserialization models used for this conversion must remain internal to the detector package, and no new public APIs or public interface changes should be introduced.

## New Interfaces
No new interfaces are introduced.
