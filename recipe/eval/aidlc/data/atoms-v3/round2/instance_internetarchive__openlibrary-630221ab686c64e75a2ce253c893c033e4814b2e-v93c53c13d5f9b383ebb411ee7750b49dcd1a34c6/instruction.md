You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Backend support for "Best Book Awards" is missing (API endpoints and read-prerequisite validation)


## Description
Open Library has no server-side support for "Best Book Awards". There is no public JSON endpoint that lets an authenticated patron nominate a work for an award, update or remove that nomination, or ask how many nominations exist, so requests to the awards endpoints are not handled by the server and fail or come back as not found. Nothing on the server side checks that such a request comes from an authenticated patron, and nothing requires a patron to have marked a work as "Already Read" before nominating it, so the read prerequisite the feature is meant to enforce is enforced nowhere.

## Requirements
- A public API endpoint must handle `POST /works/OL{work_id}W/awards.json`, where `{work_id}` is the numeric work id taken from the URL path.

- The award endpoint must read the request parameters `op`, `topic`, `comment` and `edition_key`, and each of them must carry a default so that a request supplying only `op` is still handled and every other parameter still has a value.

- The `op` parameter must default to `"add"`, and the operations the award endpoint recognizes must be `"add"`, `"update"` and `"remove"`.

- When `edition_key` is supplied, the award endpoint must use the numeric id carried by that OLID-style key as the edition identifier, as an integer; when it is absent, the nomination must be recorded with no edition.

- For `op` of `"add"` or `"update"`, the award endpoint must record the nomination through the nomination-recording method on `Bestbook`, supplying to it, by their parameter names, the patron's username, the `work_id` received from the path unchanged, and the request `topic`, `comment` and integer edition identifier, and must respond with a JSON object of the form `{"success": true, "award": <value>}` where `<value>` is the value returned by that method.

- The nomination-recording method must raise the exception for unmet award conditions when the patron has already nominated the given work.

- The nomination-recording method must raise the exception for unmet award conditions when the patron has already used the given topic for a different work.

- The nomination-recording method must establish both duplicate conditions from the patron's existing nominations, obtained through `Bestbook.get_awards` filtered by work and by topic respectively.

- The nomination-recording method must complete the read-status check and both duplicate checks before any database access, so that a nomination that fails a condition surfaces as the exception for unmet award conditions and never as a database error.

- A separate public API endpoint must handle `GET /awards/count.json`, must accept optional `work_id`, `username` and `topic` filters from the request, and must respond with a JSON object of the form `{"count": <int>}` whose value is the count the `Bestbook` count method returns for those filters.

- A public API endpoint must handle `POST /works/OL{work_id}W/awards.json`, where `{work_id}` is the numeric work id taken from the URL path. The endpoint must require authentication: the current user is obtained via `openlibrary.accounts.get_current_user()`.

- The award endpoint must read its parameters from the request (`op`, `topic`, `comment`, and `edition_key`), defaulting `op` to `"add"`. The recognized operations are `"add"`, `"update"`, and `"remove"`. The `edition_key`, when provided, is an OLID-style key whose numeric id is used as the edition identifier, as an integer (for example, an `edition_key` of `"OL42M"` yields edition id `42`); when absent it is treated as no edition.

