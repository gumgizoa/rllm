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
