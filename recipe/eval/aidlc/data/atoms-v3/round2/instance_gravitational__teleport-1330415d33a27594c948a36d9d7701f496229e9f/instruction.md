You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Matcher expressions are not supported in `lib/utils/parse`


## Description
The `lib/utils/parse` package parses expression templates that interpolate variables and apply transformations, but it offers no way to ask whether an input string satisfies a configured criterion. A caller that needs to check a value against a plain literal, a wildcard pattern, a raw regular expression, or a regexp-based template has no parsing entry point for that check, so every call site has to build the comparison by hand.

The existing variable parser shows the same gap from the other side. An expression whose template is a regexp matcher call is accepted as a valid variable expression rather than rejected, so a matcher written where a variable is expected is parsed as though it named a trait.

## Requirements
- When a matcher expression is a plain string that contains no template brackets, parsing it must produce a matcher that compares against the whole input, so that the matcher reports a match only for an input equal to that string.

- When a matcher expression contains the glob wildcard `*`, parsing it must produce a matcher that compares against the whole input and treats `*` as a wildcard, using the glob-to-regular-expression conversion the repository already applies to wildcard patterns elsewhere.

- When a matcher expression is already written as a full raw regular expression, beginning with `^` and ending with `$`, parsing it must compile that expression as it stands, without escaping it as a literal and without adding further anchoring.

- When a matcher expression uses template brackets that do not form a complete `{{...}}` expression, parsing it must return a `trace.BadParameter` error.

- Parsing must support the matcher template `{{regexp.match("<pattern>")}}`, whose `<pattern>` is compiled as a raw regular expression, with no `^` or `$` anchoring added, and matched against the relevant portion of the input.

- Parsing must support the matcher template `{{regexp.not_match("<pattern>")}}`, which must produce, for the same `<pattern>`, the inverse result of the matcher that `{{regexp.match("<pattern>")}}` produces.

- When static text surrounds a `{{...}}` matcher template, parsing it must produce a matcher that requires that text as an exact prefix and suffix of the input and applies the inner matcher to the substring that remains once the prefix and suffix are removed.

- A matcher expression must not interpolate variables or apply transformations: a template holding a variable, a variable part, or a transformation call must return a `trace.BadParameter` error.

- A matcher template that calls a function in the `regexp` namespace other than `match` or `not_match` must return a `trace.BadParameter` error.

- A matcher template that calls a function in a namespace other than `regexp` must return a `trace.BadParameter` error.

- A `<pattern>` given to `regexp.match` or `regexp.not_match` that is not a valid regular expression must return a `trace.BadParameter` error.

- `Variable` must return a `trace.BadParameter` error for an input whose template is a matcher function call, instead of accepting it as a valid variable expression.

- An unexported regexp-backed matcher type named `regexpMatcher` must be available in the package, holding exactly one field named `re` of type `*regexp.Regexp`, and its `Match` method must report whether `re` matches the input.

- An unexported negating matcher type named `notMatcher` must be available in the package, wrapping a single inner `Matcher` in a field named `m`, and its `Match` method must return the inverse of the wrapped matcher's result.

- An unexported prefix/suffix matcher type named `prefixSuffixMatcher` must be available in the package, with exactly the fields `prefix` (string), `suffix` (string) and `m` (a `Matcher`).

- The `Match` method of `regexpMatcher`, `notMatcher` and `prefixSuffixMatcher` must each be declared on a value receiver, so that a value literal of any of those three types satisfies `Matcher` directly and can be assigned to a field of type `Matcher`.

- Add support for parsing matcher expressions that evaluate whether an input string matches a configured criterion.

- `Matcher` must be a public interface declaring a single method `Match(in string) bool` that reports whether the given input satisfies the matcher.

- Matcher parsing must support plain string literals, wildcard patterns, raw regular expressions, and templated regexp matcher calls.

- Plain string inputs must be matched against the full input by anchoring. For example, parsing `foo` must produce a matcher whose underlying regular expression is anchored as `^foo$`.

- Wildcard inputs must support `*` as a glob wildcard and match the full input. For example, parsing `foo*` must produce a matcher whose underlying regular expression is `^foo(.*)$`.

- Non-template literal and wildcard inputs must be converted to full-string regular expressions anchored with `^` at the start and `$` at the end using glob-to-regexp conversion, such that wildcard `*` maps to a regexp wildcard (for example, `foo*` becomes `^foo(.*)$`) and plain literals are anchored verbatim (for example, `foo` becomes `^foo$`).

