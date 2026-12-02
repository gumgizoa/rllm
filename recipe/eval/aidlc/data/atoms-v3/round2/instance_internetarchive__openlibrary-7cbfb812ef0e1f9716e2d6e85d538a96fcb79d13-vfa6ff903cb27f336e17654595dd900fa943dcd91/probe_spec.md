# Observation ordering helper, catalog accessor, label lookup, and persistence are missing

## Summary

The module `openlibrary/core/observations.py` must expose a value-name ordering helper, an accessor for the observation types with their value names, a lookup from a type id and a value id to their labels, and the storage and retrieval of a patron's observations for a work.

## Component Name

`openlibrary/core/observations.py`

## Steps to Reproduce

1. Read the observation types and their value names from the catalog accessor.

2. Resolve a type id and a value id to their label and value name.

3. Persist a patron's submitted observations for a work and read them back.

4. Order value names from a display-order list of value ids and a value list that is only partially aligned with it.

## Current Behavior

The module does not expose the value-name ordering helper, `get_observations`, or the `Observations` lookup and persistence methods.

## Expected Behavior

The module must expose the observation catalog with each type's value names in order, resolve a stored type id and value id back to their catalog label and value name, and keep each patron's stored observations for a work equal to their latest submission. The value-name ordering must remain well-defined when the display-order list and the value list are not fully aligned.

## Requirements

- The module `openlibrary/core/observations.py` must expose a value-name ordering helper that takes a display-order list of value ids and a value list. It must return the name of each value whose id appears in the display-order list, arranged in the order given by the display-order list. An id in the display-order list with no matching entry in the value list must be absorbed, and an entry in the value list whose id is absent from the display-order list must be excluded.

- `get_observations()` must return a dictionary holding an `observations` key whose value is a non-empty list. Each entry must be a dictionary exposing the keys `label`, `description`, `multi_choice`, and `values`, where `values` is a list of value-name strings.

- The `Observations` lookup must resolve an observation type id and a value id to their observation type label and value name.

- The `Observations` persistence method must store the patron's observations for the work so that the patron's stored set for that work equals the submitted set, leaving other works and other patrons unchanged: a submitted value that is not stored must be inserted, a stored value that is absent from the submission must be removed, and a value present in both must remain without duplication.

- The `Observations` retrieval method must return the patron's stored observations for the work.

## New Interfaces

- Path: `openlibrary/core/observations.py`
- Name: `get_observations`
- Type: function
- Input: none
- Output: a dictionary holding an `observations` key whose value is a list of dictionaries, each exposing the keys `label`, `description`, `multi_choice`, and `values`, where `values` is a list of value-name strings
- Description: returns the observation types with their value names

- Path: `openlibrary/core/observations.py`
- Name: `Observations`
- Type: class
- Input: none
- Output: none
- Description: groups the observation lookup and persistence classmethods
