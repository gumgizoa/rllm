## Add a packed two-component user-version value object for SQLite.

### Description.

SQLite stores its schema version in `PRAGMA user_version` as a single 32-bit integer. qutebrowser needs to treat that integer as two separate components — one for incompatible schema changes and one for compatible schema changes — so that compatible schema changes can be distinguished from incompatible ones. To support this, a small value object is needed that can pack such a component pair into the single integer used by `PRAGMA user_version` and unpack it back again.

### Expected behavior.

A public value object must be able to:
1. Hold two integer components (a high, incompatible-change component and a low, compatible-change component).
2. Parse a 32-bit `PRAGMA user_version` integer into its high component (high 16 bits) and low component (low 16 bits).
3. Pack the component pair back into the single integer form, with validation.
4. Compare two instances for equality based on their component pair.

## Requirements

- The value object's constructor must accept any pair of integers and store them on the corresponding attributes without performing range validation or raising any exception.
- Two instances must compare equal when, and only when, their component pairs are equal.
- The parsing operation must split an integer into the high component (bits 31–16, i.e. the value shifted right by 16) and the low component (bits 15–0, i.e. the value masked to its low 16 bits), and return the corresponding value object.
- The packing operation must return the integer formed by shifting the high component left by 16 bits and OR-ing in the low component.
- The two conversions must round-trip: for any valid integer, parsing it and packing the result again yields the original integer; and for any valid component pair, packing it and parsing the result again yields an equal value object. For example, `0x0008_0001` corresponds to a high component of 8 and a low component of 1.
