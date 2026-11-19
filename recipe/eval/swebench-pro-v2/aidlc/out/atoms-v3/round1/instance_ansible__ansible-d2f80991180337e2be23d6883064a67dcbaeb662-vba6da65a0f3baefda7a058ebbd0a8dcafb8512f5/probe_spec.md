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
