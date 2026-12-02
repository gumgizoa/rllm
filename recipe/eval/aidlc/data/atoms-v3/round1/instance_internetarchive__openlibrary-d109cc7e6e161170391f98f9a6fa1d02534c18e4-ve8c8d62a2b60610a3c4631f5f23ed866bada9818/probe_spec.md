## Title: Construct list `Seed` objects from JSON seed representations and align the seed-reference type name

## Description:
In Open Library, a list is made up of "seeds". A seed can be a plain string or a reference to a `Thing` such as a work, edition, or author. The `Seed` class in the list model wraps each of these so that consuming code can ask for the seed's `key`, its `value`, and its `type`.

Today the only way to build a `Seed` is to pass an already-resolved value (a string or a `Thing`) straight into its constructor. Callers that receive a seed as a JSON-friendly reference dictionary have no first-class way to turn that dictionary into a `Seed`; they must resolve it themselves before constructing one. There is also a naming inconsistency: the current name of the `TypedDict` used to describe a JSON reference to a `Thing` does not clearly communicate that it is a reference to a `Thing`.

## Expected Behavior:
- A `Seed` can be constructed directly from a JSON seed representation.

## Steps To Reproduce:
1. Build a list object.
2. Try to turn a JSON seed reference dictionary into a `Seed`.
3. Observe that there is no constructor that accepts the JSON reference form, and that the reference `TypedDict` is not named in a way that communicates it references a `Thing`.
