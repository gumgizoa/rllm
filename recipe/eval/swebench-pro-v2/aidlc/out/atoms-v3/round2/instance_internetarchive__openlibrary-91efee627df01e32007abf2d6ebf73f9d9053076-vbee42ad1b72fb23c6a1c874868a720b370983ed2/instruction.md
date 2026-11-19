You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Add a year-agnostic date-range check utility

## Description

There is currently no way in the date utility module to determine whether a date falls within a recurring month-and-day window while ignoring the year. Such a check is needed for seasonal logic, where a range may sit entirely inside one calendar year, wrap across the year boundary (for example, from December into the following February), or be confined to a single month.

## Expected Behavior

The date utility module should provide a function that, given a start month/day and an end month/day, reports whether a supplied date (defaulting to the current date when none is provided) falls within that range, comparing only month and day and disregarding the year. The function must correctly handle ranges contained within a single year, ranges that wrap across two years, and ranges confined to a single month, and must treat the start and end boundaries as inclusive.

## Requirements
- Introduce a new function in the date utility module that determines whether a given date, or the current date when none is supplied, falls within a specified month-and-day range, comparing only month and day and ignoring the year.

- The function must accept the range as four integers — a start month, start day, end month, and end day — plus an optional current date; when the current date is omitted it must use the actual current date.

- When the start month precedes the end month, treat the range as contained within a single calendar year and return `True` only for dates from the start month/day through the end month/day inclusive, returning `False` for dates before the start or after the end.

- When the start month follows the end month, treat the range as wrapping across two years (for example, December through the following February) and return `True` for dates from the start month/day through the end of the year and from the start of the year through the end month/day inclusive, returning `False` for dates that fall in the excluded middle of the year.

- When the start month equals the end month, treat the range as confined to that single month and return `True` only for dates in that month whose day is between the start day and end day inclusive, returning `False` for any date in a different month or with a day outside that span.

- Treat the start and end boundaries as inclusive in all cases, so a date exactly equal to the start or end month/day returns `True`.

## New Interfaces
- Type: function
- Input: start_month: int, start_day: int, end_month: int, end_day: int, current_date: datetime.datetime | None = None
- Output: bool
- Description: Checks if the current date falls within a specified month and day range, regardless of year.
</change_description>

<questions>
[D1] What exact name should the new year-agnostic date-range function have, in which file of the repository should it be defined, and what is its return type?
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

Give one entry for every question id: D1.
