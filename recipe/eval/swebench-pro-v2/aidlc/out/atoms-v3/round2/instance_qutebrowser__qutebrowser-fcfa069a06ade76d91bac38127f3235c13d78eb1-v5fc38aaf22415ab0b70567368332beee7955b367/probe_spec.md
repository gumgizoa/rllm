## Add a packed user-version value object for SQLite.

### Description.

SQLite stores its schema version in `PRAGMA user_version` as a single 32-bit integer. qutebrowser needs to treat that integer as two separate components — a high and a low version component — so that compatible (low) schema changes can be distinguished from incompatible (high) ones. To support this, a small value object is needed that can pack such a component pair into the single integer used by `PRAGMA user_version` and unpack it back again.

### Expected behavior.

A public value object must be able to:
1. Hold a high and a low integer component.
2. Parse a 32-bit `PRAGMA user_version` integer into its high (high 16 bits) and low (low 16 bits) components.
3. Pack a component pair back into the single integer form, validating that each component fits in its allotted bits.
4. Compare two instances for equality based on their component pair.

## Requirements

- The constructor must accept any pair of integers and store them on the corresponding component attributes without performing range validation or raising any exception.
- Two instances must compare equal when, and only when, their component pairs are equal.
- The parsing constructor must split an integer into the high component (bits 31–16, i.e. the input shifted right by 16) and the low component (bits 15–0, i.e. the input masked to its low 16 bits), and return the corresponding value object.
- `to_int()` must return the high component shifted left by 16, OR-ed with the low component.
- The two conversions must round-trip: for any valid packed integer, parsing it and then calling `to_int()` returns the same integer; and for any valid component pair, packing it with `to_int()` and parsing the result yields an equal value object. For example, `0x0008_0001` corresponds to a high component of 8 and a low component of 1.

## New Interfaces

- Name: `to_int`
- Type: method
- Input: self
- Output: int
- Description: Returns the packed integer (the high component shifted left by 16, OR-ed with the low component).
