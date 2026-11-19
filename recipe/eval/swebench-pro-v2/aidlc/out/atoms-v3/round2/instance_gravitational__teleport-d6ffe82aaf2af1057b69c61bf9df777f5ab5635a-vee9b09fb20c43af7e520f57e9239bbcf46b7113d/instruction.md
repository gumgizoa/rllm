You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title
Expression parsing and trait interpolation logic is too limited for nested transformations

## Description:
Role template expressions currently support only limited transformation handling, which makes expressions involving nested `email.local` and `regexp.replace` calls unreliable. Constant expressions, such as quoted string literals passed directly to transformation functions, are also not consistently supported. This prevents administrators from using more complex role templates that combine multiple transformations or compute values without requiring trait lookup.

## Requirements
- `NewExpression` must accept a role template that names a variable, holds a single literal value, or applies transformation functions such as `email.local` and `regexp.replace`, including transformations nested inside one another to any depth.
- Inside `email.local` and `regexp.replace`, the value being transformed must be accepted when it comes from a variable, from a double-quoted string literal, or from the result of another supported transformation.
- The match and replacement portions of `regexp.replace` must be accepted only as double-quoted string literals.
- When an expression names a variable, interpolating it must resolve that variable to the values held under its name in the supplied traits, must produce one result per stored value, and must carry across any fixed text surrounding the template.
- When an expression carries no template brackets at all, `NewExpression` must represent the whole text as a variable whose namespace is `LiteralNamespace` and whose name is that text, and interpolating it must yield that text itself, without any trait lookup.
- Interpolation must apply a variable-validation function to each variable reference, by its namespace, before the reference is resolved, and must fail when the validation rejects the reference.
- When a referenced variable has no entry in the supplied traits, interpolation must fail and must yield no values.
- An `email.local` transformation must reduce each address it receives to its local portion, and must fail with an error when handed a value that is not a parseable address.
- A `regexp.replace` transformation must leave out inputs that do not match its pattern and must rewrite the rest, so a mixed input set interpolates only to the rewritten matches.
- `NewMatcher` must return a pointer to the new match expression type, and must accept a plain string, a glob-style pattern, or a raw regular expression as a direct match.
- `NewMatcher` must also accept `regexp.match` or `regexp.not_match` taking a single double-quoted string literal, optionally wrapped in fixed surrounding text.
- `NewMatcher` must reject, with an error, a variable reference, an expression that yields a value instead of a match decision, a nested or unknown function, and an unparseable regular expression.
- A value built by `NewMatcher` must report a match only when the candidate carries the configured surrounding text and the enclosed portion satisfies the chosen match or negated-match check.
- Applying traits to a role's templated logins must resolve values composed of nested transformations and of constant transformation expressions, producing the computed results even when no trait is consulted.
- The `lib/utils/parse` package must export an `Expr` interface, and the pointer types `*StringLitExpr`, `*VarExpr`, `*EmailLocalExpr`, `*RegexpReplaceExpr`, `*RegexpMatchExpr` and `*RegexpNotMatchExpr` must each implement it, so a pointer to a node, and not the node value, is what is held wherever an `Expr` is expected.
- The AST node types must be constructible through named struct-literal syntax under the following lowercase field names, each holding the value that node needs at construction time: `StringLitExpr` with a `value` field; `VarExpr` with `namespace` and `name` fields; `EmailLocalExpr` with an `email` field of the interface type above; `RegexpReplaceExpr` with `source` (of the interface type above), `re` (a compiled regular expression) and `replacement` fields; `RegexpMatchExpr` with an `re` field; and `RegexpNotMatchExpr` with an `re` field.
- The `Expression` container must carry fields named `prefix`, `expr` and `suffix`, holding respectively any fixed text preceding the template, the parsed inner node, and any fixed text following it.
- Code elsewhere in the `lib/utils/parse` package that still constructs these values under the previous field names must be updated to construct them under the new field names given above, so the package builds cleanly and no build error is expected at any such place.
- Every caller elsewhere in the repository must be updated to the new signatures, and the packages holding those callers must still build.
- The `lib/utils/parse` package must not declare package-scope identifiers named `stringLit`, `variable`, `emailLocal`, `regexpReplace`, `regexpMatch` or `regexpNotMatch`; those names must stay free for other declarations in the package.

## New Interfaces
- Path: `lib/utils/parse/ast.go`
- Name: `ast.go`
- Type: file
- Input: NA
- Output: NA
- Description: New public source file holding the expression node types used by role template parsing, covering string literals, namespaced variables, `email.local`, `regexp.replace`, `regexp.match` and `regexp.not_match`, each exposing its string representation, the kind of value it evaluates to, and its evaluation behavior.

- Path: `lib/utils/parse/ast.go`
- Name: `StringLitExpr`
- Type: struct
- Input: NA
- Output: NA
- Description: Public AST node representing a double-quoted string literal supplied as an argument to a transformation.

- Path: `lib/utils/parse/ast.go`
- Name: `StringLitExpr.String`
- Type: method
- Input: NA
- Output: `string`
- Description: Returns the quoted string representation of the literal expression.

- Path: `lib/utils/parse/ast.go`
- Name: `StringLitExpr.Kind`
- Type: method
- Input: NA
- Output: `reflect.Kind`
- Description: Reports that the expression evaluates to a string value.

