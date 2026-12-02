You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title
Mount information cannot be gathered from most of a host's mount sources

## Description
A POSIX host records its mounts in more than one place, and the places disagree. Some mounts appear only in static configuration, some only in the live mount table, and on platforms that keep neither in a file the only account of them is what the `mount` command prints. Each of those is written in its own format, and the formats differ across Linux, Solaris, the BSDs and AIX.

Only part of that account can be gathered. What is reported covers the live mount table of the local host and leaves out the rest: nothing lets a caller say which of those sources to read, and nothing reads the formats that are not the local one, so a mount recorded only in a Solaris or an AIX file, or reported only by the mount command on a BSD host, cannot be obtained at all.

There is no control over the result either. Mounts cannot be restricted to particular devices or filesystem types, and nothing bounds how long a slow or unresponsive mount point may hold up the caller.

## Requirements
- Running the new `mount_facts` Ansible module must report the filesystem mounts of a POSIX host.

- The source-selection parameter must accept the aliases `all`, `static` and `dynamic`, a literal file path, and the literal value `mount`.

- `static` must resolve to `/etc/fstab`, `/etc/vfstab` and `/etc/filesystems`, in that order.

- A literal file path, and the literal `mount`, must be carried into the resolved list unchanged.

- Resolving the user sources `["static", "/etc/fstab"]` must produce `["/etc/fstab", "/etc/vfstab", "/etc/filesystems", "/etc/fstab"]`.

- A source already read, or one whose symlink target has already been read, must be skipped, and skipping it must not produce a warning of its own.

- The AIX `/etc/filesystems` parser must group the file into one stanza per mount point.

- When the source-selection parameter contains the literal `mount`, or when a dynamic source is requested and no dynamic source yields a mount, the configured mount binary must be run to collect mounts.

- When the mount-binary parameter is null, the run triggered by a dynamic source yielding no mounts must be skipped, while a literal `mount` entry in the source-selection parameter must still run it.

- The `mount_facts` Python module must import `os` and `subprocess` at module level, so that they are reachable as `mount_facts.os` and `mount_facts.subprocess`.

- Every external command the module runs, the mount binary and the UUID lookups alike, must be run by calling `subprocess.check_output` through that module-level `subprocess` name at call time, with its output handled as text, rather than through the `AnsibleModule` command runner.

- Listing `/dev/disk/by-uuid` and resolving symlink targets must likewise call `os.listdir` and `os.path.realpath` through that module-level `os` name at call time.

- The mount binary must be run with its resolved path string itself as the command, not wrapped in a list.

- When the mount binary times out, the message reported must be `Command '<resolved_path>' timed out after <N> seconds`.

- Parsing the mount binary stdout must detect on its own whether the output is Linux-style, BSD-style or AIX-style.

- Mount binary output that is none of the Linux, BSD or AIX shapes must yield no entries.

- The module must deduplicate by mount point through a step returning a `(mount_points, aggregate_mounts)` pair.

- On success the module must return an `ansible_facts` dict of the exact shape `{"mount_points": <dict>, "aggregate_mounts": <list>}`.

- When no mount is found, that output must be exactly `{'ansible_facts': {'mount_points': {}, 'aggregate_mounts': []}}`.

- The duration-limit parameter must bound how long each mount-information operation may take, the mount binary run and the mount-size gathering included.

- When an operation exceeds the duration limit and the expiry-behaviour parameter selects failure, which is also the unset default, the module must fail with the underlying expiry message: the one stated above for the mount binary, and the size-gathering expiry message for size gathering.

- When an operation exceeds the duration limit and the expiry-behaviour parameter selects silent handling, the module must carry on silently with that operation's result left out.

- Resolving a partition UUID on Linux must consult the entries under `/dev/disk/by-uuid`, then the device and UUID pairs reported by `lsblk`, then a `udevadm` property query, in that order, returning the first UUID found or null.

- Every external command the module runs, the mount binary and the UUID lookups alike, must be run by calling `subprocess.check_output` on the module-level `subprocess` name, rather than through the module's own command runner.

- The mount binary must be run with its resolved path as the whole command.

- Call `subprocess.check_output` and handle its result as `str`.

- On success call `module.exit_json(ansible_facts=...)` with `ansible_facts` as the only keyword argument.

- The `os` and `subprocess` modules must be reachable as the module attributes `mount_facts.os` and `mount_facts.subprocess`, and the `check_output`, `listdir` and `realpath` functions must be looked up through `mount_facts.subprocess`, `mount_facts.os` and `mount_facts.os.path` at call time, so that replacing those attributes at runtime takes effect.

## New Interfaces
- Path: `lib/ansible/modules/mount_facts.py`

- Name: `mount_facts.py`

- Type: file

- Input: NA

- Output: NA

