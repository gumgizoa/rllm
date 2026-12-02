You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: Construct list `Seed` objects from JSON seed representations and align the seed-reference type name

## Description:
In Open Library, a list is made up of "seeds". A seed can be a subject string (for example `"subject/Politics and government"`) or a reference to a `Thing` such as a work, edition, or author. The `Seed` class in the list model wraps each of these so that consuming code can ask for the seed's `key`, its `value`, and its `type`.

Today the only way to build a `Seed` is to pass an already-resolved value (a string or a `Thing`) straight into its constructor. Callers that receive a seed as a JSON-friendly reference dictionary (for example `{"key": "/works/OL1W"}`) have no first-class way to turn that dictionary into a `Seed`; they must resolve it themselves before constructing one. There is also a naming inconsistency: the `TypedDict` used to describe a JSON reference to a `Thing` is named `SeedDict`, which does not clearly communicate that it is a reference to a `Thing`.

## Expected Behavior:
- The `TypedDict` describing a JSON reference to a `Thing` by key is named `ThingReferenceDict` and is importable from the list model module.
- A `Seed` can be constructed directly from a JSON seed representation. Given a list and a `ThingReferenceDict` such as `{"key": "/works/OL1W"}`, the new JSON-based construction returns a `Seed` whose `_list` is the supplied list and whose `key` equals the dictionary's `"key"` value. A `Seed` built this way is a reference to a `Thing` (not a subject), so it does not expose a `type` attribute.
- Constructing a `Seed` directly with a subject string continues to work: the seed's `value` and `key` both equal the subject string and its `type` is `"subject"`. The `Seed` constructor accepts the owning `List` object as its first argument.

## Steps To Reproduce:
1. Build a `List` object.
2. Try to turn a JSON seed reference dictionary like `{"key": "/works/OL1W"}` into a `Seed`.
3. Observe that there is no constructor that accepts the JSON reference form, and that the reference `TypedDict` is named `SeedDict` rather than something that communicates it references a `Thing`.

## Requirements
- The `TypedDict` that describes a JSON reference to a `Thing` by its key must be named `ThingReferenceDict` (replacing the former `SeedDict` name) and must remain importable from the list model module, exposing a single `key` field holding the thing's key.

- The `Seed` class must provide a way to construct a `Seed` from a JSON seed representation. When given a list and a `ThingReferenceDict` (a mapping containing a `key`), the returned `Seed` must reference that thing: its `key` must equal the dictionary's `key` value, its `_list` must be the supplied list, and the seed must not expose a `type` attribute.

- The `Seed` constructor must accept the owning `List` object as its first argument and the seed value as its second argument. When the value is a subject string, the resulting seed's `value` and `key` must both equal that string and its `type` must be `"subject"`; the supplied list must be retained and accessible as the seed's `_list`.

## New Interfaces
- Path: `openlibrary/core/lists/model.py`
- Name: `model.ThingReferenceDict`
- Type: class
- Input: (none)
- Output: (none)
- Description: A TypedDict describing a JSON reference to a `Thing` by its `key` field (the renamed former `SeedDict`).
</change_description>

<questions>
[D2] What is the exact name, method kind (instance, static or class method) and file location of the new Seed constructor that builds a Seed from a JSON seed representation? What is its full signature, including parameter names, parameter types (including the type alias for string seeds) and return type?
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

Give one entry for every question id: D2.
