You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Add a packed user-version value object for SQLite.

### Description.

SQLite stores its schema version in `PRAGMA user_version` as a single 32-bit integer. qutebrowser needs to treat that integer as two separate components — a high and a low version component — so that compatible (low) schema changes can be distinguished from incompatible (high) ones. To support this, a small value object is needed that can pack such a component pair into the single integer used by `PRAGMA user_version` and unpack it back again.

### Expected behavior.

A public value object must be able to:
1. Hold a high and a low integer component.
2. Parse a 32-bit `PRAGMA user_version` integer into its high (high 16 bits) and low (low 16 bits) components.
3. Pack a component pair back into the single integer form, validating that each component fits in its allotted bits.
4. Compare two instances for equality based on their component pair.

## Requirements

- The constructor must accept any pair of integers and store them on the corresponding component attributes without performing range validation or raising any exception.
- Two instances must compare equal when, and only when, their component pairs are equal.
- The parsing constructor must split an integer into the high component (bits 31–16, i.e. the input shifted right by 16) and the low component (bits 15–0, i.e. the input masked to its low 16 bits), and return the corresponding value object.
- `to_int()` must return the high component shifted left by 16, OR-ed with the low component.
- The two conversions must round-trip: for any valid packed integer, parsing it and then calling `to_int()` returns the same integer; and for any valid component pair, packing it with `to_int()` and parsing the result yields an equal value object. For example, `0x0008_0001` corresponds to a high component of 8 and a low component of 1.

## New Interfaces

- Name: `to_int`
- Type: method
- Input: self
- Output: int
- Description: Returns the packed integer (the high component shifted left by 16, OR-ed with the low component).
</change_description>

<questions>
[D1] What is the exact class name of the new value object, in which module and file path must it be defined, what is its constructor signature (parameter names and types), and what are the exact names of the two attributes holding the high and low components?

[D2] What is the exact name, method kind (instance/static/class method), parameter list with types, and return type of the parsing operation that turns a user_version integer into the value object, and how must it be callable?

[F4] What range of input integers must the parsing operation accept, and what exactly must happen (which exception type) when the input is outside that range?

[F6] What exact validation must the packing operation perform on the high and low components (the allowed numeric range for each), and which exception type must it raise when a component is out of range?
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

Give one entry for every question id: D1, D2, F4, F6.
