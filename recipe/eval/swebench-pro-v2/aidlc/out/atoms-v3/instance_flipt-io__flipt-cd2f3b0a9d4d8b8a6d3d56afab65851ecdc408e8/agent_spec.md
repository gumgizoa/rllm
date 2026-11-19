# Title: Support list operators `isoneof` and `isnotoneof` for evaluating constraints on strings and numbers


## Description
The Flipt constraint evaluator only compares a context value against a single constraint value, using equality, prefix, suffix or presence operators. There is no operator that checks whether a value belongs to a set of values, so users who need that have to create several duplicate constraints, which is tedious and error-prone. String and number constraints cannot carry a list of values expressed as a JSON array, and creating or updating a constraint does not check that such a list is valid JSON of the correct element type or that it stays within a maximum number of items.

## Requirements
- When a string constraint uses the `isoneof` operator, the evaluation must report a match if the context value is equal to one of the strings in the constraint's JSON array value, and no match otherwise.

- When a string constraint uses the `isnotoneof` operator, the evaluation must report a match if the context value is not equal to any string in the constraint's JSON array value, and no match if it is equal to one of them.

- When the value of a string `isoneof` constraint is not valid JSON or contains non-string elements, the evaluation must report no match without returning an error.

- When a number constraint uses the `isoneof` operator, the evaluation must report a match if the numeric context value is present in the constraint's JSON array of numbers, and no match otherwise.

- When the value of a number `isoneof` or `isnotoneof` constraint cannot be parsed as a JSON array of numbers, the evaluation must return an error instead of reporting no match.

- `isoneof` and `isnotoneof` must be accepted as valid constraint operators for both the string and the number comparison types.

- Every error returned by the array-value validation helper must be a validation error.

- When a create or update constraint request with operator `isoneof` or `isnotoneof` and the string comparison type has a value that is not a valid JSON array of strings, validation must fail with a validation error.

- When a create or update constraint request with operator `isoneof` or `isnotoneof` and the number comparison type has a value that is not a valid JSON array of numbers, validation must fail with a validation error.

- When a create or update constraint request with operator `isoneof` or `isnotoneof` has a JSON array value exceeding the maximum number of items, validation must fail with a validation error.

- String `isoneof` must match when the input value appears in the JSON array of strings. String `isnotoneof` must match when the input does NOT appear in the array. If the constraint value for a string `isoneof` is invalid JSON or contains non-string elements, the operator must report no match without raising an error.

- Number `isoneof` must match when the numeric input appears in the provided JSON array of numbers, and must not match otherwise.

- `isoneof` and `isnotoneof` must be included in the set of valid operators, classified under both string and number operator categories.

- The array-value validation helper must verify that values for `isoneof` and `isnotoneof` constraints are valid JSON arrays of the expected element type (strings for a string comparison type, numbers for a number comparison type) and must reject arrays exceeding the maximum number of items. On invalid JSON or elements of the wrong type it must return a validation error. On arrays exceeding the maximum it must return a validation error. Both the create-constraint and update-constraint request validators must call this helper whenever the operator is `isoneof` or `isnotoneof` and propagate its error unchanged.

- When the constraint value for a number `isoneof` or `isnotoneof` cannot be parsed as a JSON array of numbers, the evaluation must return an error rather than silently reporting no match (unlike string constraints, which report no match without error).