- Description: Ansible module for retrieving detailed information about mounted filesystems from various static and dynamic sources on a POSIX host, with filtering by device and filesystem type.

- Path: `lib/ansible/modules/mount_facts.py`

- Name: `get_sources`

- Type: function

- Input: module: AnsibleModule

- Output: list[str]

- Description: Returns the resolved list of source filenames for the requested sources.

- Path: `lib/ansible/modules/mount_facts.py`

- Name: `gen_mounts_by_file`

- Type: function

- Input: file: str

- Output: Iterable of parsed mount entries

- Description: Yields the entries produced by the first parser that succeeds for the given file.

- Path: `lib/ansible/modules/mount_facts.py`

- Name: `get_mount_pattern`

- Type: function

- Input: stdout: str

- Output: re.Pattern or None

- Description: Returns the pattern matching the format of the mount binary output, Linux, BSD or AIX, or null when the output matches none of them.

- Path: `lib/ansible/modules/mount_facts.py`

- Name: `list_aix_filesystems_stanzas`

- Type: function

- Input: lines: list[str]

- Output: list[list[str]]

- Description: Groups AIX `/etc/filesystems` content into one stanza of lines per mount point.

- Path: `lib/ansible/modules/mount_facts.py`

- Name: `replace_octal_escapes`

- Type: function

- Input: value: str

- Output: str

- Description: Returns the value with three-digit octal escape sequences decoded to the characters they denote.

- Path: `lib/ansible/modules/mount_facts.py`

- Name: `handle_timeout`

- Type: function

- Input: module: AnsibleModule, default: any

- Output: callable

- Description: Decorator factory that runs the wrapped callable and, when it times out, fails the module, warns, or stays silent according to the expiry-behaviour parameter, returning `default` in the cases that do not fail.

- Path: `lib/ansible/modules/mount_facts.py`

- Name: `get_device_by_uuid`

- Type: function

- Input: module: AnsibleModule, filesystem UUID (str)

- Output: str or None

- Description: Returns the device reported for a filesystem UUID by the system's UUID lookup binary, or null when that binary is unavailable or the lookup fails.

- Path: `lib/ansible/modules/mount_facts.py`

- Name: `get_udevadm_device_uuid`

- Type: function

- Input: module: AnsibleModule, device name (str)

- Output: str or None

- Description: Returns the device's UUID from a `udevadm` property query, the fallback used when `lsblk` cannot report device paths.
</change_description>

<questions>
[F1] What are the exact parameter names of the module's options (source selection, mount binary, device filter, filesystem-type filter, duration limit, expiry behaviour, and inclusion of aggregate mounts), and what is the default value of each?

[D3] Which function exposes the module's argument specification? Give its exact name, file location, parameters and return type.

[F4] Which files does the `dynamic` source alias resolve to, and in what order?

[F5] What does the `all` source alias resolve to, in what order, and how are mounts from its different kinds of sources ordered in the output?

[F6] How must the module resolve and behave when the source-selection parameter is null?

[F8] What must happen when an entry of the source-selection parameter is an empty string, which function detects it, and what is the exact failure message?

[F9] What must the module emit when the resolved source list contains the same entry more than once? Give the exact text, how often it is emitted, and how the list is rendered in it.

[F11] When a file source is a symlink, under which path is it read and reported as its source, and what is its symlink target used for?

[F12] In what order are the available file-format parsers tried when parsing a file source, and which parser's result is used?

[F13] How must a column-based file parser treat a non-comment, non-blank line that has fewer fields than its format requires, and what is the intended effect on parser selection?

[F15] When an `/etc/fstab` line has a fifth and a sixth field, which additional keys does the parsed entry carry, and with what types?

[F16] What exact keys does the `/etc/vfstab` parser put in the dict it yields for each mount?

[F17] How must the pass-number field of a vfstab entry be converted, and what happens when it is not numeric?

[F19] What criterion decides that input is mnttab-formatted, and what must the mnttab parser do with input that does not meet it?

[F20] Once input has been accepted as mnttab, which of its lines are parsed, in particular lines whose timestamp column differs from the expected form?

[F22] In AIX `/etc/filesystems` content, what marks a line as a comment?

[F24] From which stanza attribute is the `fstype` of an AIX `/etc/filesystems` entry taken?

[F25] What value must an AIX `/etc/filesystems` entry use for its `device` or `fstype` when the stanza does not provide one?

[F26] From which stanza attributes is the `device` of an AIX `/etc/filesystems` entry derived, and how are they combined when all are present?

[F27] What exactly is recorded as the line of an AIX `/etc/filesystems` stanza entry: which lines are included, how are they joined, and how is whitespace treated?

[F28] What must happen when `/etc/filesystems` content is not AIX-style (for example a Linux list of filesystem type names): what does `list_aix_filesystems_stanzas` return and what entries are produced?

