# Add an Ericsson ECCLI command module to Ansible Network

## Description

Ansible Network does not currently provide a module for running commands on Ericsson ECCLI devices. Users cannot send arbitrary CLI commands to an ECCLI node, evaluate the command output against conditions, or safely interact with the device in check mode. This blocks basic network automation tasks like executing CLI commands, gathering device information, and implementing conditional logic based on command outputs.

## Current Behavior

There is no ECCLI command module, so playbooks cannot run commands against ECCLI devices, cannot wait for command output to satisfy conditions, and have no defined behavior for configuration commands under check mode.

## Expected Behavior

Ansible should provide a module that sends a list of commands to a remote ECCLI device and returns their output. The module should support a `wait_for` list of conditions evaluated against the command output, with a `match` policy of `all` (every condition must hold) or `any` (a single condition is sufficient). It should retry running the commands up to `retries` times, waiting `interval` seconds between attempts, and fail if the conditions are never satisfied. It should also support check mode: in check mode configuration commands are not executed; instead the module records a warning. Outside check mode, configuration commands run normally and no warning is produced.

## Requirements
- `parse_commands` in the new command module file must transform the module's command list parameter into a normalized list of command items.

- When check mode is enabled, `parse_commands` must remove each configuration command from the returned command list so it is not executed.

- When check mode is not enabled, configuration commands must remain in the command list and be executed normally, and no warning must be appended, so the resulting warnings list is empty.

- The module must build a conditional for each entry in `wait_for` and evaluate them against the command outputs after each attempt, re-running the commands and sleeping `interval` seconds between attempts until the conditions are satisfied, succeeding as soon as they are met. With `match` set to `all`, every conditional must be satisfied; with `match` set to `any`, satisfying a single conditional is sufficient.

- The number of command executions must follow the retry configuration: with the default `retries` of 10 the commands are run up to 10 times, and with `retries` set to 2 they are run up to 2 times. When the `wait_for` conditions are never satisfied within the configured number of retries, the module must fail and report the unmet conditionals.

## New Interfaces
- Name: `parse_commands`
- Type: function
- Input: module: AnsibleModule, warnings: list
- Output: list
- Description: Normalizes the module commands and, in check mode, removes config commands while appending a skip warning for each.
