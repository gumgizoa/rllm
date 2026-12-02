You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Observation ordering helper, catalog accessor, label lookup, and persistence are missing

## Summary

The module `openlibrary/core/observations.py` must expose a value-name ordering helper, an accessor for the observation types with their value names, a lookup from a type id and a value id to their labels, and the storage and retrieval of a patron's observations for a work.

## Component Name

`openlibrary/core/observations.py`

## Steps to Reproduce

1. Read the observation types and their value names from the catalog accessor.

2. Resolve a type id and a value id to their label and value name.

3. Persist a patron's submitted observations for a work and read them back.

4. Order value names from a display-order list of value ids and a value list that is only partially aligned with it.

## Current Behavior

The module does not expose the value-name ordering helper, `get_observations`, or the `Observations` lookup and persistence methods.

## Expected Behavior

The module must expose the observation catalog with each type's value names in order, resolve a stored type id and value id back to their catalog label and value name, and keep each patron's stored observations for a work equal to their latest submission. The value-name ordering must remain well-defined when the display-order list and the value list are not fully aligned.

## Requirements

- The module `openlibrary/core/observations.py` must expose a value-name ordering helper that takes a display-order list of value ids and a value list. It must return the name of each value whose id appears in the display-order list, arranged in the order given by the display-order list. An id in the display-order list with no matching entry in the value list must be absorbed, and an entry in the value list whose id is absent from the display-order list must be excluded.

- `get_observations()` must return a dictionary holding an `observations` key whose value is a non-empty list. Each entry must be a dictionary exposing the keys `label`, `description`, `multi_choice`, and `values`, where `values` is a list of value-name strings.

- The `Observations` lookup must resolve an observation type id and a value id to their observation type label and value name.

- The `Observations` persistence method must store the patron's observations for the work so that the patron's stored set for that work equals the submitted set, leaving other works and other patrons unchanged: a submitted value that is not stored must be inserted, a stored value that is absent from the submission must be removed, and a value present in both must remain without duplication.

- The `Observations` retrieval method must return the patron's stored observations for the work.

## New Interfaces

- Path: `openlibrary/core/observations.py`
- Name: `get_observations`
- Type: function
- Input: none
- Output: a dictionary holding an `observations` key whose value is a list of dictionaries, each exposing the keys `label`, `description`, `multi_choice`, and `values`, where `values` is a list of value-name strings
- Description: returns the observation types with their value names

- Path: `openlibrary/core/observations.py`
- Name: `Observations`
- Type: class
- Input: none
- Output: none
- Description: groups the observation lookup and persistence classmethods
</change_description>

<questions>
[D2] What is the exact name, scope (module-level, class method, etc.) and signature of the value-name ordering helper? Please give its parameter names, the type and shape of each parameter, and the type and shape of what it returns.

[D5] What is the exact name and kind of the Observations method that resolves a type id and a value id to their label and value name? What are its parameter names and types? What exact shape does the returned object have: which attributes does it expose, and how does it behave when unpacked or iterated?

[D6] What is the exact name and kind of the Observations method that persists a patron's observations for a work? What are its parameter names and their types? What exact structure must the observations argument have, and what does the method return?

[D7] What is the exact name and kind of the Observations method that retrieves a patron's stored observations for a work? What are its parameter names and types? What does it return, including how each returned record exposes the observation type id and the value id (the exact access keys)?

[D8] What exact column/key names must a stored observation row use for each of its fields: the observation type, the observation value, the patron, and the work?

[F5] For the catalog's observation type that describes a book's reading tempo, what exact label, multi-choice setting and ordered list of value names must the catalog accessor return?

[F6] For the catalog's observation type that classifies the category of a work's content by its relation to reality, what exact label and ordered list of value names must the catalog accessor return?

[F7] How are type ids and value ids numbered in the catalog? Specifically, which type id and value id identify the very first observation type and its first value, and what label and value name must the lookup return for that pair?

[F8] Beyond the first type, what exact type-id and value-id numbering do the other observation types and their values use? What label and value name must the lookup return for pairs in the higher-numbered, larger types?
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

Give one entry for every question id: D2, D5, D6, D7, D8, F5, F6, F7, F8.
