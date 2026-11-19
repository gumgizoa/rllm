# Title: Import validation should accept strong-identifier records, and placeholder publisher values should be normalized away

## Description

Some records imported via promise items arrive incomplete, often missing publish date, author, or publisher, even though they may carry a strong identifier such as an ISBN-10, ISBN-13, or LCCN. The import validator currently accepts only fully complete records, so otherwise-acceptable records that have the basic required data plus a strong identifier are rejected. Separately, placeholder publisher data inserted only to satisfy validation can leak through into stored records.

## Actual Behavior

Validation rejects a record unless it is fully complete. A record that has the basic required data and a valid ISBN/LCCN but is otherwise sparse fails validation. A placeholder publisher value left in the record after import preparation is treated as real data downstream.

## Expected Behavior

Import validation should accept a record that is either complete or that has the basic required data and at least one strong identifier (ISBN-10, ISBN-13, or LCCN). Normalization should strip the placeholder publisher value so downstream logic evaluates actual emptiness rather than the placeholder.

## Requirements
- The import validator's `validate` method should return successfully when the given record satisfies the strong-identifier model, which requires the record's basic required data and at least one strong identifier among `isbn_10`, `isbn_13`, or `lccn` supplied as a non-empty list of non-empty strings.

- A record that provides more than one strong identifier (for example both `isbn_13` and `isbn_10`, or both `isbn_13` and `lccn`) should still validate successfully under the strong-identifier model.

- A record that is not complete and whose only candidate strong identifier is empty (e.g. an `isbn_13` list containing only an empty string) should be rejected.

- A strong identifier supplied as a list containing only an empty string must not count as a valid strong identifier; it must be treated as absent for the purpose of the strong-identifier model.

- The import normalization routine should remove a placeholder publisher value so that downstream logic evaluates the field as empty rather than as a placeholder, while leaving any present, non-placeholder author and publish-date values unchanged.

## New Interfaces
- Path: `openlibrary/plugins/importapi/import_validator.py`
- Name: `import_validator.CompleteBookPlus`
- Type: class
- Input: fields of types NonEmptyStr, NonEmptyList[NonEmptyStr], NonEmptyList[Author], NonEmptyList[NonEmptyStr], NonEmptyStr
- Output: CompleteBookPlus instance
- Description: Pydantic model for a complete book.

- Path: `openlibrary/plugins/importapi/import_validator.py`
- Name: `import_validator.StrongIdentifierBookPlus`
- Type: class
- Input: the basic required fields (NonEmptyStr, NonEmptyList[NonEmptyStr]), isbn_10: NonEmptyList[NonEmptyStr] | None, isbn_13: NonEmptyList[NonEmptyStr] | None, lccn: NonEmptyList[NonEmptyStr] | None
- Output: StrongIdentifierBookPlus instance
- Description: Pydantic model for a book identified by its basic required data and at least one strong identifier (ISBN-10, ISBN-13, or LCCN).

- Path: `openlibrary/plugins/importapi/import_validator.py`
- Name: `StrongIdentifierBookPlus.at_least_one_valid_strong_identifier`
- Type: method
- Input: self
- Output: self
- Description: Model validator.
