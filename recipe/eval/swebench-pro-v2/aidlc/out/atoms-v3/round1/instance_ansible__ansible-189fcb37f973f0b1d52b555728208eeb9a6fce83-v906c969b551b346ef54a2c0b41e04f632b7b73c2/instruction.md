You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: Infoblox fixed address entries cannot be managed from Ansible

### Description
Ansible reaches a range of Infoblox NIOS object types, but a fixed address, the entry that ties one IP address to the MAC address of a particular client inside a subnet and its view, is not one of them. There is no path to create such an entry, to change the metadata carried alongside it such as its descriptive remark or its extensible attributes once it exists, or to remove it again, and neither IPv4 nor IPv6 addresses are covered. Users who need fixed address assignments fall back on manual steps or workarounds outside Ansible, so the assignment is never expressed declaratively and a play that runs twice can leave a duplicate entry behind instead of leaving an entry that is already correct untouched. Matching an existing fixed address is part of the same gap, because a lookup that weighs every identifying field it is handed does not recognise a record whose hostname or address has drifted from the values a play supplies, even when the MAC address that the entry actually serves is unchanged.
</change_description>

<questions>
[R2] Which IP address families must the new fixed-address module support? For each family, what representative address and containing-network values (in the exact notation, including any prefix length) must work?

[D1] What exact name must the new Ansible module for managing Infoblox fixed addresses have, and at what exact file path in the repository must it live?

[D2] Which class from the existing Infoblox NIOS API layer must the new module expose at module scope, and at what file path does that API layer live? Which method of that class, with what exact signature, drives the create/update/delete lifecycle for the fixed-address objects?

[D3] Which module-scope constants must the NIOS API layer expose for the WAPI object types of IPv4 and IPv6 fixed addresses? Give their exact names and exact string values, and say how they are imported and used by the new module.

[D4] Which parameters must the new module's argument specification include? Which of them are marked as required for the Infoblox object, and with what exact flag? For the list-of-dicts parameter that carries extra per-address configuration entries: how are its entries processed before use, and which sub-keys do its entries define?

[D5] What exact name, signature and file location must the module-scope function have that decides the address family of the supplied IP address? What are the types of its inputs, and what exactly does it return (shape and element types)?

[D6] What exact name, signature and file location must the module-scope function have that turns the module's list parameter of extra per-address configuration entries into WAPI-ready data? What is its input type and what does it return?

[D7] What is the name of the new module's entry-point function, what are its inputs and outputs, and which steps does it perform, in what order?

[F1] When the requested state asks for the fixed address to exist and no matching object exists yet, what must running the WAPI module do? Which API method must be invoked, how many times, with which arguments, and which fields must the payload contain?

[F2] When the requested state asks for the fixed address to exist and a matching object already exists, but it differs from the supplied parameters (for example in its remark), what must running the WAPI module do to the existing object, and what must it report?

[F3] When the requested state asks for the fixed address to be removed and a matching object exists: what is that state value, which API method must be invoked, how many times and with what argument taken from the existing object, and what must the result report?

[F4] When the API layer's object-reference lookup checks whether a fixed-address object already exists, how exactly must it build the filter passed to the underlying object fetch? Which fields must be included or excluded, under what conditions does this rule apply, how does it interact with other keys present in the lookup context, and how does it affect lookups for other object types?

[F5] How must the address-family function decide whether the supplied IP denotes IPv4 or IPv6? Which part of the input string is evaluated, and what does it return for each family?

[F6] How must the address-family function change the address parameter's key for each family, and in which data structures must that change happen? What happens to the value and to the original key?

[F7] How must the function that transforms the extra per-address configuration entries treat the key/value pairs of each entry? Which pairs are dropped and which are kept, and in what form?

[F8] What validation must the function that transforms the extra per-address configuration entries apply to each resulting entry? When validation fails, which failure call must it make and with what exact error message?

[F9] What default values does the argument specification define for the requested state, the network view, and the sub-fields within each entry of the list of extra per-address configuration entries?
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

Give one entry for every question id: R2, D1, D2, D3, D4, D5, D6, D7, F1, F2, F3, F4, F5, F6, F7, F8, F9.
