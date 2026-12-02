You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Collection build does not support MANIFEST.in style directives


## Description
Building an Ansible collection selects its files only through the `build_ignore` patterns of `galaxy.yml`. A `manifest` block with MANIFEST.in style `directives` is not honored: user directives are not combined with the default inclusion and exclusion rules, a configuration that drops those defaults without listing any directive is not reported, and no error is raised when both `build_ignore` and `manifest` are configured or when the library that processes the directives is missing.

## Requirements
- `_build_files_manifest` must accept a fifth positional parameter, after `b_collection_path`, `namespace`, `name` and `ignore_patterns`, that holds the manifest configuration as a dict.

- When the manifest configuration is an empty dict, `_build_files_manifest` must select files exactly as it does without a manifest, honoring `ignore_patterns`, and must raise no error even when `ignore_patterns` is not empty.

- `ansible.galaxy.collection` must define a module-level boolean attribute `HAS_DISTLIB` that reports whether `distlib` can be imported; `distlib` is not installed in the provided environment.

- The `manifest` dict must support a `directives` list of `MANIFEST.in` style strings and an `omit_default_directives` boolean.

- When the `manifest` value is an empty dict, `_build_files_manifest` must raise no error even when `build_ignore` patterns are provided.

- When `manifest` is a truthy dict, `_build_files_manifest` must select files from its directives. When `manifest` is an empty dict or absent, `_build_files_manifest` must apply the legacy selection walk unchanged.

- `ansible.galaxy.collection` must define a module-level boolean attribute `HAS_DISTLIB` that is True when `distlib` is available and False otherwise. The distlib selection path must reference the `distlib.manifest.Manifest` class as the module-level attribute `ansible.galaxy.collection.Manifest`.

- `_build_files_manifest` must accept a fifth positional parameter after `b_collection_path`, `namespace`, `name`, and `ignore_patterns`. This parameter must be a dict holding the manifest configuration.

- When the fifth parameter is an empty dict, `_build_files_manifest` must apply the legacy `fnmatch` directory walk. This walk must honor `ignore_patterns`.

- distlib is intentionally not installed in the environment; do not install it.
</change_description>

<questions>
[F2] How must the legacy fnmatch directory walk in _build_files_manifest treat symbolic links, depending on where each link's target resolves relative to the collection directory?

[F3] What must _build_files_manifest do when ignore_patterns is not empty and the manifest configuration is a non-empty dict? Give the exact exception type and exact error message, and state whether distlib availability affects this behaviour.

[F4] In what order must _build_files_manifest run its validation checks: the build_ignore/manifest conflict check, the HAS_DISTLIB availability check and the omit_default_directives check?

[F5] What exact exception type and error message must _build_files_manifest raise when the manifest configuration is a non-empty dict, ignore_patterns is empty and HAS_DISTLIB is False?

[F6] How must _build_files_manifest resolve HAS_DISTLIB and the Manifest class when it takes the manifest path, so that replacing them on the module at runtime takes effect even though distlib is not installed? Which other distlib names, if any, may that path depend on?

[F7] What must _build_files_manifest do when the manifest configuration sets omit_default_directives to True and its directives list is empty? Give the exact exception type and the exact full error message.

[F8] When a manifest is configured and default directives are not omitted, which exact default directive strings must be combined with the user-supplied directives, and where must each one go relative to the supplied directives? Which directives are processed, and in what order, when the defaults are omitted?

[F9] How exactly must _build_files_manifest pass the directives to the Manifest instance? Specify the method name, the number of calls, the arguments of each call and the ordering.

[F10] In the manifest path, which method of the Manifest instance supplies the file list used to build the result entries? What form do the paths it returns have, and how must each entry's name be derived from them?

[F12] Which existing function builds a collection from galaxy.yml and calls _build_files_manifest? How must it behave when galaxy.yml has no manifest key, and what exactly must it pass as the fifth argument to _build_files_manifest, both when a manifest is configured and when it is not?

[D4] What new class must represent the manifest configuration block, and in which file must it be defined? Which attributes must its instances expose, and in which ways must it be constructible?

[F13] What are the default values of the attributes of the new manifest configuration class when it is constructed without arguments? How must an argument that is explicitly passed as None be handled?

[F14] What must happen, including the exact exception type if any, when the new manifest configuration class receives a keyword argument that is not one of its supported fields?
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

Give one entry for every question id: F2, F3, F4, F5, F6, F7, F8, F9, F10, F12, D4, F13, F14.
