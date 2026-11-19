You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title
External links need a consistent, reusable link primitive

## Description
External links across the Element Web interface are constructed ad hoc: each call site writes a raw `<a>` tag, repeats the `target` and `rel` attributes needed to open the link safely in a new tab, and embeds its own icon markup. There is no single reusable component that renders an external hyperlink with consistent new-tab behavior, consistent security and privacy attributes, and a consistent decorative external-link icon, so the behavior of external links cannot be guaranteed to match from one place to another.

## Requirements
- When a custom class name is supplied to the component, the rendered anchor's `class` attribute must list the base class first, followed by the supplied class name, so the supplied class is appended to the base class rather than replacing it.

- When `target` and/or `rel` are supplied as props, the supplied values must replace the defaults on the rendered anchor.

- The rendered anchor must contain the component's children followed by a decorative external-link icon placed after the children.

- A new component must be introduced to render external hyperlinks. It must accept a custom class name that is appended to the component's base class rather than replacing it (the rendered anchor's `class` attribute lists the base class first, e.g. followed by `myCustomClass`).

- External links must open in a new browser tab by default; when `target` and/or `rel` are supplied as props they override these defaults.

- The component must render its children inside the anchor followed by a decorative external-link icon placed after the children.
</change_description>

<questions>
[R2] Besides the custom class name and the target/rel overrides, which other props does the new external-link component accept, and what does it do with them on the rendered anchor?

[D1] What is the exact name of the new external-link component, in which file does it live, how is it exported, and what is its exact props type, prop name for the custom class, and return type?

[D2] What is the exact base CSS class name applied to the anchor rendered by the external-link component?

[D3] What HTML element is used for the decorative external-link icon, and what exact CSS class does it carry?

[F2] What exact default values does the rendered anchor get for the `target` attribute and for the `rel` attribute when these props are not supplied?

[F4] What is the exact markup of the decorative icon element: may it have content, and which attributes (including any accessibility attributes) may or may not it carry?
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

Give one entry for every question id: R2, D1, D2, D3, F2, F4.
