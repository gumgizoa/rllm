## Title: OpenSSH-compatible agent forwarding modes are missing in tsh

### Description
The `tsh` client only forwards the internal tsh key agent to remote hosts. Users cannot choose between disabling agent forwarding, forwarding the system SSH agent, or forwarding the internal tsh agent. This makes it impossible to configure the desired agent forwarding mode to match standard OpenSSH behavior.

## Requirements

- `ForwardAgent` must support three modes: forwarding the system SSH agent, forwarding the internal tsh agent, and disabling agent forwarding.

- Invalid `ForwardAgent` option values must be rejected.

- The constants `ForwardAgentNo`, `ForwardAgentYes`, and `ForwardAgentLocal` must be defined as values of type `AgentForwardingMode`.

- The `ForwardAgent` field in `Options` must be of type `AgentForwardingMode`.

## New Interfaces

- Path: `lib/client/api.go`
- Name: `AgentForwardingMode`
- Type: type
- Input: NA
- Output: NA
- Description: Exported type that represents the SSH agent forwarding mode for a Teleport client. Allows client configuration to distinguish between disabled forwarding, forwarding the system SSH agent, and forwarding the internal tsh agent.
