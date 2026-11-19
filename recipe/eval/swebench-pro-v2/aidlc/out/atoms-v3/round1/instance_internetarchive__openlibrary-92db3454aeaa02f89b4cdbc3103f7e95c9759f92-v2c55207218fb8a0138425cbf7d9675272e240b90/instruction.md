You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title

Keep Solr boolean clause limit aligned with reading-log filter cap

## Problem Description

The reading-log search can generate very large boolean queries. The application enforces a maximum cap, while Solr enforces its own maximum. If these values drift out of sync, searches may fail or behave inconsistently.

## Impact

When Solr’s configured limit is lower than the backend cap, large reading-log searches may trigger errors or return incomplete results. Aligning both values ensures reliability for users with extensive logs.

## Expected Behavior

Both values remain aligned so that large reading-log queries can execute consistently without errors.

## Requirements
- The Solr service's configured maximum boolean clause limit must be an integer greater than or equal to the application's reading-log filter cap.

- The application's reading-log filter cap must not exceed the boolean clause limit configured for the Solr service so that the two limits stay aligned.

## New Interfaces
No new interfaces are introduced.
</change_description>

<questions>
[R2] In which file is the Solr service's boolean clause limit configured, and through exactly which environment variable and which JVM system property flag should that limit be set?

[F1] What exact numeric value should the Solr service's maximum boolean clause limit be set to, and how exactly should that setting appear in the Solr service's configuration?

[F3] What formatting rules apply to the Solr JVM options value in the compose configuration: may it span multiple lines, and how must the individual flags be separated so they can be parsed?

[D1] Where exactly (file path / module) does the application's reading-log filter cap live, what is the exact name and type of that constant, and what are the constraints on how other modules access it?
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

Give one entry for every question id: R2, F1, F3, D1.
