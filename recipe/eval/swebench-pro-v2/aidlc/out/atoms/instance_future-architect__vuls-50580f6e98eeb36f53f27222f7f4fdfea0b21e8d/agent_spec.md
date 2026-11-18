# Title Support WPScan Enterprise fields in WordPress vulnerability ingestion

## Description
WordPress vulnerability ingestion currently handles the basic WPScan response shape, but enriched fields from WPScan Enterprise responses are not consistently represented in the generated vulnerability records.
When Enterprise data is available, converted records should preserve the vulnerability description, proof-of-concept details, CVSS v3 score, vector, and severity, the introduced version, and fixed-version information, along with existing identifiers, public references, and vulnerability classification. Any separately reported issue-publication date is retained on the deserialized response model for completeness but must not overwrite the record's publication or last-modification timestamps.

## Requirements
- WPScan response deserialization must support Enterprise response fields for WordPress vulnerabilities, including `published_date`, `description`, `poc`, `cvss`, `verified`, `fixed_in`, and `introduced_in`. The deserialized `published_date` value is retained on the response model for completeness only and must not be propagated to the generated vulnerability record's publication timestamp.

- The WPScan CVSS object must accept `score` as a JSON string and convert it to the internal CVSS v3 score as a floating-point value, while preserving the CVSS v3 vector and severity.

- When `references.url` values are present, they must be preserved as vulnerability references.

- The generated CVE content optional fields map must still be initialized as an empty map when no optional values are present.

- The WPScan deserialization models used for this conversion must remain internal to the detector package, and no new public APIs or public interface changes should be introduced.

## New Interfaces
No new interfaces are introduced.
