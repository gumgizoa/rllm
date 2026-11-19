You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: matcher expressions are not supported in `lib/utils/parse`


## Description
The `lib/utils/parse` package parses expression templates that interpolate variables and apply transformations, but it offers no way to ask whether an input string satisfies a configured criterion. A caller that needs to check a value against a plain literal, a wildcard pattern, a raw regular expression, or a regexp-based template has no parsing entry point for that check, so every call site has to build the comparison by hand.

## Requirements
- Parsing a negated regexp matcher template must produce, for the same `<pattern>`, the inverse result of the matcher that the corresponding non-negated regexp matcher template produces.

- When static text surrounds a `{{...}}` matcher template, parsing it must produce a matcher that requires that text as an exact prefix and suffix of the input and applies the inner matcher to the substring that remains once the prefix and suffix are removed.

- An unexported regexp-backed matcher type named `regexpMatcher` must be available in the package, holding exactly one field named `re` of type `*regexp.Regexp`, and its `Match` method must report whether `re` matches the input.

- An unexported negating matcher type named `notMatcher` must be available in the package, wrapping a single inner matcher in a field named `m`, and its `Match` method must return the inverse of the wrapped matcher's result.

- Add support for parsing matcher expressions that evaluate whether an input string matches a configured criterion.

- A matcher template may include static text before or after the `{{...}}` expression. The static prefix and suffix must be checked against the input before applying the inner matcher to the remaining substring (for example, `foo-{{regexp.match("bar")}}-baz` must require the prefix `foo-` and suffix `-baz` and apply the inner regexp matcher to the middle).

- Implement the matcher behavior using an unexported regexp-backed matcher type named `regexpMatcher` with exactly one field named `re` of type `*regexp.Regexp`; its `Match` method must report whether `re` matches the input.

- Implement negation using an unexported matcher type named `notMatcher` that wraps a single inner matcher in a field named `m`; its `Match` method must return the inverse of the wrapped matcher's result.
</change_description>

<questions>
[D2] What is the exact name, signature and file location of the new public function in lib/utils/parse that parses a matcher expression, and what type does it return?

[D6] For the Match methods on regexpMatcher, notMatcher and the matcher type that checks a static prefix and suffix, what is the exact method signature, and what receiver kind (value or pointer) must each be declared with so that the types satisfy the matcher interface?

[D7] When the new matcher-parsing function handles a plain literal, a wildcard pattern or a raw regular expression, what concrete Go form (type and value-vs-pointer construction) of regexpMatcher must it build and return?

[D8] For templated regexp match and negated-match expressions, what concrete matcher type and form (value or pointer) does the parsing function return? How are its fields populated? What exact form does the inner matcher held in its field take in the non-negated case and in the negated case, including how notMatcher wraps the regexp matcher?

[F1] How must a plain string matcher expression with no template brackets be matched against the input, and what exact regular expression is produced from it (for example, from the input `foo`)?

[F2] How must a matcher expression containing the glob wildcard `*` be converted and matched? Which conversion should be used, and what exact regular expression results (for example, from `foo*`)?

[F3] How must a matcher expression that is already a full raw regular expression be recognized, and how exactly is it compiled? Is any escaping or extra anchoring applied?

[F4] What must the matcher-parsing function do when the template brackets in the input do not form a complete template expression, and exactly which error type should it return?

[F5] In templated regexp match and negated-match expressions, how is the inner pattern compiled? What transformations or anchoring, if any, are applied to it before it is matched against the input?

[F8] How must the matcher-parsing function handle a template that contains a variable, a variable part, or a transformation call, and exactly which error type should it return?

[F9] Which functions are permitted in matcher-expression templates? What must happen when another function in the regexp namespace is called, and which error type applies?

[F10] What must the matcher-parsing function do when a template calls a function in a namespace other than regexp, and which error type should it return?

[F11] What must happen when the pattern passed to the regexp match or negated-match function is not a valid regular expression, and which error type should be returned?

[F12] Does this change affect the package's existing variable-expression parsing function, and if so how? What is that function's name and signature, how must it treat an input whose template is a matcher function call, and which error type should it return?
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

Give one entry for every question id: D2, D6, D7, D8, F1, F2, F3, F4, F5, F8, F9, F10, F11, F12.
