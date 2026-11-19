You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: Collection operations repeatedly fetch the same metadata


### Description
Currently, installing or downloading collections can repeatedly retrieve the same server metadata while resolving available releases and dependencies, causing unnecessary network work and making collection operations slower than needed.
</change_description>

<questions>
[R2] What user-facing controls should collection install and download offer for dealing with previously cached server responses?

[D1] What are the exact parameter names on the GalaxyAPI initializer that correspond to the cache-related options of collection install/download, and which option maps to which parameter?

[F1] What are the default values of each cache-related parameter on the GalaxyAPI initializer?

[F2] Under which construction conditions should the GalaxyAPI initializer's cache lifecycle effects (creating, clearing, loading the cache) be applied?

[F3] From where, and at what point in time, should the GalaxyAPI initializer determine the directory used for the response cache?

[D2] What is the exact file name of the on-disk response cache store, in which directory is it located, and how is it scoped across different Galaxy servers?

[F4] When the GalaxyAPI is constructed with the default cache settings, what is its in-memory cache state (which attribute holds it and what value does it have), and what may or may not happen to the on-disk cache store?

[F5] When caching is enabled and the cache directory and/or the cache store file do not yet exist, how must each be created: with what exact permission modes and what initial file content?

[F6] When caching is enabled and the cache store file already exists, what rule decides whether its content is valid, and what exactly happens to its content and its permissions in the valid case and in the invalid case?

[F7] How should GalaxyAPI construction handle a cache store file with unsafe permissions: which exact permission condition triggers this handling, what exact warning text is emitted (including how the path appears), what happens to the file's content and permissions, and what is the resulting in-memory cache state?

[F8] How exactly does the clear-cache option behave during GalaxyAPI construction: when is the existing store handled relative to other cache actions, how does it interact with the skip-cache setting, and what is the resulting state of the store in each combination?

[D3] What new helper function should derive a cache identifier from a server URL: what is its exact name, full signature with types, and in which module file is it defined?

[F9] What exact string format does the URL-to-cache-identifier function produce: which URL components are included, how are they joined, and how must edge cases in those components be handled?

[F10] What exact serialization call and formatting must be used when writing the cache store file, and what exact bytes does a freshly created or reset store contain?

[F11] Through which exact display call, and with what arguments, must the unsafe-permissions cache warning be emitted, how many times may the warning method be called during construction, and what restrictions apply to other cache diagnostics?

[D4] What is the exact name of the configuration setting that defines the cache directory, and where in the configuration system must it be registered?

[F12] What default-value requirement applies to the cache directory configuration setting, and which exact GalaxyAPI construction call must succeed with no galaxy context and no explicit cache configuration?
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

Give one entry for every question id: R2, D1, F1, F2, F3, D2, F4, F5, F6, F7, F8, D3, F9, F10, F11, D4, F12.
