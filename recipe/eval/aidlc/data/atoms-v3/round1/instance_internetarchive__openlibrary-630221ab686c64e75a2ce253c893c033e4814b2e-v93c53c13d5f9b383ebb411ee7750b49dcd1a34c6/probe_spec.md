# Title: Backend support for "Best Book Awards" is missing (API endpoints and read-prerequisite validation)


## Description
Open Library has no server-side support for "Best Book Awards". There is no public JSON endpoint that lets an authenticated patron nominate a work, update or remove that nomination, or ask how many nominations exist, so requests to the awards endpoints are not handled by the server and fail or come back as not found. Nothing on the server side checks that such a request comes from an authenticated patron, and nothing requires a patron to have marked a work as "Already Read" before nominating it, so the read prerequisite the feature is meant to enforce is enforced nowhere.

## Requirements
- A public API endpoint must handle `POST /works/OL{work_id}W/awards.json`, where the placeholder in braces is the numeric work id taken from the URL path.

- The awards endpoint must read the request parameters `op`, `topic`, `comment` and `edition_key`.

- The operations the awards endpoint recognizes must be `"add"`, `"update"` and `"remove"`.

- Adding a nomination must be rejected with an error when the patron has already nominated the given work.

- Adding a nomination must be rejected with an error when the patron has already used the given topic for a different work.

- A separate public API endpoint must handle `GET /awards/count.json`, must accept optional work id, `username` and `topic` filters from the request, and must respond with the number of nominations matching those filters.

- A public API endpoint must handle `POST /works/OL{work_id}W/awards.json`, where the placeholder in braces is the numeric work id taken from the URL path. The endpoint must require authentication.

- The awards endpoint must read its parameters from the request (`op`, `topic`, `comment`, and `edition_key`). The recognized operations are `"add"`, `"update"`, and `"remove"`.

- When adding a nomination, the system must validate that the patron has marked the work as “Already Read”. The new read-check method on `Bookshelves` must return `True` only when the user's read status for the work equals the `"Already Read"` preset bookshelf, and `False` otherwise.

- Adding a nomination must reject a duplicate nomination by the same patron: attempting to nominate a work the patron has already nominated, or reusing a topic the patron has already nominated for a different work, must be rejected with an error.

- A separate public API endpoint must handle `GET /awards/count.json`, accepting optional work id, `username`, and `topic` filters from the request and responding with the number of nominations matching them.

- The new read-check method on `Bookshelves` must derive its result from `Bookshelves.get_users_read_status_of_work` called with the same username and work id, and return `True` only when that status is the "Already Read" preset bookshelf (a status of 3 means read; 2 does not), `False` otherwise.

## New Interfaces
- Path: `openlibrary/core/bestbook.py`

- Name: `Bestbook`

- Type: class

- Input: NA

- Output: NA

- Description: Provides Best Book Award operations for Open Library.

- Path: `openlibrary/core/bestbook.py`

- Name: `Bestbook.get_leaderboard`

- Type: method

- Input: cls

- Output: list[dict]

- Description: Returns the leaderboard of best books, aggregated per work id with its number of awards, ordered by that number descending.

- Path: `openlibrary/core/bestbook.py`

- Name: `Bestbook.prepare_query`

- Type: method

- Input: cls, select (str, default "*"), work id filter (str | None), username (str | None), topic (str | None)

- Output: tuple[str, dict]

- Description: Builds the SQL query string and its bound variables for fetching awards matching the specified filters.

- Path: `openlibrary/core/models.py`

- Name: `Work.get_awards`

- Type: method

- Input: self

- Output: list

- Description: Returns the best book awards recorded for this work, and an empty list when the work has no identifier.

- Path: `openlibrary/core/models.py`

- Name: `Work.check_if_user_awarded`

- Type: method

- Input: self, username (str)

- Output: bool

- Description: Reports whether the given patron has nominated this work, and False when the work has no identifier.

- Path: `openlibrary/core/models.py`

- Name: `Work.get_award_by_username`

- Type: method

- Input: self, username (str)

- Output: nomination record or None

- Description: Returns the nomination this patron gave this work, and None when there is no such nomination or the work has no identifier.

- Input: N/A

- Output: N/A
