## Title: Missing support for structured retrieval of external profiles from Wikidata entities

### Description
Author pages do not show external profile links from Wikidata in a structured or language-aware way, even though Wikidata has Wikipedia links in different languages and identifiers for external services like Google Scholar. This makes it harder for users to reach trusted external sources about an author.

## Requirements

- Each entry in the entity's Wikipedia link mapping maps a wiki key such as `f'{lang}wiki'` to a dict that contains at least a string field named `'url'` holding the Wikipedia page URL for that language. The Wikipedia link lookup must read the Wikipedia URL directly from this `'url'` field of the matching entry and must not derive or construct it from any other field (e.g. a page title).

- Profile dicts for Wikipedia and Wikidata must each include keys `url`, `icon_url`, and `label`; Google Scholar profile entries must likewise be dicts with `url`, `icon_url`, and `label`.
