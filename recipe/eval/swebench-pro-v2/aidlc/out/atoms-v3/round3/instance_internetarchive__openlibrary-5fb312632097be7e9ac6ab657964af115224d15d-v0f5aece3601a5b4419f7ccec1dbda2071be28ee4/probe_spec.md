## Title: Missing support for structured retrieval of external profiles from Wikidata entities

### Description
Author pages do not show external profile links from Wikidata in a structured or language-aware way, even though Wikidata has Wikipedia links in different languages and identifiers for external services like Google Scholar. This makes it harder for users to reach trusted external sources about an author.

## Requirements

- `WikidataEntity` must have `statements` typed as a `dict` mapping `str` keys to a `list` of `dict` values and `sitelinks` typed as `dict[str, dict]`.

- Each entry in `sitelinks` maps a wiki key such as `f'{lang}wiki'` to a dict that contains at least a string field named `'url'` holding the Wikipedia page URL for that language. The Wikipedia link helper must read the Wikipedia URL directly from this `'url'` field of the matching sitelink entry and must not derive or construct it from any other field (e.g. a page title).

- The Wikipedia link helper must return `(url, lang)` for the requested language if `f'{lang}wiki'` exists in `sitelinks` (where `url` is that entry's `'url'` value and `lang` equals the requested language code); otherwise it must return `(url, 'en')` using the `'url'` value of `sitelinks['enwiki']` if `enwiki` exists; otherwise it must return `None`.

- The statement-values helper must return all string contents found at `statement["value"]["content"]` for the given property id in the order they appear in the list, skipping entries missing `value` or `content`, and must return an empty list if the property is absent.

- Profile dicts for Wikipedia and Wikidata must each include keys `url`, `icon_url`, and `label`.

- The new external-profiles method must return the combination of the Wikipedia and Wikidata profiles with one entry per value from Wikidata property `P1960`, where each such entry is a dict with `url`, `icon_url`, and `label`; multiple values yield multiple entries.
