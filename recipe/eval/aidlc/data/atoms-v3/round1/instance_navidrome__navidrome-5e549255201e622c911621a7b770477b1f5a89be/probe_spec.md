### Title: Albums need multi-genre support

#### Current Behavior

- Each album carries a single `Genre` string. Albums that truly span multiple genres can't be represented accurately, and downstream queries and counts (e.g., genre album counts) miss valid albums.

#### Expected Behavior

- An album can hold multiple genres exposed through a `Genres` collection on `model.Album` and persisted through an album-genre relation table.

#### Additional Context

- The album-genre relation is many-to-many.
- The legacy single `Genre` string on `model.Album` remains for backward compatibility but is no longer the only representation of an album's genres.

## Requirements
- `model.Album` exposes a `Genres` field of type `model.Genres` (a slice of `model.Genre`) persisted via an album-genre relation table. The legacy `Genre` string field remains on `model.Album` for backward compatibility but is no longer the single source of truth.

## New Interfaces
No new interfaces are introduced