[F29] What must `gen_mounts_by_file` yield when the given file is missing or empty?

[F32] Where in the output order must entries from the mount-binary fallback appear relative to entries from file sources?

[F33] How must the module locate the mount binary, and what is the exact form of the failure message when it cannot be found?

[D5] Which module-level functions obtain the mount binary's output and a partition's UUID, and how must they be referenced by their callers so they can be replaced at runtime?

[D6] Through which helpers must file contents be read and mount sizes be gathered, give their exact names, and how must they be referenced so they can be swapped at runtime?

[F37] What is the exact failure message when the mount binary exits with a non-zero status?

[F40] What is the exact line format of Linux-style mount binary output that the parser reads, and which fields does it extract?

[F41] What is the exact line format of BSD-style mount binary output, and how is its parenthesised part split into `fstype` and `options` (including whitespace handling)? Give an example of the resulting values.

[F42] How must a BSD-style mount output line be parsed when its parenthesised group contains no comma: what is `fstype` and what happens to `options`?

[F43] How must the leading header lines of AIX-style mount binary output be handled?

[F44] Which keys does an AIX-style mount output line yield, and how are the date column and the remaining option text represented?

[F45] How must the node column of an AIX-style mount output line be used when it is non-empty?

[F47] What source value must entries collected from the mount binary report, and under which key of the result?

[F49] How must disk usage statistics be gathered and combined into each mount's result: for which mounts, through which helper, and under what condition is anything merged?

[F50] What is the exact rule for keeping or dropping a mount based on the device and filesystem-type filter parameters, including when either filter is null?

[F52] What is the structure of `mount_points`, and which entry wins when several mounts share the same mount point?

[F53] Under what condition must `aggregate_mounts` be empty?

[F54] Under what exact conditions must the module warn about ignoring repeated mounts, and what must the warning identify?

[F55] Which situations involving duplicate mount points must not produce the repeated-mounts warning?

[F59] What timeout value must be passed to each external command, how are zero or other non-positive values handled at that level (including the resulting message), and where are non-positive values rejected?

[F60] What validation must the module entry point apply to the duration-limit parameter, and what is the exact failure message?

[F61] What validation must the module entry point apply to the mount-binary parameter's type, and what is the exact failure message?

[F63] What is the exact message produced when mount-size gathering exceeds the duration limit, and how does that relate to the expiry-behaviour handling?

[F64] What must the module do when an operation exceeds the duration limit and the expiry-behaviour parameter selects warning?

[F67] How must an entry under `/dev/disk/by-uuid` be matched to the device whose UUID is being looked up, and how is the device name compared?

[F68] How must the `lsblk` and `udevadm` lookup steps locate their binaries, what happens when a binary is absent, how are `lsblk` lines without a UUID treated, and from which output line is the `udevadm` UUID read?

[F69] Which UUID-lookup helpers must be memoized, and what interface must their cache expose?

[D7] What is the exact name, signature, file location and return shape of the function that lists and filters mounts from all resolved sources, and what does each returned mount contain?

[D8] What is the exact name and signature of the function that iterates the resolved sources and yields every parsed mount, and what exactly does it yield?

[D9] What is the exact name, signature and return type of the parser for `/etc/fstab`-style lines?

[D10] What is the exact name, signature and return type of the parser for `/etc/vfstab`-style lines?

[D11] What is the exact name, signature and return type of the parser for `/etc/mnttab`-style lines, and how does it signal input that is not mnttab-shaped?

[D12] What is the exact name, signature and return type of the parser for AIX `/etc/filesystems` stanzas, and where do the stanza attributes go in its entries?

[D13] What is the exact name, signature and return type of the function that parses mount binary stdout into per-mount entries?

[D14] What is the exact name, signature and return value of the function that locates and runs the mount binary?

[D15] What is the exact name, signature and return type of the function that resolves a partition's UUID?

[D16] What is the exact name, signature and return type of the function that returns the device/UUID pairs reported by `lsblk`?

[D17] What is the exact name, signature and return type of the function that lists the UUID entries under `/dev/disk/by-uuid`?

[D19] What is the exact name and signature of the module's entry point function, and what responsibilities does it carry?

[D29] What is the name and kind of the type used for parsed AIX `/etc/filesystems` entries, and what are its exact fields and their types?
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

Give one entry for every question id: F1, D3, F4, F5, F6, F8, F9, F11, F12, F13, F15, F16, F17, F19, F20, F22, F24, F25, F26, F27, F28, F29, F32, F33, D5, D6, F37, F40, F41, F42, F43, F44, F45, F47, F49, F50, F52, F53, F54, F55, F59, F60, F61, F63, F64, F67, F68, F69, D7, D8, D9, D10, D11, D12, D13, D14, D15, D16, D17, D19, D29.
