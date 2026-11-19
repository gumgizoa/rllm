## Title: BIG-IP message routing routes cannot be managed from Ansible


### Description
Ansible has no module for managing message routing routes on F5 BIG-IP devices: there is no `network.f5.bigip_message_routing_route`. A playbook cannot express a generic message routing route as desired state, so creating a route, changing the settings of one that already exists, and removing one that is no longer needed all have to be done by hand through the BIG-IP user interface or through custom REST scripts. Those steps are error prone and are not idempotent, so a play that runs twice cannot be relied on to leave the device in the state it describes.

## Requirements
- A new Ansible module named `bigip_message_routing_route` must exist and be available for use.

- The module's option selecting the BIG-IP administrative container for the route must default to `"Common"`.

- Parameter handling must expose values for the module's route options.

- Comparison logic must detect differences for the route's descriptive text, source address, destination address, peer selection mode, and peer list between desired and current configurations; a route whose current peer selection mode differs from the requested one must be treated as needing an update, and the requested value must appear in the result.

- When executed with the route requested to exist and the route does not exist, the result must indicate `changed=True` and include the provided parameter values.

- When executed with the route requested to exist and the route exists but differs in one or more parameters, the result must indicate `changed=True` and include the updated values.

- When executed with the route requested to be removed and the route exists, the route must be removed from the device and the result must indicate `changed=True`.

- Path: `lib/ansible/modules/network/f5/bigip_message_routing_route.py`

- Name: `bigip_message_routing_route`

- Type: file

- Input: N/A

- Output: N/A

- Description: New Ansible module for managing BIG-IP message routing generic routes with create, update, and delete operations.

- Name: `bigip_message_routing_route.Parameters`

- Type: class

- Input: params: dict

- Description: Base parameter container defining API field mappings and returnable/updatable attribute sets.

- Name: `bigip_message_routing_route.Changes`

- Description: Tracks effective changes and renders values to return from module execution.

- Name: `bigip_message_routing_route.UsableChanges`

- Description: Concrete change set used by managers during create and update operations.

- Name: `bigip_message_routing_route.ReportableChanges`

- Description: Change view for values reported in the module result.

- Name: `bigip_message_routing_route.Difference`

- Input: want: Parameters, have: Parameters = None

- Description: Compares desired vs current state for specific fields like the descriptive text, addresses, and peer list.

- Name: `bigip_message_routing_route.BaseManager`

- Input: module: AnsibleModule, kwargs: dict

- Description: Shared CRUD flow including routing by desired state, idempotency checks, and result assembly.

- Name: `bigip_message_routing_route.main`

- Type: function

- Description: Module entry point that builds the argument specification, instantiates the module, runs the manager, and exits with the result or fails with the error message.

## New Interfaces
- Path: `lib/ansible/modules/network/f5/bigip_message_routing_route.py`
- Name: `bigip_message_routing_route`
- Type: file
- Input: N/A
- Output: N/A
- Description: New Ansible module for managing BIG-IP message routing generic routes with create, update, and delete operations.

- Path: `lib/ansible/modules/network/f5/bigip_message_routing_route.py`
- Name: `bigip_message_routing_route.Parameters`
- Type: class
- Input: params: dict
- Output: N/A
- Description: Base parameter container defining API field mappings and returnable/updatable attribute sets.

- Path: `lib/ansible/modules/network/f5/bigip_message_routing_route.py`
- Name: `bigip_message_routing_route.Changes`
- Type: class
- Input: params: dict
- Output: N/A
- Description: Tracks effective changes and renders values to return from module execution.

- Path: `lib/ansible/modules/network/f5/bigip_message_routing_route.py`
- Name: `bigip_message_routing_route.UsableChanges`
- Type: class
- Input: params: dict
- Output: N/A
- Description: Concrete change set used by managers during create and update operations.

- Path: `lib/ansible/modules/network/f5/bigip_message_routing_route.py`
- Name: `bigip_message_routing_route.ReportableChanges`
- Type: class
- Input: params: dict
- Output: N/A
- Description: Change view for values reported in the module result.

- Path: `lib/ansible/modules/network/f5/bigip_message_routing_route.py`
- Name: `bigip_message_routing_route.Difference`
- Type: class
- Input: want: Parameters, have: Parameters = None
- Output: N/A
- Description: Compares desired vs current state for specific fields like the descriptive text, addresses, and peer list.

- Path: `lib/ansible/modules/network/f5/bigip_message_routing_route.py`
- Name: `bigip_message_routing_route.BaseManager`
- Type: class
- Input: module: AnsibleModule, kwargs: dict
- Output: N/A
- Description: Shared CRUD flow including routing by desired state, idempotency checks, and result assembly.

- Path: `lib/ansible/modules/network/f5/bigip_message_routing_route.py`
- Name: `bigip_message_routing_route.main`
- Type: function
- Input: N/A
- Output: N/A
- Description: Module entry point that builds the argument specification, instantiates the module, runs the manager, and exits with the result or fails with the error message.
