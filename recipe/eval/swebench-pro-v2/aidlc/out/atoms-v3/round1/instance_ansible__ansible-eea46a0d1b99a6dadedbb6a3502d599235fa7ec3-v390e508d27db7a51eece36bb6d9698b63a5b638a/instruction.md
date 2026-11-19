You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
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
</change_description>

<questions>
[D1] What is the exact name of the new ECCLI command module, and at what file path in the repository should it be created?

[D2] How should the command module actually execute commands on the device? Which shared helper function should it import for this: its exact name, the file path of the module_utils file that defines it, its full signature including parameter names and default values, and what it returns?

[F4] When parse_commands skips a configuration command in check mode, what exact warning string should it append to the warnings list? How should the skipped command's text be embedded in that string?

[F6] Which allowed values does the `match` parameter accept, and what is its default? What are the default values of `retries` and `interval`?

[F12] When the module's main function finishes successfully, what exactly does it return in its exit result? Which keys does it set, what value does it report for whether the device was modified, and under which key and in what structure are the command outputs returned?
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

Give one entry for every question id: D1, D2, F4, F6, F12.
