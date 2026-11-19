# Title
The `:open` completion offers no suggestions for local filesystem paths

## Description
The `:open` command completes only web oriented categories. Nothing in its completion covers the local filesystem, so a user who wants to open a local page has to type the whole path or the whole `file://` URL by hand, with no suggestions while typing and no way to keep a set of frequently used paths within reach. Because no such category exists, a user also has no way to decide where filesystem suggestions would sit among the categories the completion already shows.

## Requirements
- The `completion.open_categories` setting must accept `filesystem` as one of its values.

- A `completion.favorite_paths` setting must exist and must hold a list of strings.

- When `filesystem` is present in `completion.open_categories`, the URL completion model must expose a category named exactly `Filesystem`, and when it is absent the model must not expose that category.

- The `completion.open_categories` configuration must accept the value `filesystem` within its `valid_values`.

- A `completion.favorite_paths` option must exist as a list of strings.

- The `:open` URL completion model must include a category named exactly `Filesystem` whenever `filesystem` is present in `completion.open_categories`, and must omit that category otherwise.

## New Interfaces
- Path: `qutebrowser/completion/models/filepathcategory.py`

- Name: `filepathcategory`

- Type: file

- Input: NA

- Output: NA

- Description: Module providing a completion category for filesystem paths for the ':open' completion model.

- Path: `qutebrowser/completion/models/filepathcategory.py`

- Name: `filepathcategory.FilePathCategory`

- Type: class

- Input: NA

- Output: NA

- Description: Completion category representing filesystem paths, extending QAbstractListModel.

- Input: N/A

- Output: N/A

- Output: None
