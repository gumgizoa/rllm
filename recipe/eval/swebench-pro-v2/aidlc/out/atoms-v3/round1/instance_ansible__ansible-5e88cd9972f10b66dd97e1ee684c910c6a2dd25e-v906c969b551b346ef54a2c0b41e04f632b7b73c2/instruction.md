You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Missing module for managing device accounts

## Description

Currently, there is no dedicated module for managing users on network devices, so creating, modifying, or deleting users requires manual CLI commands or custom scripts, which makes automation unreliable.

A new `pn_user` module is needed to manage user accounts on Pluribus Networks devices through the CLI. It must support the `present`, `absent`, and `update` states, mapping them respectively to the `user-create`, `user-delete`, and `user-modify` CLI actions, and carry the values of `pn_cliswitch`, `pn_name`, `pn_scope`, and `pn_password` into the command it builds.

The command must be assembled on top of the shared base CLI prefix produced for the target switch. For switch `sw01` this base prefix is `/usr/bin/cli --quiet -e --no-login-prompt  switch sw01` and contains two spaces before `switch`. The action and name segment is appended in the form ` <action> name <name> ` (a leading space, the action keyword, ` name `, the name value, and a trailing space), and any further ` scope <scope>` and ` password <password>` segments are each appended with a single leading space. As a consequence, the trailing space left after the name yields a double space before the following keyword, and a delete command (which appends no further segments) ends with a trailing space.

## Requirements
- The `pn_user` module should be available as the entry point for managing device accounts through the CLI, supporting the `present`, `absent`, and `update` states.

- Choosing `present` should result in a `user-create` action, `absent` in a `user-delete` action, and `update` in a `user-modify` action.

- The module should accept the inputs `pn_cliswitch`, `pn_name`, `pn_scope`, and `pn_password`, and the provided values should be carried into the resulting command.

- The command must be built on top of the base CLI prefix produced for the target switch, which for switch `sw01` is `/usr/bin/cli --quiet -e --no-login-prompt  switch sw01` (note the two spaces between `--no-login-prompt` and `switch`). The action and name segment must be appended in the form ` <action> name <name> ` (a leading space, the action keyword, ` name `, the name value, and a trailing space). Any further segments such as ` scope <scope>` and ` password <password>` are each appended with a single leading space, so the trailing space left after the name yields a double space before the following keyword.

- When `absent` is requested with `pn_cliswitch` `sw01` and `pn_name` `foo`, the resulting command should be exactly `/usr/bin/cli --quiet -e --no-login-prompt  switch sw01 user-delete name foo ` (with a trailing space and no `scope`/`password` segments appended for delete).

- When `update` is requested with `pn_cliswitch` `sw01`, `pn_name` `foo`, and `pn_password` `test1234`, the resulting command should be exactly `/usr/bin/cli --quiet -e --no-login-prompt  switch sw01 user-modify name foo  password test1234`.

- A create, delete, or update that runs should be reported as a change applied to the target.

## New Interfaces
- Name: `pn_user`
- Type: file
- Input: NA
- Output: NA
- Description: New Ansible module for managing users on Pluribus Networks devices, supporting create, modify, and delete operations.
</change_description>

<questions>
[F4] What exact command string should the module build when the present state is requested with pn_cliswitch sw01, pn_name foo, pn_scope local and pn_password test123? Please give the full string, including the exact spacing.

[D1] At which exact file path in the repository should the new pn_user module be created?

[D2] What function should the module provide to execute the constructed CLI command for the requested operation? Please give its exact name and full parameter list. Also, how is the mapping from the states (present, absent, update) to the CLI actions passed to it: what is the parameter name and the structure of that mapping?

[D3] What module-level helper should the module provide to look up the user named by pn_name before acting? Please give its exact name, its parameters with their types, its return type, and what the returned value represents.

[D4] What is the exact name and signature (inputs and outputs) of the module's top-level entry-point function, and which responsibilities should that function handle?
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

Give one entry for every question id: F4, D1, D2, D3, D4.
