## Title: Open Textbook Library metadata must convert to Open Library import records

## Description
Open Library currently lacks a defined way to turn Open Textbook Library textbook metadata into the import record shape used when adding works to the catalog. Textbook entries from that source cannot be represented consistently without this conversion.

A single conversion routine must accept one Open Textbook Library record (a dictionary) and return the corresponding Open Library import record (a dictionary). Each record needs a stable external identifier and a source reference. When the source provides them, the import record also includes title, language, description, subject names, publisher names, publication year (from copyright year), ISBN-10, ISBN-13, and Library of Congress call numbers taken from subject call numbers when present.

People linked to a textbook must be classified correctly: those treated as writers of the work appear in the author list, with display names built from whatever name parts exist; other people appear as named credits, not in the author list. If a person who belongs in the author list has no usable name parts, an author entry is still produced with an empty name rather than being omitted.

The import record includes only fields for which the source has usable values; missing or null source values must not produce spurious empty fields in the output.

## Requirements
- The `map_data` function should accept a single Open Textbook Library record (a dictionary) and return an Open Library import record (a dictionary).

- The `map_data` function should always set `identifiers` to `{"open_textbook_library": "<id>"}` with the `id` value stringified, and `source_records` to `["open_textbook_library:<id>"]`.

- The `map_data` function should map core bibliographic fields when present and non-None: `title` copied directly; the ISBN fields; `description` copied unchanged; and `copyright_year` to a string `publish_date`. Omit each of these output keys entirely when the corresponding source field is absent or `None`; the returned dict must not include keys holding null or placeholder values.

- The `map_data` function should map `language` to `languages` as a one-element list (e.g. `["eng"]`), and omit the `languages` key when `language` is absent or `None`.

- The `map_data` function should, when a person classified as an author has all name parts `None`, still produce `{"name": ""}`. Omit the output key for author entries when there are none, and likewise the output key for other people's credits when there are none.

- The `map_data` function should extract `subjects` as a list of subject `name` strings, `lc_classifications` as a list of subject `call_number` strings taken from the same subject objects when present, and `publishers` as a list of publisher `name` strings taken from publisher objects (not the full publisher dicts). Omit each of these output keys when there are no corresponding values.

## New Interfaces
- Path: `scripts/import_open_textbook_library.py`
- Name: `map_data`
- Type: function
- Input: `data` (a dictionary representing a single Open Textbook Library record)
- Output: `dict[str, Any]`
- Description: Transforms a single Open Textbook Library record into an Open Library import record, mapping identifiers, source_records, title, ISBN-10/13, language, description, subjects, publishers, publish_date, the people linked to the textbook, and LC classifications while omitting any output key whose source value is absent or null.
