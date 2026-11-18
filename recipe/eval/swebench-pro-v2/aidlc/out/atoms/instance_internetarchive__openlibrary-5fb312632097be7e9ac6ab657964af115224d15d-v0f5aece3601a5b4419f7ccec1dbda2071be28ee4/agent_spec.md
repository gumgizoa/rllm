## Title: Missing support for structured retrieval of external profiles from Wikidata entities

### Description
Author pages do not show external profile links from Wikidata in a structured or language-aware way, even though Wikidata has Wikipedia links in different languages and identifiers for external services like Google Scholar. This makes it harder for users to reach trusted external sources about an author.

## Requirements

- `WikidataEntity` must have `statements` typed as `dict[str, list[dict]]` and `sitelinks` typed as `dict[str, dict]`.

- Each entry in `sitelinks` maps a wiki key such as `f'{lang}wiki'` to a dict that contains at least a string field named `'url'` holding the Wikipedia page URL for that language. The Wikipedia link lookup must read the Wikipedia URL directly from this `'url'` field of the matching sitelink entry and must not derive or construct it from any other field (e.g. a page title).

- Profile dicts for Wikipedia and Wikidata must each include keys `url`, `icon_url`, and `label`; the Wikipedia profile must use the URL from the Wikipedia link lookup for the requested `language`, label `"Wikipedia"`, and icon `/static/images/identifier_icons/wikipedia.svg`; the Wikidata profile must use url `https://www.wikidata.org/wiki/{self.id}`, label `"Wikidata"`, and icon `/static/images/identifier_icons/wikidata.svg`.

- `get_external_profiles` must return the combination of the Wikipedia and Wikidata profiles with one entry per value from Wikidata property `P1960`, where each such entry is a Google Scholar profile dict with keys `url`, `icon_url`, and `label`; multiple values yield multiple entries.

## New Interfaces

- Path: `openlibrary/core/wikidata.py`
- Name: `WikidataEntity.get_external_profiles`
- Type: method
- Input: `language: str = 'en'`
- Output: `list[dict]`
- Description: Returns a list of external profile dicts for the entity, combining Wikipedia, Wikidata, and Google Scholar profiles.