- Path: `lib/utils/parse/ast.go`
- Name: `StringLitExpr.Evaluate`
- Type: method
- Input: `ctx: EvaluateContext`
- Output: `any, error`
- Description: Evaluates the literal expression and returns its value as a single-element string list.

- Path: `lib/utils/parse/ast.go`
- Name: `VarExpr`
- Type: struct
- Input: NA
- Output: NA
- Description: Public AST node representing a namespaced variable expression.

- Path: `lib/utils/parse/ast.go`
- Name: `VarExpr.String`
- Type: method
- Input: NA
- Output: `string`
- Description: Returns the variable in canonical `namespace.name` form.

- Path: `lib/utils/parse/ast.go`
- Name: `VarExpr.Kind`
- Type: method
- Input: NA
- Output: `reflect.Kind`
- Description: Reports that the variable expression evaluates to a string value.

- Path: `lib/utils/parse/ast.go`
- Name: `VarExpr.Evaluate`
- Type: method
- Input: `ctx: EvaluateContext`
- Output: `any, error`
- Description: Resolves the variable through the evaluation context and returns its string values.

- Path: `lib/utils/parse/ast.go`
- Name: `EmailLocalExpr`
- Type: struct
- Input: NA
- Output: NA
- Description: Public AST node representing an `email.local` transformation applied to an inner expression.

- Path: `lib/utils/parse/ast.go`
- Name: `EmailLocalExpr.String`
- Type: method
- Input: NA
- Output: `string`
- Description: Returns the `email.local(...)` function call representation.

- Path: `lib/utils/parse/ast.go`
- Name: `EmailLocalExpr.Kind`
- Type: method
- Input: NA
- Output: `reflect.Kind`
- Description: Reports that the expression evaluates to a string value.

- Path: `lib/utils/parse/ast.go`
- Name: `EmailLocalExpr.Evaluate`
- Type: method
- Input: `ctx: EvaluateContext`
- Output: `any, error`
- Description: Evaluates the inner expression and extracts the local part from each resulting email address.

- Path: `lib/utils/parse/ast.go`
- Name: `RegexpReplaceExpr`
- Type: struct
- Input: NA
- Output: NA
- Description: Public AST node representing a `regexp.replace` transformation over an inner expression.

- Path: `lib/utils/parse/ast.go`
- Name: `RegexpReplaceExpr.String`
- Type: method
- Input: NA
- Output: `string`
- Description: Returns the `regexp.replace(...)` function call representation with source, pattern, and replacement.

- Path: `lib/utils/parse/ast.go`
- Name: `RegexpReplaceExpr.Kind`
- Type: method
- Input: NA
- Output: `reflect.Kind`
- Description: Reports that the expression evaluates to a string value.

- Path: `lib/utils/parse/ast.go`
- Name: `RegexpReplaceExpr.Evaluate`
- Type: method
- Input: `ctx: EvaluateContext`
- Output: `any, error`
- Description: Evaluates the source expression and applies the configured regexp replacement to each matching string.

- Path: `lib/utils/parse/ast.go`
- Name: `RegexpMatchExpr`
- Type: struct
- Input: NA
- Output: NA
- Description: Public AST node representing a boolean `regexp.match` expression.

- Path: `lib/utils/parse/ast.go`
- Name: `RegexpMatchExpr.String`
- Type: method
- Input: NA
- Output: `string`
- Description: Returns the `regexp.match(...)` function call representation.

- Path: `lib/utils/parse/ast.go`
- Name: `RegexpMatchExpr.Kind`
- Type: method
- Input: NA
- Output: `reflect.Kind`
- Description: Reports that the expression evaluates to a boolean value.

- Path: `lib/utils/parse/ast.go`
- Name: `RegexpMatchExpr.Evaluate`
- Type: method
- Input: `ctx: EvaluateContext`
- Output: `any, error`
- Description: Evaluates whether `ctx.MatcherInput` matches the configured regexp.

- Path: `lib/utils/parse/ast.go`
- Name: `RegexpNotMatchExpr`
- Type: struct
- Input: NA
- Output: NA
- Description: Public AST node representing a boolean `regexp.not_match` expression.

- Path: `lib/utils/parse/ast.go`
- Name: `RegexpNotMatchExpr.String`
- Type: method
- Input: NA
- Output: `string`
- Description: Returns the `regexp.not_match(...)` function call representation.

- Path: `lib/utils/parse/ast.go`
- Name: `RegexpNotMatchExpr.Kind`
- Type: method
- Input: NA
- Output: `reflect.Kind`
- Description: Reports that the expression evaluates to a boolean value.

- Path: `lib/utils/parse/ast.go`
- Name: `RegexpNotMatchExpr.Evaluate`
- Type: method
- Input: `ctx: EvaluateContext`
- Output: `any, error`
- Description: Evaluates whether `ctx.MatcherInput` does not match the configured regexp.

- Name: `Match`
- Type: method
- Input: `in: string`
- Output: `bool`
- Description: Method on the match expression type returned by `NewMatcher`; returns true only when the input satisfies the configured prefix, suffix, and internal boolean match expression.
</change_description>

<questions>
[F3] Which malformed or unsupported template expressions must the expression constructor reject? What exact error type must it return in each of those cases?

[D1] What is the exact name and full Go signature of the method on the expression container that interpolates traits? Give the parameters with their order and types, and the return types.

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

Give one entry for every question id: F3, D1, D8.
