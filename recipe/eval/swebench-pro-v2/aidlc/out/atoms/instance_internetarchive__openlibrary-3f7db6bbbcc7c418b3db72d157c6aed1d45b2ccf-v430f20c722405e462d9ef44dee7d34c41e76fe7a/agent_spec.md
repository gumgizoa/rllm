### Title

Add ISBNdb dump-record parsing and non-book format detection for Open Library imports

### Description

Open Library lacks the basic building blocks needed to consume ISBNdb records as a source of bibliographic metadata. There is no module that can turn a raw ISBNdb data-dump entry into a usable Python record, and there is no reliable way to recognize and exclude non-book formats (such as DVDs or audiobooks) based on a record's format description.

### Actual Behavior

- No module exists to read a single ISBNdb dump entry and convert it into a Python dictionary.

- Non-book formats such as DVDs, CDs, cassettes, and audio are not identified, so they cannot be excluded from import.

### Expected Behavior

- A single ISBNdb dump entry can be converted into a Python dictionary, with malformed entries handled gracefully rather than crashing the caller.

- A record's format description can be inspected to determine whether it represents a non-book format, using a maintained list of known non-book format terms.

## Requirements
- A new module `scripts/providers/isbndb.py` must be added providing ISBNdb dump-record parsing and non-book-detection helpers for Open Library.

- The record-parsing helper must take a single raw entry from an ISBNdb data dump, where each entry is one JSON record, and return that entry decoded as JSON into the corresponding Python dictionary. The returned dictionary must preserve every key/value pair exactly as present in the JSON, including nested lists and non-ASCII string values. When the entry cannot be decoded as JSON the function must not raise; it must skip the entry and return `None`.

- The non-book detection helper's comparison must be case-insensitive, so a format value such as "DVD" or "dvd" both match a list entry "dvd".

- The `NONBOOK` list must enumerate, in lowercase, the format terms treated as non-book formats and excluded during import. At minimum it must include `'dvd'`, `'cassette'`, and `'audio'` (stored lowercase so that case-insensitive matching succeeds), and it must not include common book format terms such as `'paperback'`.

## New Interfaces
- Path: `scripts/providers/isbndb.py`
- Name: isbndb.py
- Type: file
- Input: N/A
- Output: N/A
- Description: New module providing ISBNdb dump-record parsing and non-book-detection helpers for Open Library.
