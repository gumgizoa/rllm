## Missing Support for Trivy JSON Parsing in Vuls
**Current Behavior:**

Vuls lacks native integration with the Trivy vulnerability scanner output. When security teams run Trivy scans and generate vulnerability reports in JSON format, there is no built-in mechanism within Vuls to consume this data. Users must either manually transform Trivy JSON reports into Vuls-compatible formats, write custom scripts to bridge the gap between tools, or maintain separate vulnerability management workflows. This creates operational friction and prevents teams from leveraging Vuls' reporting capabilities on Trivy scan results.

**Expected Behavior:**

Provide a parser library, in a new Go package, that converts a Trivy vulnerability report (the JSON array of `Results` produced by Trivy) into a Vuls `models.ScanResult`.

For every result in the report, the parser walks the vulnerabilities list and converts each entry into Vuls structures: it records the package name and installed version, the fixed version (or marks the package as not-yet-fixed when no fixed version is given), the normalized severity, the title and description, and the reference links.

The parser distinguishes operating-system package results from language/library results based on the result's `Type`: OS package types populate the scan result's package list and scan-context fields, while non-OS types are treated as scanned libraries. Result types the parser does not recognize do not cause the conversion to fail. The conversion preserves the caller-supplied fields already present on the scan result (such as `JSONVersion` and `ServerUUID`).

**Impact:**

This integration enables vulnerability management workflows where teams can use Trivy for scanning and Vuls for centralized reporting and analysis, by turning Trivy JSON directly into the Vuls scan-result model.

## Requirements
- Introduce an exported parsing function in a new Go package that unmarshals the input bytes as a Trivy `Results` list; if the JSON cannot be unmarshalled it returns a nil result and the error.

- Provide an exported helper that reports whether a given Trivy result `Type` string is a supported operating-system family.

- The caller-supplied fields already present on the scan result (such as `JSONVersion` and `ServerUUID`) are preserved.

- Every result whose `Type` is not a supported OS family is handled through the library path, regardless of the specific ecosystem (language/library ecosystems such as `npm`, `composer`, `pipenv`, `bundler`, and `cargo` are examples, not an exhaustive recognized set); a Trivy result whose `Type` is neither a supported OS family nor such an ecosystem does not cause the conversion to fail.

- The new package at `contrib/trivy/parser` must be declared as `package parser`.

- Every vulnerability yields an affected-package entry regardless of the result `Type`, including library-ecosystem results (for example a cargo advisory with no fixed version yields an affected-package entry marked not-yet-fixed in addition to its library fixed-in entry).

## New Interfaces
- Path: contrib/trivy/parser (package source file)
- Name: IsTrivySupportedOS
- Type: function
- Input: family string (a Trivy result type / operating-system family name)
- Output: bool (true if the family is a Trivy-supported OS)
- Description: Reports whether the given Trivy result type string corresponds to a supported operating-system family.
