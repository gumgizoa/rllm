You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
### Title: Albums need multi-genre support

#### Current Behavior

- Each album carries a single `Genre` string. Albums that truly span multiple genres can't be represented accurately, and downstream queries and counts (e.g., genre album counts) miss valid albums.

#### Expected Behavior

- An album can hold multiple genres exposed through a `Genres` collection on `model.Album` and persisted through an album-genre relation table.

#### Additional Context

- The album-genre relation is many-to-many.
- The legacy single `Genre` string on `model.Album` remains for backward compatibility but is no longer the only representation of an album's genres.

## Requirements
- `model.Album` exposes a `Genres` field of type `model.Genres` (a slice of `model.Genre`) persisted via an album-genre relation table. The legacy `Genre` string field remains on `model.Album` for backward compatibility but is no longer the single source of truth.

## New Interfaces
No new interfaces are introduced
</change_description>

<questions>
[F1] How is the contents of an album's `Genres` collection determined: where do the genres come from, how are duplicates handled, and in what order do they appear? For the seeded test fixtures, what exact `Genres` value is expected for an album whose tracks span more than one genre, and for an album whose tracks all share a single genre?

[D4] Which repository type should have a public method for saving an album, and what are that method's exact name and Go signature?

[F2] When an album is saved through the album repository, what exactly gets persisted? Does saving insert, update, or both, and how are the album's genre links stored so that the album can be read back with `Genres` populated?

[F3] How should the genre repository's listing compute each genre's album count and song count? Which method does this, what are the count fields called, and what data source decides whether an album counts toward a genre?

[F4] For the seeded test data, what exact genre records (ID, Name, album count, song count) should the genre repository's list-all method return?

[F5] How should the repositories' list-all methods treat the query options passed to them: which options must be honored, and does this apply to every repository? Please give the exact type and method names involved.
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

Give one entry for every question id: F1, D4, F2, F3, F4, F5.
