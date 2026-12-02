You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
### Title

Add ISBNdb dump-entry parsing and non-book format detection for Open Library imports

### Description

Open Library lacks the basic building blocks needed to consume ISBNdb records as a source of bibliographic metadata. There is no module that can turn a raw ISBNdb data-dump entry into a usable Python record, and there is no reliable way to recognize and exclude non-book formats (such as DVDs or audiobooks) based on a record's format description.

### Actual Behavior

- No module exists to read a single ISBNdb dump entry and convert it into a Python dictionary.

- Non-book formats such as DVDs, CDs, cassettes, and audio are not identified, so they cannot be excluded from import.

### Expected Behavior

- A single ISBNdb dump entry can be converted into a Python dictionary, with malformed entries handled gracefully rather than crashing the caller.

- A record's format description can be inspected to determine whether it represents a non-book format, using a maintained list of known non-book format terms.

## Requirements
- The parsing function must take a single raw entry from an ISBNdb data dump, where each entry is one JSON record, and return that entry decoded as JSON into the corresponding Python dictionary. The returned dictionary must preserve every key/value pair exactly as present in the JSON, including nested lists and non-ASCII string values. When the entry cannot be decoded as JSON the function must not raise; it must skip the entry and return `None`.

- The non-book detection function must split the format description string on the space character (" ") into individual words, and return `True` when any resulting word appears in the supplied list of non-book terms. Word comparison must be case-insensitive, so a format description such as "DVD" or "dvd" both match a list entry "dvd", and a multi-word description such as "audio cassette" matches when any of its words is in the list; otherwise it must return `False`.

- The `NONBOOK` list must enumerate, in lowercase, the format terms treated as non-book formats and excluded during import. At minimum it must include `'dvd'`, `'cassette'`, and `'audio'` (stored lowercase so that case-insensitive matching succeeds), and it must not include common book format terms such as `'paperback'`.
</change_description>

<questions>
[D1] What is the exact file path of the new module that holds the ISBNdb dump-entry parsing and non-book format detection helpers?

[D2] For the function that parses a single raw ISBNdb dump entry, what is its exact name and full signature (parameter name, parameter type, return type annotation), and in which module is it defined?

[D3] For the non-book detection function, what is its exact name and full signature (parameter names and types, return type), and in which module is it defined?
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

Give one entry for every question id: D1, D2, D3.
