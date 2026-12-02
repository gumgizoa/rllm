You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Add an Ericsson ECCLI command module to Ansible Network

## Description

Ansible Network does not currently provide a module for running commands on Ericsson ECCLI devices. Users cannot send arbitrary CLI commands to an ECCLI node, evaluate the command output against conditions, or safely interact with the device in check mode. This blocks basic network automation tasks like executing CLI commands, gathering device information, and implementing conditional logic based on command outputs.

## Current Behavior

There is no `eric_eccli_command` module, so playbooks cannot run commands against ECCLI devices, cannot wait for command output to satisfy conditions, and have no defined behavior for configuration commands under check mode.

## Expected Behavior

Ansible should provide an `eric_eccli_command` module that sends a list of commands to a remote ECCLI device and returns their output. The module should support a `wait_for` list of conditions evaluated against the command output, with a `match` policy of `all` (every condition must hold) or `any` (a single condition is sufficient). It should retry running the commands up to `retries` times, waiting `interval` seconds between attempts, and fail if the conditions are never satisfied. It should also support check mode: any command that begins with `conf` is treated as a configuration command, and in check mode such commands are not executed; instead the module records a warning. Outside check mode, configuration commands run normally and no warning is produced. Command execution is delegated to a `run_commands` helper provided by a new `eric_eccli` module utilities file so that the transport layer can be supplied independently of the command module.

## Requirements
- A new module utilities file at `lib/ansible/module_utils/network/eric_eccli/eric_eccli.py` must expose a `run_commands(module, commands, check_rc=True)` callable that the command module imports by name and invokes to execute the requested commands against the target device, returning their textual outputs as a list with one entry per command.

- `parse_commands` in `lib/ansible/modules/network/eric_eccli/eric_eccli_command.py` must transform the module's `commands` parameter into a normalized list of command items and treat any command whose text starts with `conf` as a configuration command.

- When check mode is enabled, `parse_commands` must remove each configuration command from the returned command list so it is not executed.

- When check mode is not enabled, configuration commands must remain in the command list and be executed normally, and no warning must be appended, so the resulting warnings list is empty.

- The `main` function must initialize an Ansible module that supports check mode, accepting a required `commands` list along with `wait_for` (alias `waitfor`), `match` (choices `any`/`all`, default `all`), `retries` (default 10), and `interval` (default 1) parameters, and must collect warnings for commands skipped based on execution mode and expose them under a `warnings` key.

- `main` must build a conditional for each entry in `wait_for` and evaluate them against the command outputs after each attempt, re-running the commands and sleeping `interval` seconds between attempts until the conditions are satisfied, succeeding as soon as they are met. With `match` set to `all`, every conditional must be satisfied; with `match` set to `any`, satisfying a single conditional is sufficient.

- The number of command executions must follow the retry configuration: with the default `retries` of 10 the commands are run up to 10 times, and with `retries` set to 2 they are run up to 2 times. When the `wait_for` conditions are never satisfied within the configured number of retries, `main` must fail the module and report the unmet conditionals.

- On success, `main` must exit with `changed` set to `False` and return the collected command outputs under a `stdout` key (a list with one entry per executed command).

## New Interfaces
- Path: `lib/ansible/module_utils/network/eric_eccli/eric_eccli.py`
- Name: `run_commands`
- Type: function
- Input: module: AnsibleModule, commands: list, check_rc: bool
- Output: list
- Description: Executes the given commands against the device and returns their per-command outputs.

- Path: `lib/ansible/modules/network/eric_eccli/eric_eccli_command.py`
- Name: `eric_eccli_command`
- Type: file
- Input: N/A
- Output: N/A
- Description: New Ansible module for running commands on remote devices running Ericsson ECCLI.

- Path: `lib/ansible/modules/network/eric_eccli/eric_eccli_command.py`
- Name: `parse_commands`
- Type: function
- Input: module: AnsibleModule, warnings: list
- Output: list
- Description: Normalizes the module commands and, in check mode, removes config commands.
</change_description>

<questions>
[F4] When parse_commands skips a configuration command in check mode, what exact warning string should it append to the warnings list? How should the skipped command's text be embedded in that string?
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

Give one entry for every question id: F4.
