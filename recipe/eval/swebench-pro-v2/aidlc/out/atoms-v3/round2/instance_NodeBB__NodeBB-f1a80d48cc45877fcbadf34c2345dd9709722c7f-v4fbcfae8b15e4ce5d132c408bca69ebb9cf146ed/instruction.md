You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: Privileges do not declare their type, so nothing that exposes them can tell one kind from another

### Description
Privileges do not declare what kind of privilege they are. Nothing in the privilege data says that finding a category is a viewing privilege or that moderating is a moderation one, so the responses that expose privilege data carry no type information and neither do the cells rendered for each privilege. Copying privileges from one category to another is driven by numeric ranges over the privilege list, so which privileges a copy covers depends on their position rather than on what they are, and adding or reordering a privilege silently changes it. A plugin that registers an extra privilege through the initialization hook has no way to declare a category for it.

## Requirements

- The template helper that renders privilege state cells must accept a third argument mapping each privilege name to its type category, in addition to the member identifier and the per-privilege state map it already receives.
- Each privilege cell rendered by the template helper must include a `data-type` attribute whose value is the type looked up for that privilege from the supplied types map, placed after the existing `data-privilege` (privilege name) and `data-value` (privilege boolean state) attributes.
- Every privilege defined in the internal category and global privilege mappings must declare a `type` that is one of `viewing`, `posting`, `moderation` or `other`.
- In the category mapping, the find/access-category/access-topics privileges must be `viewing`; the view-deleted, purge and moderate privileges must be `moderation`; and the remaining topic/post creation, reply, schedule, tag, edit, history, delete and vote privileges must be `posting`.
- In the global mapping, the content/user/tag/group search-and-view and local-login privileges must be `viewing`; the chat, upload, signature, invite and group-creation privileges must be `posting`; and the ban, mute and view-users-info privileges must be `moderation`.
- Every privilege in the internal admin mapping must instead carry the type `admin`, since the viewing/posting/moderation/other categories do not apply to admin privileges.
- Once a privilege module finishes initializing, every entry of its privilege map that carries no explicit type must have the type `other`, including an entry that a listener of that module's initialization hook contributed without one.
- The category privilege module must also expose a method that takes a filter and returns the names of all category privileges in their original insertion order when that filter is falsy, and only the names whose type matches it, still in insertion order, when a type string is given.
- Responses that expose privilege data, including the category-specific, global and admin privilege payloads, must include an array holding one entry per privilege in the privilege mapping's insertion order, each entry carrying the display string associated with the privilege and its type category.
- In those responses, each individual member entry of the `users` list and each individual member entry of the `groups` list must carry its own `types` object next to the `privileges` map that entry already carries.
- Each of those per entry `types` objects must hold one key for every privilege present in that same entry's `privileges` map, spelled exactly as that map spells it, so a user entry is keyed by the bare privilege name and a group entry by the `groups:` prefixed name, and each key must map to the type category of that privilege.
- Copying category privileges between categories must accept a filter argument that is a privilege type string; when a type filter is supplied, only privileges whose type matches that filter must be copied to the destination, and privileges of other types must be left ungranted on the destination.
</change_description>

<questions>
[D3] What function must the category and global privilege modules each expose to look up a single privilege's category? Give its exact name, the files it lives in, its parameter (name and type) and its return type.

[F6] What does the privilege-category lookup function on the category and global privilege modules return for a known privilege name? What does it return for a name not present in the corresponding mapping?

[D4] What function must the category privilege module expose for listing category privilege names restricted by category? Give its exact name, file location, parameter (name and type) and return type.

[D5] Under what exact field name must the privilege payloads expose each privilege's display string and category? What is the shape of that field and the exact names of the fields in each of its entries?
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

Give one entry for every question id: D3, F6, D4, D5.
