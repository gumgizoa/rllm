You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: OpenSSH-compatible agent forwarding modes are missing in tsh

### Description
The `tsh` client only forwards the internal tsh key agent to remote hosts. Users cannot choose between disabling agent forwarding, forwarding the system SSH agent, or forwarding the internal tsh agent. This makes it impossible to configure the desired agent forwarding mode to match standard OpenSSH behavior.

## Requirements

- `ForwardAgent` must support three modes: forwarding the system SSH agent, forwarding the internal tsh agent, and disabling agent forwarding.

- The `ForwardAgent` field in `Options` must be of type `AgentForwardingMode`.

## New Interfaces

- Path: `lib/client/api.go`
- Name: `AgentForwardingMode`
- Type: type
- Input: NA
- Output: NA
- Description: Exported type that represents the SSH agent forwarding mode for a Teleport client. Allows client configuration to distinguish between disabled forwarding, forwarding the system SSH agent, and forwarding the internal tsh agent.
</change_description>

<questions>
[F1] Which exact string values must the ForwardAgent option parser accept, and which of the three forwarding modes (system SSH agent, internal tsh agent, disabled) does each value map to?

[F2] How must the ForwardAgent option parser handle a value that is not one of the supported values?

[F3] What agent forwarding mode applies when no ForwardAgent value is explicitly configured?

[D2] What are the exact names of the constants of type AgentForwardingMode that represent the three forwarding modes, and which name corresponds to which mode?

[D4] How should the change of the ForwardAgent field in Options to AgentForwardingMode be carried out with respect to backward compatibility: should the old field type be kept, should any additional or parallel field be added, or should existing code that assigns to the field be kept compiling unchanged?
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

Give one entry for every question id: F1, F2, F3, D2, D4.
