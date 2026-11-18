## Title: BIG-IP message routing routes cannot be managed from Ansible


### Description
Ansible has no module for managing message routing routes on F5 BIG-IP devices: there is no `network.f5.bigip_message_routing_route`. A playbook cannot declare a generic message routing route as a desired configuration, so creating a route, changing the settings of one that already exists, and removing one that is no longer needed all have to be done by hand through the BIG-IP user interface or through custom REST scripts. Those steps are error prone and are not idempotent, so a play that runs twice cannot be relied on to leave the device in the condition it describes.

## Requirements
- A new Ansible module named `bigip_message_routing_route` must exist and be available for use.

- The peer selection mode parameter must accept the choices `ratio` and `sequential`, and the parameter selecting the BIG-IP administrative namespace in which the route lives must default to `"Common"`.

- Parameter handling must expose values for each of the module's options.

- Constructing parameter objects from module input and from API-shaped data must be supported via a module-input parameter class and `ApiParameters`, with consistent field mappings: values read from the device use the field names `sourceAddress`, `destinationAddress` and `peerSelectionMode`, which must be exposed as the corresponding source address, destination address and peer selection mode module options respectively, while the remaining fields keep their names; the same device field names must be used when sending values to the device.

- Comparison logic must detect differences for the descriptive text, source address, destination address, peer selection mode, and peer list between desired and current configurations; a route whose current peer selection mode differs from the requested one must be treated as needing an update, and the requested value must appear in the result.

- When the module is asked to ensure the route exists and the route does not exist, the result must indicate `changed=True` and include the provided parameter values.

- When the module is asked to ensure the route exists and the route exists but differs in one or more parameters, the result must indicate `changed=True` and include the updated values.

- When the module is asked to remove the route and the route exists, the route must be removed from the device and the result must indicate `changed=True`.

- The module result dictionary must include the descriptive text, source address, destination address, peer selection mode, and peer list values only for values that were provided or changed, and must omit those keys otherwise; for example, a removal that supplies no such values produces no key for the descriptive text.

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

- Name: `bigip_message_routing_route.ApiParameters`

- Description: Parameter view over device API responses for BIG-IP message routing routes.

- Name: `bigip_message_routing_route.Changes`

- Description: Tracks effective changes and renders values to return from module execution.

- Name: `bigip_message_routing_route.UsableChanges`

- Description: Concrete change set used by managers during create and update operations.

- Name: `bigip_message_routing_route.ReportableChanges`

- Description: Change view for values reported in the module result.

- Name: `bigip_message_routing_route.Difference`

- Input: want: Parameters, have: Parameters = None

- Description: Compares desired vs current configuration for specific fields like the descriptive text, addresses, and peer list.

- Name: `bigip_message_routing_route.BaseManager`

- Input: module: AnsibleModule, kwargs: dict

- Description: Shared CRUD flow including create-or-remove routing, idempotency checks, and result assembly.

- Name: `bigip_message_routing_route.ModuleManager`

- Description: Top-level dispatcher that validates context and selects the appropriate manager.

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
- Name: `bigip_message_routing_route.ApiParameters`
- Type: class
- Input: params: dict
- Output: N/A
- Description: Parameter view over device API responses for BIG-IP message routing routes.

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
- Description: Compares desired vs current configuration for specific fields like the descriptive text, addresses, and peer list.

- Path: `lib/ansible/modules/network/f5/bigip_message_routing_route.py`
- Name: `bigip_message_routing_route.BaseManager`
- Type: class
- Input: module: AnsibleModule, kwargs: dict
- Output: N/A
- Description: Shared CRUD flow including create-or-remove routing, idempotency checks, and result assembly.

- Path: `lib/ansible/modules/network/f5/bigip_message_routing_route.py`
- Name: `bigip_message_routing_route.ModuleManager`
- Type: class
- Input: module: AnsibleModule, kwargs: dict
- Output: N/A
- Description: Top-level dispatcher that validates context and selects the appropriate manager.

- Path: `lib/ansible/modules/network/f5/bigip_message_routing_route.py`
- Name: `bigip_message_routing_route.main`
- Type: function
- Input: N/A
- Output: N/A
- Description: Module entry point that builds the argument specification, instantiates the module, runs the manager, and exits with the result or fails with the error message.
