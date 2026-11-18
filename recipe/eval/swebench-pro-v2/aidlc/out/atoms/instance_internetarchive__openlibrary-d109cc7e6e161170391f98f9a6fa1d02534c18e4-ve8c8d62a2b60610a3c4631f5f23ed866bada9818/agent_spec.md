## Title: Construct list `Seed` objects from JSON seed representations and align the seed-reference type name

## Description:
In Open Library, a list is made up of "seeds". A seed can be a plain string or a reference to a `Thing` such as a work, edition, or author. The `Seed` class in the list model wraps each of these so that consuming code can ask for the seed's `key`, its `value`, and its `type`.

Today the only way to build a `Seed` is to pass an already-resolved value (a string or a `Thing`) straight into its constructor. Callers that receive a seed as a JSON-friendly reference dictionary (for example `{"key": "/works/OL1W"}`) have no first-class way to turn that dictionary into a `Seed`; they must resolve it themselves before constructing one. There is also a naming inconsistency: the name of the `TypedDict` used to describe a JSON reference to a `Thing` does not clearly communicate that it is a reference to a `Thing`.

## Expected Behavior:
- A `Seed` can be constructed directly from a JSON seed representation via a new JSON-based constructor. Given a list and a JSON thing reference dictionary such as `{"key": "/works/OL1W"}`, it returns a `Seed` whose `_list` is the supplied list and whose `key` equals the dictionary's `"key"` value. A `Seed` built this way is a reference to a `Thing`, so it does not expose a `type` attribute.
- The `Seed` constructor accepts the owning `List` object as its first argument.

## Steps To Reproduce:
1. Build a `List` object.
2. Try to turn a JSON seed reference dictionary like `{"key": "/works/OL1W"}` into a `Seed`.
3. Observe that there is no constructor that accepts the JSON reference form, and that the name of the reference `TypedDict` does not communicate that it references a `Thing`.

## Requirements
- When the new JSON-based `Seed` constructor is given the owning `List` and a JSON thing reference dictionary (a mapping containing a `key`), the returned `Seed` must reference that thing: its `key` must equal the dictionary's `key` value, its `_list` must be the supplied list, and the seed must not expose a `type` attribute.

- The `Seed` constructor must accept the owning `List` object as its first argument and the seed value as its second argument. The supplied list must be retained and accessible as the seed's `_list`.
