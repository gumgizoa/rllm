You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: Construct list `Seed` objects from JSON seed representations and align the seed-reference type name

## Description:
In Open Library, a list is made up of "seeds". A seed can be a plain string or a reference to a `Thing` such as a work, edition, or author. The `Seed` class in the list model wraps each of these so that consuming code can ask for the seed's `key`, its `value`, and its `type`.

Today the only way to build a `Seed` is to pass an already-resolved value (a string or a `Thing`) straight into its constructor. Callers that receive a seed as a JSON-friendly reference dictionary have no first-class way to turn that dictionary into a `Seed`; they must resolve it themselves before constructing one. There is also a naming inconsistency: the current name of the `TypedDict` used to describe a JSON reference to a `Thing` does not clearly communicate that it is a reference to a `Thing`.

## Expected Behavior:
- A `Seed` can be constructed directly from a JSON seed representation.

## Steps To Reproduce:
1. Build a list object.
2. Try to turn a JSON seed reference dictionary into a `Seed`.
3. Observe that there is no constructor that accepts the JSON reference form, and that the reference `TypedDict` is not named in a way that communicates it references a `Thing`.
</change_description>

<questions>
[D1] What exact new name should the TypedDict that describes a JSON reference to a Thing have, and what old name does it replace? In which module file is it defined, how must it be importable, and what fields does it declare?

[D2] What is the exact name, method kind (instance, static or class method) and file location of the new Seed constructor that builds a Seed from a JSON seed representation? What is its full signature, including parameter names, parameter types (including the type alias for string seeds) and return type?

[F1] When the new JSON-based constructor receives a list and a JSON reference dictionary pointing to a Thing, what must the returned Seed's key be? What must it hold as its owning list, and what is the rule for whether it exposes a type attribute?

[D3] What arguments does the Seed constructor take, and in what positional order? How is the owning list stored on the Seed and accessed afterwards (exact attribute name)?

[F2] When a Seed is constructed directly from a plain string seed (not a Thing reference), what exactly must its value, key and type be?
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

Give one entry for every question id: D1, D2, F1, D3, F2.
