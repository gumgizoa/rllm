You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title
Missing Playlist-Membership Operators in the Criteria Engine

## Description
The criteria package cannot express inclusion or exclusion of tracks based on membership in a specific playlist. No expression type covers playlist membership, so a filter of that kind cannot be built, cannot be exchanged in its JSON representation, and cannot be translated into a SQL predicate that decides whether a track belongs to a referenced public playlist.

## Requirements
- A playlist-membership operator must be available in the criteria package, carrying the referenced playlist id under the `"id"` map key.

- A playlist-exclusion operator must be available in the criteria package, carrying the referenced playlist id under the `"id"` map key.

- The membership operator's SQL-building method must return the SQL string `"media_file.id IN (SELECT media_file_id FROM playlist_tracks pl LEFT JOIN playlist on pl.playlist_id = playlist.id WHERE (pl.playlist_id = ? AND playlist.public = ?))"` with the arguments `["<playlist-id>", 1]` in that order.

- The exclusion operator's SQL-building method must return the SQL string `"media_file.id NOT IN (SELECT media_file_id FROM playlist_tracks pl LEFT JOIN playlist on pl.playlist_id = playlist.id WHERE (pl.playlist_id = ? AND playlist.public = ?))"` with the arguments `["<playlist-id>", 1]` in that order.

- Both SQL strings must match exactly as written, including the lowercase `on` in the JOIN clause, the parenthesized WHERE conditions and the whitespace.

- The `playlist.public = ?` condition bound to the argument `1` must restrict each subquery to public playlists, so that a track in a non-public playlist is not matched.

- The membership operator's JSON serialization must produce the exact JSON string `{"inPlaylist":{"id":"<value>"}}`, preserving the indicated capitalization.

- The exclusion operator's JSON serialization must produce the exact JSON string `{"notInPlaylist":{"id":"<value>"}}`, preserving the indicated capitalization.

- The membership operator's SQL-building method must return an SQL clause applying `IN (…)` on `media_file.id`, including only files belonging to the playlist identified by the given `id`, and limiting the query to public playlists with `playlist.public = 1`; the resulting string (including whitespace and capitalization) and the argument order `["<playlist-id>", 1]` must match exactly as specified.

- For the exclusion operator, the SQL-building method must return an SQL clause applying `NOT IN (…)` on `media_file.id`, excluding files present in the specified playlist and enforcing `playlist.public = 1`; the resulting string and the argument order `["<playlist-id>", 1]` must match exactly as specified.

- The JSON serialization of the membership and exclusion operators must produce respectively the exact JSON strings `{"inPlaylist":{"id":"<value>"}}` and `{"notInPlaylist":{"id":"<value>"}}`, preserving the indicated capitalization.

- The exact SQL string returned by the membership operator's SQL-building method must be `"media_file.id IN (SELECT media_file_id FROM playlist_tracks pl LEFT JOIN playlist on pl.playlist_id = playlist.id WHERE (pl.playlist_id = ? AND playlist.public = ?))"` with args `["<playlist-id>", 1]`. Note the lowercase `on` in the JOIN clause and the parenthesized WHERE conditions.

- The exclusion operator's SQL-building method must return the SQL string `"media_file.id NOT IN (SELECT media_file_id FROM playlist_tracks pl LEFT JOIN playlist on pl.playlist_id = playlist.id WHERE (pl.playlist_id = ? AND playlist.public = ?))"` with the same lowercase `on` and parenthesized WHERE clause.

- For both operators, the referenced playlist id must be exposed under the `"id"` map key.
</change_description>

<questions>
[D3] For the new playlist-membership and playlist-exclusion operator types in the criteria package, what are the exact method names, receiver name, and full Go signatures (parameters and named/unnamed return values) of the method that builds the SQL fragment and of the method that performs the JSON serialization?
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

Give one entry for every question id: D3.
