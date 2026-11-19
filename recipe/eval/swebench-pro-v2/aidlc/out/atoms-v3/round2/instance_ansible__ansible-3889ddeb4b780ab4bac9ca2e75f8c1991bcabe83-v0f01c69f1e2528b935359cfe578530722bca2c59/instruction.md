You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Custom iptables chains cannot be managed directly


## Description
Currently, custom iptables chains cannot be created or removed directly through the module, so rule workflows that depend on those chains require separate setup and cleanup commands before rules can be applied or stale chains can be removed.

## Requirements
- The module must accept a `chain_management` boolean parameter that is disabled by default, and the ability to create or remove a user defined chain must take effect only while that parameter is enabled.

- When `chain_management` is enabled and `state` is `present`, the module must ensure the requested user defined chain exists, must create it only when it is missing, and must leave any rules already in that chain untouched.

- When `chain_management` is enabled and `state` is `absent` and no rule arguments are given, the module must remove the requested chain whenever that chain is currently present.

- When `chain_management` is enabled and the requested chain already exists, the module must not create it a second time.

- The module must treat the existence of a chain and the presence of a rule inside that chain as two separate facts when deciding whether a creation or a removal applies.

- When check mode is on, the module must still perform the existence checks for chain creation and removal and must hold back the creation or the removal itself, so that both behave consistently in normal and in check mode.

- When `state` is `present`, the module must determine rule presence through a `-C` rule check on the target `-t` table.

- When that `-C` rule check reports the rule absent, the module must run a `-L` chain listing on the same `-t` table with no rule arguments before it performs any rule change, whether or not `chain_management` is enabled and whether or not explicit rule arguments are supplied.

- When the `-C` rule check reports the rule already present, the module must issue no further commands.

- When `chain_management` is enabled and `state` is `present` and the chain is missing, a single invocation must both create the chain and still carry out the `-C` rule check and the append or insert, even when no explicit rule arguments are given, so that chain creation never stands in place of the rule handling.

- Chain creation must rely on a `-N` action on the target `-t` table with no rule arguments, must happen only for a currently absent chain while check mode is off, and must precede the append or the insert that the same invocation performs.

- When the module needs to know whether a chain exists, it must run a `-L` listing on the target `-t` table with no rule arguments, and must treat a zero exit status as meaning the chain is present.

- When custom chains need to be created or removed, that ability should be available and should stay off by default, only taking effect once `chain_management` is turned on.

- With `chain_management` enabled and state set to `present`, the module should ensure the requested user defined chain exists, creating it only when missing and leaving any rules already in that chain untouched.

- With `chain_management` enabled and state set to `absent` and no rule arguments given, the module should remove the requested chain when it is currently present.

- An already existing chain should never be created a second time when `chain_management` is enabled.

- The module should consider the existence of a chain and the presence of rules within it as two separate facts when deciding whether a creation or removal applies.

- Chain creation and removal should behave consistently in both normal and check mode, with the existence checks still taking place under check mode while the actual creation or removal is held back.

- For any state `present` invocation, independently of `chain_management` and of whether explicit rule arguments are given, the module MUST determine rule presence via a `-C` rule check on the target `-t` table, and when `-C` reports the rule absent it MUST additionally invoke a `-L` chain listing on the same `-t` table with no rule arguments before performing any rule change. This additional `-L` probe is a mandatory new contract of the `present` code path itself; it is NOT a chain_management-only feature and MUST NOT be gated on, guarded by, or short-circuited under `chain_management` being false, and it MUST NOT be skipped when explicit rule arguments are supplied. Implementations that place the `-L` probe inside an `if chain_management` block, or that skip it when a rule argument is present, do not satisfy this requirement.

- When `chain_management` is enabled under state `present`, a single invocation should be able to both create a missing chain and still carry out the usual `-C` rule check and the append or insert, even with no explicit rule arguments, so that chain creation never stands in place of the rule handling.

- Chain creation should rely on a `-N` action on the target `-t` table with no rule arguments, and should happen only for a currently absent chain while check mode is off.

- Whether a chain exists should be determined through a `-L` listing on the target `-t` table with no rule arguments, where a zero exit status indicates the chain is present.

- When `-C` reports the rule already present, perform no additional list/`-L` probes; issue exactly the probes described and nothing more.

- With `state=present` the command order is `-C` (rule check), then `-L` (chain probe) when the rule is absent, then `-N` when the chain is absent and `chain_management` is enabled, then the `-A`/`-I` rule change.

- The `-L` probe belongs to the rule-handling branch only; the `flush` and `policy` branches must issue no commands beyond their existing ones.

- Chain probe, creation and deletion commands must be `[iptables_path, '-t', <table>, <action>, <chain>]`, e.g. `['/sbin/iptables', '-t', 'filter', '-L', 'FOOBAR']`: the table before the action and no rule arguments.

## New Interfaces
- Path: `lib/ansible/modules/iptables.py`

- Name: `create_chain`

- Type: function

- Input: iptables_path: str, module: AnsibleModule, params: dict

- Output: NA

- Description: Creates a user-defined iptables chain by running the iptables -N command.

- Path: `lib/ansible/modules/iptables.py`

- Name: `check_chain_present`

- Type: function

- Input: iptables_path: str, module: AnsibleModule, params: dict

- Output: bool

- Description: Checks whether a user-defined iptables chain exists by running the iptables -L command and returning True if the chain is found.

- Path: `lib/ansible/modules/iptables.py`

- Name: `delete_chain`

- Type: function

- Input: iptables_path: str, module: AnsibleModule, params: dict

- Output: NA

- Description: Deletes a user-defined iptables chain.

- Path: `lib/ansible/modules/iptables.py`

- Name: `check_rule_present`

- Type: function

- Input: iptables_path: str, module: AnsibleModule, params: dict

- Output: bool

- Description: Checks whether a rule already exists in the target chain by running the iptables -C command and returning True when that command exits zero. It replaces the former check_present function, which no longer exists under that name.

- Output: None
</change_description>

<questions>
[F8] When state is absent and no rule arguments are given, exactly which iptables commands must the module run and which must it skip, both with chain management enabled and disabled? Which action flag and arguments does chain removal use, how many listing probes are issued, and under which conditions does the removal actually happen?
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

Give one entry for every question id: F8.
