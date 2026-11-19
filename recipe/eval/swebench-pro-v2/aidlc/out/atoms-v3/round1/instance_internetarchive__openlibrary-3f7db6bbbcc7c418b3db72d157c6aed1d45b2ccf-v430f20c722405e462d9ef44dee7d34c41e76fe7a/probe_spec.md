### Title

Add ISBNdb dump-entry parsing and non-book format detection for Open Library imports

### Description

Open Library lacks the basic building blocks needed to consume ISBNdb records as a source of bibliographic metadata. There is no module that can turn a raw ISBNdb data-dump entry into a usable Python record, and there is no reliable way to recognize and exclude non-book formats (such as DVDs or audiobooks) based on a record's format description.

### Actual Behavior

- No module exists to read a single ISBNdb dump entry and convert it into a Python dictionary.

- Non-book formats such as DVDs, CDs, cassettes, and audio are not identified, so they cannot be excluded from import.

### Expected Behavior

- A single ISBNdb dump entry can be converted into a Python dictionary, with malformed entries handled gracefully rather than crashing the caller.

- A record's format description can be inspected to determine whether it represents a non-book format.

## Requirements
- The parsing function must accept a single raw entry from an ISBNdb data dump, where each entry is one JSON record, and return that entry decoded as JSON into the corresponding Python dictionary. The returned dictionary must preserve every key/value pair exactly as present in the JSON, including nested lists and non-ASCII string values. When the entry cannot be decoded as JSON the function must not raise; it must skip the entry and return `None`.

- The non-book detection function's word comparison must be case-insensitive, so a format description such as "DVD" or "dvd" both match a list entry "dvd".
