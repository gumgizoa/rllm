You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: Privileges do not declare their kind, so nothing that exposes them can tell one kind from the next

### Description
Privileges do not declare what kind of privilege they are. Nothing in the privilege data says which category finding a category or moderating belongs to, so the responses that expose privilege data carry no such category information and neither do the cells rendered for each privilege. A plugin that registers an extra privilege through the initialization hook has no way to declare a category for it.

## Requirements

- Responses that expose privilege data, including the category-specific, global and control panel privilege payloads, must expose each privilege's display string and its category.
</change_description>

<questions>
[D1] How must the signature of the template helper that renders privilege state cells change so it can output each privilege's category: which arguments does it take, in what order, and what is the shape of any new argument?

[F1] What attribute must each privilege cell rendered by the template helper carry to expose the privilege's category? Where does its value come from, and where exactly is it placed relative to the cell's existing attributes (name those existing attributes)?

[D2] In the internal category and global privilege mappings, what field must every privilege declare to state its category? What is the exact, complete set of values that field may take?

[F2] For each privilege in the category privilege mapping, which category value is it assigned? Give the full assignment of every privilege to its category.

[F3] For each privilege in the global privilege mapping, which category value is it assigned? Give the full assignment of every privilege to its category.

[F4] What category value must the privileges in the internal control panel privilege mapping carry, and does the same set of category values used for the category and global mappings apply to them?

[F5] After a privilege module finishes initializing, what category must a privilege map entry have if it was defined without an explicit one? Does that also cover entries a plugin adds through the module's initialization hook?

[D3] What function must the category and global privilege modules each expose to look up a single privilege's category? Give its exact name, the files it lives in, its parameter (name and type) and its return type.

[F6] What does the privilege-category lookup function on the category and global privilege modules return for a known privilege name? What does it return for a name not present in the corresponding mapping?

[D4] What function must the category privilege module expose for listing category privilege names restricted by category? Give its exact name, file location, parameter (name and type) and return type.

[F7] What does the category privilege module's function for listing privilege names by category return when no filter (a falsy value) is given? What does it return when a category string is given, and in what order are the names returned?

[D5] Under what exact field name must the privilege payloads expose each privilege's display string and category? What is the shape of that field and the exact names of the fields in each of its entries?

[F8] How many entries must the payload array holding each privilege's display string and category contain, and in what order must they appear?

[D6] In the privilege payloads, where exactly must per-privilege category information be attached for individual user member entries and individual group member entries? Give the exact field name, and say where it sits relative to the existing map of privilege states each entry already carries.

[F9] In the per-member category object attached to each user and group entry of the privilege payloads, which keys must it contain? How are the keys spelled for user entries versus group entries, and what does each key map to?

[R4] When copying category privileges from one category to another, how must the set of privileges to copy be selected? What kind of argument controls that selection, and what existing selection mechanism does it replace?

[F10] When a category filter is supplied to a category privilege copy, which privileges are copied to the destination category? What happens on the destination to the privileges that do not match?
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

Give one entry for every question id: D1, F1, D2, F2, F3, F4, F5, D3, F6, D4, F7, D5, F8, D6, F9, R4, F10.
