You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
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
</change_description>

<questions>
[D4] What exception class should be raised when the conditions for giving a Best Book award are not met? Give its exact name and where exactly it is defined.

[D5] What is the exact name and full signature of the `Bestbook` method that adds a new award? Include parameter names, types, defaults and return type, and say what it does when the award conditions are not met.

[D6] What is the exact name and full signature of the `Bestbook` method that removes a patron's award(s)? Include parameter names, types and return type, and describe which awards it removes.

[D7] What is the exact name and full signature of the `Bestbook` method that returns how many awards match given filters? Include parameter names, types and return type.

[D11] What is the exact name, signature (parameters and return type) and file location of the new read-check method on `Bookshelves`?

[D13] What is the exact name of the class that implements the `POST /works/OL{work_id}W/awards.json` endpoint, and in which file does it live? What is its handler method's signature and return type?

[D14] What is the exact name of the class that implements the `GET /awards/count.json` endpoint, and in which file does it live? What is its handler method's signature, and what does it return?

[D15] How exactly should the awards endpoint obtain the current user? Name the function and module it calls, and say how that function must be referenced so that test patching takes effect.

[F3] What exactly should the awards endpoint respond with when the request does not come from an authenticated patron? Give the response structure and the exact message.

[F4] How should the awards endpoint derive the username it passes on from the current user object? Which attribute is used, what format does it have, and which part is taken?

[F5] How should the awards endpoint read its request parameters? Which mechanism is used, which default values apply to each of `op`, `topic`, `comment` and `edition_key`, and how should missing or null values be handled?

[F6] How should the `edition_key` request parameter be turned into the edition identifier stored with a nomination? Give its expected format, the resulting value and type, and what happens when it is absent.

[F8] What exactly should the awards endpoint do for the remove operation? Which method is called and with which arguments, and what is the exact JSON response structure?

[F9] How should the add-award logic determine whether the patron has marked the work as "Already Read"? What exactly happens when they have not, including the exception and its exact user-facing message text?

[F12] How should the add-award logic obtain the patron's existing nominations for the duplicate-work and duplicate-topic checks? Which method is called, and how exactly must its arguments be passed in each check?

[F13] In what order must the add-award logic perform its validation checks relative to any database access? What should a failing condition surface as when no database is reachable?

[F14] How should the awards endpoint handle the award-conditions exception when it is raised during a request? What exactly should the response contain?

[F15] Which arguments of the add-award method are required? What are the default values of the remaining optional arguments?

[F18] In exactly what form must the awards endpoint and the count endpoint handlers return their response? Describe the object structure and how the JSON body is exposed within it.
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

Give one entry for every question id: D4, D5, D6, D7, D11, D13, D14, D15, F3, F4, F5, F6, F8, F9, F12, F13, F14, F15, F18.
