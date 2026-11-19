You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: Missing support for structured retrieval of external profiles from Wikidata entities

### Description
Author pages do not show external profile links from Wikidata in a structured or language-aware way, even though Wikidata has Wikipedia links in different languages and identifiers for external services like Google Scholar. This makes it harder for users to reach trusted external sources about an author.

## Requirements

- Each entry in the entity's Wikipedia link mapping maps a wiki key such as `f'{lang}wiki'` to a dict that contains at least a string field named `'url'` holding the Wikipedia page URL for that language. The Wikipedia link lookup must read the Wikipedia URL directly from this `'url'` field of the matching entry and must not derive or construct it from any other field (e.g. a page title).

- Profile dicts for Wikipedia and Wikidata must each include keys `url`, `icon_url`, and `label`; Google Scholar profile entries must likewise be dicts with `url`, `icon_url`, and `label`.
</change_description>

<questions>
[D1] What is the exact name of the class that represents a Wikidata entity? Which attributes does it have for the entity's property/claim data and for its per-wiki link mapping? Give each attribute's exact name and exact type annotation.

[D2] What is the exact name and full signature of the entity method that looks up the Wikipedia link for a language? Include its parameter name, type and default, and its exact return type annotation.

[D3] What is the exact name and full signature of the entity method that extracts the values recorded for a given Wikidata property? Include its parameter name and type, and its return type annotation.

[D4] What is the public method that returns an entity's external profiles? Give its exact name, the class and file it lives in, its parameters with types and defaults, and its return type.

[F2] What is the exact lookup rule of the Wikipedia link method? What does it return when the requested language's wiki entry exists? What fallback does it apply when that entry is missing, and what does it return in that case? What does it return when no suitable entry is found?

[F3] How does the property-value extraction method read the values for a property id? Specifically: which nested field path in each entry holds the value, in what order are values returned, how are entries lacking the expected fields handled, and what is returned when the property is not present?

[F4] How is the Wikipedia profile dict built? Specifically: where does its url come from, and what are the exact label and icon_url values?

[F5] How is the Wikidata profile dict built? Give the exact url format and the exact label and icon_url values.

[F6] Which profiles does the external-profiles method return, and in what combination? Which Wikidata property supplies the Google Scholar identifiers, and how are multiple values for that property handled?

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

Give one entry for every question id: D1, D2, D3, D4, F2, F3, F4, F5, F6, F7.
