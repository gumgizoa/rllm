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
