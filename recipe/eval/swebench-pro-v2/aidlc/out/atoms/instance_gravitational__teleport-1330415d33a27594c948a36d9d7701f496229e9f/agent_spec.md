# Title: Matcher expressions are not supported in `lib/utils/parse`


## Description
The `lib/utils/parse` package parses expression templates that interpolate variables and apply transformations, but it offers no way to ask whether an input string satisfies a configured criterion. A caller that needs to check a value against a plain literal, a wildcard pattern, a raw regular expression, or a regexp-based template has no parsing entry point for that check, so every call site has to build the comparison by hand.

The existing variable parser shows the same gap from the other side. An expression whose template is a regexp matcher call is accepted as a valid variable expression rather than rejected, so a matcher written where a variable is expected is parsed as though it named a trait.

## Requirements
- When a matcher expression contains the glob wildcard `*`, parsing it must produce a matcher that compares against the whole input and treats `*` as a wildcard, using the glob-to-regular-expression conversion the repository already applies to wildcard patterns elsewhere.

- When a matcher expression is already written as a full raw regular expression, beginning with `^` and ending with `$`, parsing it must compile that expression as it stands, without escaping it as a literal and without adding further anchoring.

- When a matcher expression uses template brackets that do not form a complete `{{...}}` expression, parsing it must return a `trace.BadParameter` error.

- The negating regexp matcher template must produce, for the same `<pattern>`, the inverse result of the matcher that the corresponding regexp match template produces.

- When static text surrounds a `{{...}}` matcher template, parsing it must produce a matcher that requires that text as an exact prefix and suffix of the input and applies the inner matcher to the substring that remains once the prefix and suffix are removed.

- A matcher template that calls a function in a namespace other than `regexp` must return a `trace.BadParameter` error.

- `Variable` must return a `trace.BadParameter` error for an input whose template is a matcher function call, instead of accepting it as a valid variable expression.

- An unexported regexp-backed matcher type named `regexpMatcher` must be available in the package, holding exactly one field named `re` of type `*regexp.Regexp`, and its `Match` method must report whether `re` matches the input.

- An unexported negating matcher type named `notMatcher` must be available in the package, wrapping a single inner `Matcher` in a field named `m`, and its `Match` method must return the inverse of the wrapped matcher's result.

- An unexported prefix/suffix matcher type named `prefixSuffixMatcher` must be available in the package, with exactly the fields `prefix` (string), `suffix` (string) and `m` (a `Matcher`).

- Parsing a literal, wildcard or raw-regular-expression matcher expression must yield a `*regexpMatcher` pointer, and never a `regexpMatcher` value.

- Add support for parsing matcher expressions that evaluate whether an input string matches a configured criterion.

- Add a public function `Match(value string) (Matcher, error)` that parses matcher expressions, where `Matcher` is a public interface declaring a single method `Match(in string) bool` that reports whether the given input satisfies the matcher.

- Wildcard inputs must support `*` as a glob wildcard and match the full input. For example, parsing `foo*` must produce a matcher whose underlying regular expression is `^foo(.*)$`.

- Non-template wildcard inputs must be converted to full-string regular expressions anchored with `^` at the start and `$` at the end using glob-to-regexp conversion, such that wildcard `*` maps to a regexp wildcard (for example, `foo*` becomes `^foo(.*)$`).

- Inputs that are already full raw regular expressions, such as values beginning with `^` and ending with `$`, must be compiled and used as regular expressions without being escaped as literals (for example, `^foo.*$` must compile to exactly `^foo.*$`).

- Inputs using malformed template brackets, such as a missing `{{` or missing `}}`, must return a `trace.BadParameter` error.

- Matcher templates may include static text before or after the `{{...}}` expression. The static prefix and suffix must be checked against the input before applying the inner matcher to the remaining substring (for example, a template with the static text `foo-` before and `-baz` after the regexp matcher call must require the prefix `foo-` and suffix `-baz` and apply the inner regexp matcher to the middle).

- `Variable(variable string)` must reject inputs containing matcher function calls instead of treating them as valid variable expressions. The returned error must be a `trace.BadParameter`.

- Function calls using unsupported namespaces, such as `surprise.match(...)`, must return a `trace.BadParameter` error.

- Implement the matcher behavior using an unexported regexp-backed matcher type named `regexpMatcher` with exactly one field named `re` of type `*regexp.Regexp`; its `Match` method must report whether `re` matches the input. Construction of literal, wildcard, and raw-regexp matchers must always produce a `*regexpMatcher` pointer via `&regexpMatcher{re: ...}` — never a `regexpMatcher` value literal. `Match(value string)` must return a `*regexpMatcher` for literal, wildcard, and raw-regexp inputs.

- Implement negation using an unexported matcher type named `notMatcher` that wraps a single inner `Matcher` in a field named `m`; its `Match` method must return the inverse of the wrapped matcher's result.

- Implement prefix/suffix handling using an unexported matcher type named `prefixSuffixMatcher` with exactly the fields `prefix` (string), `suffix` (string), and `m` (a `Matcher`); its `Match` method must require the input to start with `prefix` and end with `suffix`, then apply `m` to the substring in between.

## New Interfaces
- Path: `lib/utils/parse/parse.go`

- Name: `Matcher`

- Type: interface

- Input: NA

- Output: NA

- Description: Public interface declaring a single method `Match(in string) bool` that reports whether the given input string satisfies the matcher's criterion.

- Path: `lib/utils/parse/parse.go`

- Name: `Match`

- Type: function

- Input: `value: string`

- Output: `Matcher, error`

- Description: Parses a matcher expression written as a plain literal, a wildcard pattern, a raw regular expression, or a templated regexp matcher call, and returns a value implementing `Matcher`. Returns a `trace.BadParameter` error for incomplete template brackets and for an unsupported namespace.

- Type: struct

- Input: (none)

- Output: (none)

- Input: value: string

- Output: Matcher, error

- Description: Parses a matcher expression from a literal string, wildcard pattern, raw regular expression, or templated regexp matcher call and returns a value implementing `Matcher`, returning a `trace.BadParameter` error for malformed template syntax or unsupported namespaces.