- For `op` in `{"add", "update"}`, the endpoint must add the nomination via the nomination-recording method on `Bestbook`, supplying to it, by their parameter names, the `username` (derived from the current user's key), the `work_id` received from the path unchanged, the request `topic` and `comment`, and the integer edition identifier, and respond with a JSON object of the form `{"success": true, "award": <value>}` where `<value>` is the value returned by that method.

- When adding a nomination, the system must validate that the patron has marked the work as “Already Read”. The read-status check on `Bookshelves` must return `True` only when the user's read status for the work equals the `"Already Read"` preset bookshelf, and `False` otherwise.

- The nomination-recording method must reject a duplicate nomination by the same patron: attempting to nominate a work the patron has already nominated, or reusing a topic the patron has already nominated for a different work, must raise the exception for unmet award conditions. The class must expose a `get_awards` method (see New Interfaces) that returns the list of matching nominations for the given filters.

- A separate public API endpoint must handle `GET /awards/count.json`, accepting optional `work_id`, `username`, and `topic` filters from the request and responding with a JSON object of the form `{"count": <int>}` whose value is obtained from the `Bestbook` count method called with `work_id=...`, `username=...`, `topic=...`.

- Treat `work_id` as an opaque string and pass it through unchanged (callers may supply values like `OL123W`); do not convert or normalize it to an integer. Internal calls should forward it as the `work_id=` keyword argument (and `topic=` for topic queries).

- The award endpoint's POST handler and the count endpoint's GET handler must return the response as an object indexable by `'rawtext'`, whose `rawtext` entry is the JSON body as a string, so that applying `json.loads` to the `['rawtext']` entry yields the response dict.

- The nomination-recording method must run all validation (the read-status check on `Bookshelves`, then the duplicate-work and duplicate-topic checks via `get_awards`) before touching the database: when the read-status check and `Bestbook.get_awards` are the only things patched and no database is reachable, a failing condition must surface as the exception for unmet award conditions and not as a database error.

- The nomination-recording method must be callable with only the `username`, `work_id` and `topic` keyword arguments; `comment` defaults to an empty string and the edition identifier to `None`. Call `get_awards` with keyword arguments only (it may be replaced by a callable that accepts only `**kw`): the duplicate-work check passes `work_id` as a keyword and the duplicate-topic check passes `topic` as a keyword.

- Read request parameters through `web.input`, supplying a default for every expected field as keyword arguments (`op` defaulting to `"add"`; `edition_key`, `topic` and `comment` also given defaults), so that a request carrying only `op` still exposes every field; a `None` value for `comment` or `edition_key` must be handled without error.

- Obtain the user via `openlibrary.accounts.get_current_user()`, looked up on the `openlibrary.accounts` module at call time so that patching `openlibrary.accounts.get_current_user` takes effect. The user object may expose only `key`, of the form `/users/{key}`; the `username` passed on is the final path segment of that key (`testuser` for a user created with key `testuser`).

- The read-status check on `Bookshelves` (taking `username` and `work_id`) must derive its result from `Bookshelves.get_users_read_status_of_work` called with the same `username` and `work_id`, and return `True` only when that status is the "Already Read" preset bookshelf (a status of 3 means read; 2 does not), `False` otherwise.

## New Interfaces
- Path: `openlibrary/core/bestbook.py`

- Name: `Bestbook`

- Type: class

- Input: NA

- Output: NA

- Description: Provides Best Book Award operations for Open Library.

- Path: `openlibrary/core/bestbook.py`

- Name: `Bestbook.get_awards`

- Type: method

- Input: cls, work_id (str | None), username (str | None), topic (str | None)

- Output: list

- Description: Returns the list of best book awards matching the specified filters (any combination of work_id, username, topic).

- Path: `openlibrary/core/bestbook.py`

- Name: `Bestbook.get_leaderboard`

- Type: method

- Input: cls

- Output: list[dict]

- Description: Returns the leaderboard of best books, aggregated as work_id plus award count, ordered by count descending.

- Path: `openlibrary/core/bestbook.py`

- Name: `Bestbook.prepare_query`

- Type: method

- Input: cls, select (str, default "*"), work_id (str | None), username (str | None), topic (str | None)

- Output: tuple[str, dict]

- Description: Builds the SQL query string and its bound variables for fetching awards matching the specified filters.

- Path: `openlibrary/core/models.py`

- Name: `Work.get_awards`

- Type: method

- Input: self

- Output: list

- Description: Returns the best book awards recorded for this work, and an empty list when the work has no key.

- Path: `openlibrary/core/models.py`

- Name: `Work.check_if_user_awarded`

- Type: method

- Input: self, username (str)

- Output: bool

- Description: Reports whether the given patron has nominated this work, and False when the work has no key.

- Path: `openlibrary/core/models.py`

- Name: `Work.get_award_by_username`

- Type: method

- Input: self, username (str)

- Output: award record or None

- Description: Returns the award this patron gave this work, and None when there is no such award or the work has no key.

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

[F3] What exactly should the awards endpoint respond with when the request does not come from an authenticated patron? Give the response structure and the exact message.

[F8] What exactly should the awards endpoint do for the remove operation? Which method is called and with which arguments, and what is the exact JSON response structure?

[F9] How should the add-award logic determine whether the patron has marked the work as "Already Read"? What exactly happens when they have not, including the exception and its exact user-facing message text?

[F14] How should the awards endpoint handle the award-conditions exception when it is raised during a request? What exactly should the response contain?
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

Give one entry for every question id: D4, D5, D6, D7, D11, D13, D14, F3, F8, F9, F14.
