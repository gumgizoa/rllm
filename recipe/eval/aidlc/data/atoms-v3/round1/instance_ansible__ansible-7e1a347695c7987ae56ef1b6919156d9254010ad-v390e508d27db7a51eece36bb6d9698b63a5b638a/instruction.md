You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Link Aggregation Groups Cannot Be Managed Declaratively


## Description
Ruckus ICX 7000 series switches lack an Ansible module for declaratively creating, modifying, removing, and purging link aggregation groups. This prevents users from consistently managing LAG definitions and their port membership through network automation.

## Requirements
- The `icx_linkagg` module must support declarative creation, modification, deletion, and purging of link aggregation groups on Ruckus ICX 7000 series switches.

- LAGs removed by purging (those existing in the running configuration but not in the desired LAG definitions) must be removed using commands such as `no lag LAG2 dynamic id 200`.

- `exec_command` must be resolvable as a module-level attribute of `icx_linkagg`.

- The command opening the LAG configuration block and the command closing it must also be emitted when the LAG already exists and no member changes are required.

- The module must recognize a member given as a single port, such as `ethernet 1/1/4`, and a member given as a port range written as a starting port, the keyword `to`, and an ending port, such as `ethernet 1/1/4 to 1/1/7`.

- Port ranges must be expanded inclusively from the starting port through the ending port while preserving the slot and module prefix, and every expanded member must be named with the unabbreviated `ethernet` keyword.

- Member entries found in both the current and the desired configuration must not produce member commands.

- At module startup, `exec_command` must be available at module scope and called as `exec_command(module, 'skip')` before the desired and current LAG states are processed.

- Each LAG may define a list of member port entries or port ranges. The module must add and remove member port entries according to the difference between the desired and current configurations.

## New Interfaces
- Name: `icx_linkagg.range_to_members`

- Type: function

- Input: `ranges: str`, `prefix: str = ""`

- Output: `list`

- Description: Converts port and port-range expressions into a list of normalized member port names.

- Name: `icx_linkagg.map_config_to_obj`

- Type: function

- Input: `module: AnsibleModule`

- Output: `dict`

- Description: Reads the current device configuration and returns its LAG definitions keyed by LAG ID.

- Name: `icx_linkagg.map_params_to_obj`

- Type: function

- Input: `module: AnsibleModule`

- Output: `list`

- Description: Converts the module parameters into a normalized list of desired LAG definitions.

- Name: `icx_linkagg.search_obj_in_list`

- Type: function

- Input: the LAG ID (`str`), `lst: list`

- Output: `dict`, or a null value

- Description: Returns the LAG definition matching the specified LAG ID, or a null value when no match exists.

- Name: `icx_linkagg.is_member`

- Type: function

- Input: `member: str`, `lst: list`

- Output: `bool`

- Description: Determines whether a port is contained in a list of individual ports or port ranges.

- Name: `icx_linkagg.map_obj_to_commands`

- Type: function

- Input: `updates: tuple`, `module: AnsibleModule`

- Output: `list`

- Description: Produces the ICX CLI commands required to transition from the current LAG configuration to the desired configuration.
</change_description>

<questions>
[D1] At what exact file path in the repository should the new icx_linkagg module be created?

[F1] Which values does the module's `state` parameter accept, and what is its default value?

[R4] How can a user manage several LAG definitions in a single module invocation? Give the exact parameter name and which fields each entry in it supports.

[R5] What is the exact name of the module option that turns on purging? When it is enabled, which LAGs are removed?

[R6] Through which module parameter can users control whether the desired LAG state is compared with the device's running configuration? Give its exact name and describe what it governs.

[F3] How is the default value of the `check_running_config` parameter determined when the user does not set it?

[F5] For each desired LAG that should exist, what exact CLI commands open and close its configuration block? Give the format of the opening command in terms of the LAG's name, mode and group ID.

[F7] What exact commands should the module emit for a LAG that is explicitly requested to be removed? Which other commands, if any, should accompany them?

[F12] For a LAG that does not yet exist in the running configuration, what exact command is emitted for each supplied member entry? How is an entry that was supplied as a port range represented in the emitted commands?

[F13] When modifying an existing LAG, what exact command is emitted for a current member that is not part of the desired membership? How are these commands split per member?

[F14] When modifying an existing LAG, what commands are emitted for desired members that are not in the current membership? How are members handled that were originally supplied as part of a port range?

[F16] When a desired LAG that should be present is given without any `members`, what happens to its existing membership? Which commands are emitted for it?

[D9] What is the module's entry-point function? Give its exact name, its inputs and its return value, and describe its responsibilities.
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

Give one entry for every question id: D1, F1, R4, R5, R6, F3, F5, F7, F12, F13, F14, F16, D9.
