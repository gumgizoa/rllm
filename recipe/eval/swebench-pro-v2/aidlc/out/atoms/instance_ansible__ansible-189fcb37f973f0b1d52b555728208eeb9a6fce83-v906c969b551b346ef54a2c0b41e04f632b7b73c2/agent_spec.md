## Title: Infoblox DHCP fixed address entries cannot be managed from Ansible

### Description
Ansible reaches a range of Infoblox NIOS object types, but a DHCP fixed address, the entry that ties one IP address to the MAC address of a particular client inside a network and a network view, is not one of them. There is no path to create such an entry, to change the metadata carried alongside it such as its comment or its extensible attributes once it exists, or to remove it again, and neither IPv4 nor IPv6 addresses are covered. Users who need fixed address assignments fall back on manual steps or workarounds outside Ansible, so the assignment is never expressed as a desired state and a play that runs twice can leave a duplicate entry behind instead of leaving an entry that is already correct untouched. Matching an existing fixed address is part of the same gap, because a lookup that weighs every identifying field it is handed does not recognise a record whose hostname or address has drifted from the values a play supplies, even when the MAC address that the entry actually serves is unchanged.

## Requirements

- A new module named `nios_fixed_address` must be added to manage Infoblox DHCP Fixed Address entries. The module must import successfully without errors when loaded.

- The existing Infoblox NIOS API layer must expose two module-scope string constants identifying the WAPI object types for fixed addresses, named exactly `NIOS_IPV4_FIXED_ADDRESS` (whose value is exactly `fixedaddress`, for IPv4) and `NIOS_IPV6_FIXED_ADDRESS` (whose value is exactly `ipv6fixedaddress`, for IPv6). These two constants must be importable from that api module (referenceable as `api.NIOS_IPV4_FIXED_ADDRESS` and `api.NIOS_IPV6_FIXED_ADDRESS`) and referenced by the new module.

- The fields marked `ib_req=True` are `ipaddr`, `mac`, and `network`; other fields include `name` and `network_view`.

- When `state` is `absent` and a matching object exists, running the WAPI module must delete it: `delete_object` must be invoked once with the `_ref` of the existing object, and the result must report that a change occurred.

- When resolving whether a fixed-address object already exists, the API layer's object-reference lookup must, for the fixed-address object types (IPv4 or IPv6), narrow the search filter to match solely on the MAC address. Concretely, the underlying object-fetch invocation must be called with the fixed-address object type and a filter dict containing exactly one entry, the `mac` key set to the supplied MAC value; every other identifying field that would otherwise participate in the lookup (including but not limited to `name`, the address fields, `network`, and `network_view`) must be excluded from that filter. This mac-only narrowing must apply whenever the object type is IPv4 or IPv6 fixed-address, regardless of which other identifying keys are carried in the incoming lookup context, in particular, it must still take effect when the incoming context also carries a `name` value that would otherwise steer the lookup toward a different filtering strategy for non-fixed-address types. This behavior must be additive: lookup behavior for all non-fixed-address object types must be unchanged.

- Each entry of the module's DHCP option list parameter must contain at least one of the keys `name` or `num`; if an entry has neither, the module must call `module.fail_json` with the message exactly equal to ``one of `name` or `num` is required for option value``.

- The module's argument specification must define these defaults, observable on the resolved parameters passed to the WAPI layer: `state` defaults to the value requesting that the entry exist; `network_view` defaults to `default`; and within each entry of the option list parameter, `use_option` defaults to a true value and `vendor_class` defaults to `DHCP`. The option list parameter must be a list of dicts whose entries are transformed through a module-scope helper function before use.

## New Interfaces

- Path: `lib/ansible/modules/net_tools/nios/nios_fixed_address.py`
- Name: `nios_fixed_address`
- Type: file
- Input: NA
- Output: NA
- Description: New Ansible module file for configuring Infoblox NIOS DHCP Fixed Address entries (IPv4 and IPv6); it imports cleanly.
