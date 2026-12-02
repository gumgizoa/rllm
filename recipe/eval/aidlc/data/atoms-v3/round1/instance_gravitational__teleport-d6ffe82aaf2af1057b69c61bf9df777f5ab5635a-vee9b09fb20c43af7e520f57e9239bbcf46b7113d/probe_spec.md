# Title
Expression parsing and trait interpolation logic is too limited for nested transformations

## Description:
Role template expressions currently support only limited transformation handling, which makes expressions involving nested address local-part extraction and regular-expression replacement calls unreliable. Constant expressions, such as quoted string literals passed directly to transformation functions, are also not consistently supported. This prevents administrators from using more complex role templates that combine multiple transformations or compute values without requiring trait lookup.

## Requirements
- Inside the address local-part and regexp replacement transformations, the value being transformed must be accepted when it comes from a variable, from a double-quoted string literal, or from the result of another supported transformation.
- The match-pattern constructor must also accept `regexp.match` or `regexp.not_match` taking a single double-quoted string literal, optionally wrapped in fixed surrounding text.
- A pattern built by that constructor must report a match only when the candidate carries the configured surrounding text and the enclosed portion satisfies the chosen match or negated-match check.
- Applying traits to a role's templated logins must resolve values composed of nested transformations and of constant transformation expressions, producing the computed results even when no trait is consulted.
- Code elsewhere in the parse utilities package that still constructs the expression nodes and containers under the previous field names must be updated to construct them under the new field names, so the package builds cleanly and no build error is expected at any such place.
- Every caller elsewhere in the repository must be updated to the new signatures, and the packages holding those callers must still build.
- The parse utilities package must not declare package-scope identifiers named `stringLit`, `variable`, `emailLocal`, `regexpReplace`, `regexpMatch` or `regexpNotMatch`; those names must stay free for other declarations in the package.

## New Interfaces
- Path: `ast.go` in the parse utilities package
- Name: `ast.go`
- Type: file
- Input: NA
- Output: NA
- Description: New public source file holding the expression node types used by role template parsing, covering string literals, namespaced variables, address local-part extraction, regexp replacement, `regexp.match` and `regexp.not_match`, each exposing its string representation, the kind of value it evaluates to, and its evaluation behavior.

- Path: `ast.go`
- Name: `String` of the string-literal node
- Type: method
- Input: NA
- Output: `string`
- Description: Returns the quoted string representation of the literal expression.

- Path: `ast.go`
- Name: `Kind` of the string-literal node
- Type: method
- Input: NA
- Output: `reflect.Kind`
- Description: Reports that the expression evaluates to a string value.

- Path: `ast.go`
- Name: `Evaluate` of the string-literal node
- Type: method
- Input: `ctx: EvaluateContext`
- Output: `any, error`
- Description: Evaluates the literal expression and returns its value as a single-element string list.

- Path: `ast.go`
- Name: `String` of the variable node
- Type: method
- Input: NA
- Output: `string`
- Description: Returns the variable in canonical dotted form.

- Path: `ast.go`
- Name: `Kind` of the variable node
- Type: method
- Input: NA
- Output: `reflect.Kind`
- Description: Reports that the variable expression evaluates to a string value.

- Path: `ast.go`
- Name: `Evaluate` of the variable node
- Type: method
- Input: `ctx: EvaluateContext`
- Output: `any, error`
- Description: Resolves the variable through the evaluation context and returns its string values.

- Path: `ast.go`
- Name: `String` of the address local-part node
- Type: method
- Input: NA
- Output: `string`
- Description: Returns its function call representation.

- Path: `ast.go`
- Name: `Kind` of the address local-part node
- Type: method
- Input: NA
- Output: `reflect.Kind`
- Description: Reports that the expression evaluates to a string value.

- Path: `ast.go`
- Name: `Evaluate` of the address local-part node
- Type: method
- Input: `ctx: EvaluateContext`
- Output: `any, error`
- Description: Evaluates the inner expression and extracts the local part from each resulting address.

- Path: `ast.go`
- Name: `String` of the regexp replacement node
- Type: method
- Input: NA
- Output: `string`
- Description: Returns its function call representation with input, pattern, and substitution.

- Path: `ast.go`
- Name: `Kind` of the regexp replacement node
- Type: method
- Input: NA
- Output: `reflect.Kind`
- Description: Reports that the expression evaluates to a string value.

- Path: `ast.go`
- Name: `Evaluate` of the regexp replacement node
- Type: method
- Input: `ctx: EvaluateContext`
- Output: `any, error`
- Description: Evaluates the inner input expression and applies the configured regexp substitution to each matching string.

- Path: `ast.go`
- Name: `String` of the `regexp.match` node
- Type: method
- Input: NA
- Output: `string`
- Description: Returns the `regexp.match(...)` function call representation.

- Path: `ast.go`
- Name: `Kind` of the `regexp.match` node
- Type: method
- Input: NA
- Output: `reflect.Kind`
- Description: Reports that the expression evaluates to a boolean value.

- Path: `ast.go`
- Name: `Evaluate` of the `regexp.match` node
- Type: method
- Input: `ctx: EvaluateContext`
- Output: `any, error`
- Description: Evaluates whether `ctx.MatcherInput` matches the configured regexp.

- Path: `ast.go`
- Name: `String` of the `regexp.not_match` node
- Type: method
- Input: NA
- Output: `string`
- Description: Returns the `regexp.not_match(...)` function call representation.

- Path: `ast.go`
- Name: `Kind` of the `regexp.not_match` node
- Type: method
- Input: NA
- Output: `reflect.Kind`
- Description: Reports that the expression evaluates to a boolean value.

- Path: `ast.go`
- Name: `Evaluate` of the `regexp.not_match` node
- Type: method
- Input: `ctx: EvaluateContext`
- Output: `any, error`
- Description: Evaluates whether `ctx.MatcherInput` does not match the configured regexp.
