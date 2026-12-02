You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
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
</change_description>

<questions>
[D2] What is the exact name and full signature of the entity method that looks up the Wikipedia link for a language? Include its parameter name, type and default, and its exact return type annotation.

[D3] What is the exact name and full signature of the entity method that extracts the values recorded for a given Wikidata property? Include its parameter name and type, and its return type annotation.

[D4] What is the public method that returns an entity's external profiles? Give its exact name, the class and file it lives in, its parameters with types and defaults, and its return type.

[F4] How is the Wikipedia profile dict built? Specifically: where does its url come from, and what are the exact label and icon_url values?

[F5] How is the Wikidata profile dict built? Give the exact url format and the exact label and icon_url values.

[F7] How is each Google Scholar profile dict built from an identifier value? Give the exact url format, the icon_url path and the label.
</questions>

How to work:
- Investigate the repository: read the code around the change, existing similar features, naming and
  error conventions, configuration and registration patterns, documentation and existing tests. You may
  run read-only commands (search, list, print, git log, language tooling that does not write files).
- Do NOT implement the change and do NOT create, modify or delete any file in the repository. Scratch
  files may go only under /tmp/atom_probe/.
- There is no network access and the tests that will grade the change are not available.
- Answer from what the repository and the description show, as an engineer new to this project would.
  Do not rely on any memory you may have of this project's later versions or of this particular change
  (for example how the upstream project eventually implemented it). If an answer comes from such memory
  rather than from evidence in the repository, give it but set its basis to "recall".
- For every question give your best concrete answer, the exact form you would implement (exact names,
  signatures, file paths, messages, values, rules), even when you are not sure. Then say what it is based
  on and how confident you are.

When you are done, write /tmp/atom_probe/answers.json with the file editor tool, in exactly this
structure. Check that the file exists and parses as JSON (in a separate step), and only then finish:

{
  "answers": [
    {
      "question_id": "<id of the question>",
      "answer": "<your concrete answer>",
      "basis": "existing_code | visible_spec | convention | language_default | guess | recall",
      "evidence": "<files, lines or reasoning that support the answer>",
      "confidence": <number from 0 to 1>
    }
  ]
}

Give one entry for every question id: D2, D3, D4, F4, F5, F7.
