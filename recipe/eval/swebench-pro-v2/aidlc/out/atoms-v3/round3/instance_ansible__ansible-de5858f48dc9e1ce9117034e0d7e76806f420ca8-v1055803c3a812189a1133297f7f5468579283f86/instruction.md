You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: Collection operations repeatedly fetch the same metadata


### Description
Currently, installing or downloading collections can repeatedly retrieve the same server metadata while resolving available versions and dependencies, causing unnecessary network work and making collection operations slower than needed.

## Requirements
- Collection install and download should offer a way to skip using any existing cached server responses, and a separate way to discard existing cached responses before execution continues; these map to options on the `GalaxyAPI` initializer, the skip-cache option defaulting to `True` and the clear-cache option defaulting to `False`, whose cache lifecycle effects should apply on every construction, including when no galaxy context is supplied.

- The cache location should be taken from the configured `GALAXY_CACHE_DIR` value read at the moment the initializer runs, so an overridden default is honored rather than a value captured once at import time.

- With the default skip-cache setting (`True`), a freshly built `GalaxyAPI` should hold no in memory cache (its `_cache` attribute should be `None`) and should not create, read, or alter the cache store under `GALAXY_CACHE_DIR`.

- When the skip-cache option is `False`, the directory named by `GALAXY_CACHE_DIR` should be created with mode `0o700` when missing before any cache access, and when the cache store does not yet exist it should be created as a JSON object containing only a version field set to `1`, with mode `0o600`.

- When the clear-cache option is `True`, any existing cache store should be removed before any other cache action, regardless of the skip-cache option; afterward, with the skip-cache option `False` it should be recreated as a JSON object containing only a version field set to `1`, with mode `0o600`, and with the skip-cache option `True` it should remain absent.

- The cache store must be written with `json.dumps` default formatting, so a freshly created or reset store contains exactly the bytes `{"version": 1}` (no indent, no trailing newline).

- The world-writable warning must be emitted exactly once via `display.warning(msg)` with the message as the sole positional argument.

- During construction, the `warning` method of `Display` must be called exactly once, and only for the world-writable case; no other cache diagnostic may go through that method.

- `GALAXY_CACHE_DIR` must be a registered configuration setting present in the base configuration definitions (`C.config._base_defs`) with a usable default directory path, so that `GalaxyAPI(None, "test", "https://galaxy.ansible.com/api/")` can be constructed with no galaxy context and no explicit cache configuration.
</change_description>

<questions>
[D1] What are the exact parameter names on the GalaxyAPI initializer that correspond to the cache-related options of collection install/download, and which option maps to which parameter?

[D2] What is the exact file name of the on-disk response cache store, in which directory is it located, and how is it scoped across different Galaxy servers?

[F6] When caching is enabled and the cache store file already exists, what rule decides whether its content is valid, and what exactly happens to its content and its permissions in the valid case and in the invalid case?

[F7] How should GalaxyAPI construction handle a cache store file with unsafe permissions: which exact permission condition triggers this handling, what exact warning text is emitted (including how the path appears), what happens to the file's content and permissions, and what is the resulting in-memory cache state?

[D3] What new helper function should derive a cache identifier from a server URL: what is its exact name, full signature with types, and in which module file is it defined?

[F9] What exact string format does the URL-to-cache-identifier function produce: which URL components are included, how are they joined, and how must edge cases in those components be handled?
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

Give one entry for every question id: D1, D2, F6, F7, D3, F9.
