## Title: Export files lack namespace and version metadata; import does not validate them

### Description

Exported configuration files previously lacked metadata such as the namespace or version format. This absence could lead to unintended imports into the wrong environment, particularly when working with multiple namespaces. Without validation, files might be imported incorrectly, introducing silent configuration conflicts.

## Requirements
- The type `ImportOpt` must be defined in `internal/ext/importer.go` as `func(*Importer)`.

- An option must be provided that, when applied to an importer, sets the CLI-provided namespace used during import.

- An option must be provided that, when applied to an importer, makes the importer create the target namespace when it does not already exist.

- The exporter must write the document version and the current namespace into the exported YAML document, and the importer must be able to read them back.

## New Interfaces
- Path: `internal/ext/importer.go`
- Name: `ext.ImportOpt`
- Type: function
- Input: (none)
- Output: (none)
- Description: A functional-option type defined as `func(*Importer)` used to configure an `Importer`.
