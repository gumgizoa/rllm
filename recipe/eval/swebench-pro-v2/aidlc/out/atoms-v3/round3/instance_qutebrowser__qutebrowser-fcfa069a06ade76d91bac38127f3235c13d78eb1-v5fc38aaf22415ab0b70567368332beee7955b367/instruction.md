You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Add a packed two-component user-version value object for SQLite.

### Description.

SQLite stores its schema version in `PRAGMA user_version` as a single 32-bit integer. qutebrowser needs to treat that integer as two separate components — a high (incompatible-change) and a low (compatible-change) version component — so that compatible schema changes can be distinguished from incompatible ones. To support this, a small value object is needed that can pack a pair of components into the single integer used by `PRAGMA user_version` and unpack it back again.

### Expected behavior.

A public value object must be able to:
1. Hold two integer version components (a high, incompatible-change component and a low, compatible-change component).
2. Parse a 32-bit `PRAGMA user_version` integer into its high (high 16 bits) and low (low 16 bits) components.
3. Pack a component pair back into the single integer form, validating that each component fits in its allotted bits.
4. Compare two instances for equality based on their component pair.

## Requirements

- The constructor must accept any pair of integers and store them as the two components without performing range validation or raising any exception.
- Two instances must compare equal when, and only when, their component pairs are equal.
- `from_int(num)` must accept an integer `num` with `0 <= num <= 0x7FFF_FFFF`, split it into the high component (bits 31–16, i.e. `num >> 16`) and the low component (bits 15–0, i.e. `num & 0xFFFF`), and return the corresponding instance. If `num` is outside `0 <= num <= 0x7FFF_FFFF` (e.g. `0x8000_0000` or `-1`), it must raise `AssertionError`. `from_int` must be callable both on the class and via an existing instance.
- `to_int()` must return the high component shifted left by 16 bits, bitwise-OR'd with the low component. It must raise `AssertionError` if the high component is outside `0 <= x <= 0x7FFF` or the low component is outside `0 <= x <= 0xFFFF` (e.g. high component `-1`, low component `-1`, low component `0x10000`, or high component `0x8000`).
- The two conversions must round-trip: for any `0 <= num <= 0x7FFF_FFFF`, `from_int(num).to_int() == num`; and for any valid component pair, constructing an instance from it, converting it with `to_int()` and parsing the result back with `from_int` yields an equal instance. For example, `0x0008_0001` corresponds to high component 8 and low component 1, and `0x7FFF_FFFF` corresponds to high component `0x7FFF` and low component `0xFFFF`.

## New Interfaces

- Name: `from_int` (on the new value object class)
- Type: classmethod
- Input: cls, num: int
- Output: an instance of the value object class
- Description: Parses a 32-bit integer (`0 <= num <= 0x7FFF_FFFF`) into an instance with high (bits 31–16) and low (bits 15–0) components; raises AssertionError for out-of-range input.

- Name: `to_int` (on the new value object class)
- Type: method
- Input: self
- Output: int
- Description: Returns the packed integer (high component shifted left by 16, OR'd with the low component); raises AssertionError if the high component is not in `0..0x7FFF` or the low component is not in `0..0xFFFF`.
</change_description>

<questions>
[D1] What is the exact class name of the new value object, in which module and file path must it be defined, what is its constructor signature (parameter names and types), and what are the exact names of the two attributes holding the high and low components?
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
