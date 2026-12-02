# Title: Scan results miss Package URL information in library output


## Description
Trivy scan results for filesystems and container images include a Package URL for each package under the package's `Identifier`. When these results are converted into Vuls scan output, that package URL is not carried into the library entries collected within `LibraryScanners`, so the `libraries.Libs` section of a Vuls report has no standardized identifier for a library and packages cannot be identified uniquely across ecosystems.

## Requirements
- When a Trivy JSON result is converted into a Vuls scan result, every library entry built from a package that reports a package URL in its `Identifier` must have its package URL set to that package URL string, unchanged.

- When a package in the Trivy result reports no package URL in its `Identifier`, the corresponding library entry must have an empty package URL and the conversion must still succeed.

- A library entry looked up through `LibraryScanners` must keep the package URL value it was collected with.

- The package URL must be extracted from the package URL reported under `Identifier` in Trivy JSON results.

- All library entries created during conversion must include the package URL.

- The `LibraryScanners` collection must contain `Library` objects with the populated package URL, ensuring consistency across scan outputs.
