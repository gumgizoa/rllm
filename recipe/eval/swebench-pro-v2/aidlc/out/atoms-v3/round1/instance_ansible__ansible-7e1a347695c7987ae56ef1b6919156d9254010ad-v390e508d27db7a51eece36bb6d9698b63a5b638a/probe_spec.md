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
