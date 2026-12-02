You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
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
</change_description>

<questions>
[R2] What is the exact name of the constructor that parses a role template expression into an expression container? Which kinds of template contents must it accept, and which transformation functions are included? To what depth must transformations nested inside one another be supported?

[F2] In the regexp replacement transformation, what form must the pattern argument and the replacement argument take to be accepted?

[F3] Which malformed or unsupported template expressions must the expression constructor reject? What exact error type must it return in each of those cases?

[F4] When an expression names a variable, how must interpolation resolve it against the supplied traits? How many results must it produce, and how must fixed text surrounding the template be handled?

[F5] How must the expression constructor represent an input that contains no template brackets at all? Specifically, what namespace (exact constant name) and what variable name must it use, and what must interpolating such an expression yield?

[D1] What is the exact name and full Go signature of the method on the expression container that interpolates traits? Give the parameters with their order and types, and the return types.

[F6] During interpolation, how and when must the variable-validation function be applied to variable references, and with what arguments? What must happen when it rejects a reference?

[F7] What must interpolation do, both in its result values and its error, when a referenced variable has no entry in the supplied traits?

[F8] What exactly must the address local-part transformation do with each value it receives? How must it behave, including the exact error type, when a value is not a parseable address?

[F9] How must the regexp replacement transformation treat input values that do not match its pattern, compared with values that do? What does a mixed input set interpolate to?

[D2] What is the exact name of the match-pattern constructor, and what exact return type must it have?

[R3] Apart from the regexp.match / regexp.not_match function forms, what other kinds of input must the match-pattern constructor accept as a direct match?

[F10] Which inputs must the match-pattern constructor reject? What exact error type must it return for them?

[D8] What is the exact name of the public struct returned by the match-pattern constructor, and in which file is it declared? What does it combine, and what are the exact names of its fields?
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

Give one entry for every question id: R2, F2, F3, F4, F5, D1, F6, F7, F8, F9, D2, R3, F10, D8.
