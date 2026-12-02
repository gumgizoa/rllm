You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title
Support array input in meta.userOrGroupExists

## Description
`meta.userOrGroupExists` resolves one user or group slug per call. Callers that need to know about several slugs at once have no way to ask for them together: an array is not recognized as a collection of slugs, so the call either fails or reports an answer that does not correspond to the slugs that were supplied. Code that checks a batch of user or group names is left issuing one lookup per name, and there is no per-slug answer lined up with the collection it was asked about.

## Requirements
- When `meta.userOrGroupExists` receives an array of slugs, it must resolve to an array of booleans that has one entry per supplied slug, in the same order as the input, and the entry at each position must report whether the slug at that position identifies an existing user or an existing group.

- Each element of an array input must be evaluated on its own across both the user namespace and the group namespace, so a single call must be able to resolve to any mix of `true` and `false` entries.

- Provide for accepting either a single slug value or an array of slug values as input; return a Promise that resolves to a boolean[] for array input.

- Ensure existence is determined per slug across both user and group namespaces; consider a slug existing if it matches either namespace.

- Maintain output alignment for array input: preserve input order, preserve length one-to-one, and map duplicates positionally.

- Provide for mixed outcomes within array input, allowing combinations of true and false values depending on each slug’s existence.

## New Interfaces
- Path: `src/user/index.js`

- Name: `User.getUidsByUserslugs`

- Type: method

- Input: `userslugs: string[]`

- Output: `Promise<(number | null)[]>`

- Description: Resolves an array of userslugs to their UIDs, preserving input order and yielding null at the position of any userslug that does not belong to an existing user.

- Input: userslugs (string[])

- Output: Promise<(number | null)[]>

- Description: Retrieves UIDs for an array of userslugs, preserving order and returning null for non-existent slugs.
</change_description>

<questions>
[R2] When `meta.userOrGroupExists` is called with a single slug rather than an array, what exactly should the returned Promise resolve to, and what should that value report?

[F3] Should the slugs passed to `meta.userOrGroupExists` be transformed in any way before they are looked up, both for a single input and for each element of an array input? If so, which transformation, and which differences between names should it make irrelevant?

[F4] How should `meta.userOrGroupExists` handle invalid input, both for a single value and for elements of an array input? Which values count as invalid, does the call resolve or reject, and how does the error for an invalid array element relate to the error for an invalid single slug?

[F5] When `meta.userOrGroupExists` gets invalid input, what exact error message should it produce, and how should that error be delivered to the caller?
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

Give one entry for every question id: R2, F3, F4, F5.
