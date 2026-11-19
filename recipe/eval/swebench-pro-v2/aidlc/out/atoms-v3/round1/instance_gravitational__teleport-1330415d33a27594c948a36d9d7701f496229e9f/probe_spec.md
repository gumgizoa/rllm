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