- Inputs that are already full raw regular expressions, such as values beginning with `^` and ending with `$`, must be compiled and used as regular expressions without being escaped as literals (for example, `^foo.*$` must compile to exactly `^foo.*$`).

- Inputs using malformed template brackets, such as a missing `{{` or missing `}}`, must return a `trace.BadParameter` error.

- Matcher templates must support `{{regexp.match("<pattern>")}}`, where `<pattern>` is compiled as a raw regular expression and matched against the relevant portion of the input.

- Matcher templates must support `{{regexp.not_match("<pattern>")}}`, where `<pattern>` is compiled as a raw regular expression and the match result is inverted.

- Templated `{{regexp.match("<pattern>")}}` and `{{regexp.not_match("<pattern>")}}` patterns must compile the inner `<pattern>` as a raw regular expression without adding extra `^` or `$` anchoring.

- Matcher templates may include static text before or after the `{{...}}` expression. The static prefix and suffix must be checked against the input before applying the inner matcher to the remaining substring (for example, `foo-{{regexp.match("bar")}}-baz` must require the prefix `foo-` and suffix `-baz` and apply the inner regexp matcher to the middle).

- Matcher expressions must reject variables, variable parts, and transformations. Expressions such as `{{external.email}}` or `{{email.local(external.email)}}` must return a `trace.BadParameter` error.

- `Variable(variable string)` must reject inputs containing matcher function calls such as `{{regexp.match(".*")}}` instead of treating them as valid variable expressions. The returned error must be a `trace.BadParameter`.

- Function calls in matcher expressions must be limited to the supported regexp matcher functions `regexp.match` and `regexp.not_match`. Unknown regexp functions, such as `regexp.surprise(...)`, must return a `trace.BadParameter` error.

- Function calls using unsupported namespaces, such as `surprise.match(...)`, must return a `trace.BadParameter` error.

- Invalid regular expressions passed to `regexp.match` or `regexp.not_match` must return a `trace.BadParameter` error.

- Implement the matcher behavior using an unexported regexp-backed matcher type named `regexpMatcher` with exactly one field named `re` of type `*regexp.Regexp`; its `Match` method must report whether `re` matches the input. The `Match(in string) bool` method on `regexpMatcher` must be defined on a value receiver (i.e. `func (m regexpMatcher) Match(in string) bool`), so that a `regexpMatcher{...}` value literal directly implements the `Matcher` interface and can be assigned to fields of type `Matcher`.

- Implement negation using an unexported matcher type named `notMatcher` that wraps a single inner `Matcher` in a field named `m`; its `Match` method must return the inverse of the wrapped matcher's result. The `Match(in string) bool` method on `notMatcher` must be defined on a value receiver, so that a `notMatcher{...}` value literal directly implements the `Matcher` interface.

- Implement prefix/suffix handling using an unexported matcher type named `prefixSuffixMatcher` with exactly the fields `prefix` (string), `suffix` (string), and `m` (a `Matcher`); its `Match` method must require the input to start with `prefix` and end with `suffix`, then apply `m` to the substring in between. The `Match(in string) bool` method on `prefixSuffixMatcher` must be defined on a value receiver, so that a `prefixSuffixMatcher{...}` value literal directly implements the `Matcher` interface.

## New Interfaces
- Path: `lib/utils/parse/parse.go`

- Name: `Matcher`

- Type: interface

- Input: NA

- Output: NA

- Description: Public interface declaring a single method `Match(in string) bool` that reports whether the given input string satisfies the matcher's criterion.
</change_description>

<questions>
[D2] What is the exact name, signature and file location of the new public function in lib/utils/parse that parses a matcher expression, and what type does it return?

[D7] When the new matcher-parsing function handles a plain literal, a wildcard pattern or a raw regular expression, what concrete Go form (type and value-vs-pointer construction) of regexpMatcher must it build and return?

[D8] For templated regexp match and negated-match expressions, what concrete matcher type and form (value or pointer) does the parsing function return? How are its fields populated? What exact form does the inner matcher held in its field take in the non-negated case and in the negated case, including how notMatcher wraps the regexp matcher?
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

Give one entry for every question id: D2, D7, D8.
