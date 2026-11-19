# Title Normalize Google Books Responses into Open Library Edition Records

## Description
Google Books volume-search responses cannot currently be converted reliably into the edition-record format expected by Open Library. Responses may contain incomplete bibliographic information or return zero or multiple matches, resulting in inconsistent or unreliable metadata.
A response containing exactly one volume should produce a consistently structured Open Library edition record using the available metadata and appropriate defaults for missing optional fields. Responses containing zero or multiple volumes should not produce a record.

## Requirements
- The function must return `None` when the response's volume collection is missing, empty, or contains more than one volume.
