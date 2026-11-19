You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Missing Support for Trivy JSON Parsing in Vuls
**Current Behavior:**

Vuls lacks native integration with the Trivy vulnerability scanner output. When security teams run Trivy scans and generate vulnerability reports in JSON format, there is no built-in mechanism within Vuls to consume this data. Users must either manually transform Trivy JSON reports into Vuls-compatible formats, write custom scripts to bridge the gap between tools, or maintain separate vulnerability management workflows. This creates operational friction and prevents teams from leveraging Vuls' reporting capabilities on Trivy scan results.

**Expected Behavior:**

Provide a parser library, in a new Go package, that converts a Trivy vulnerability report (the JSON array of `Results` produced by Trivy) into a Vuls `models.ScanResult`.

For every result in the report, the parser walks the `Vulnerabilities` list and converts each entry into Vuls structures: it records the package name and installed version, the fixed version (or marks the package as not-yet-fixed when no fixed version is given), the normalized severity, the title and description, and the de-duplicated reference links. Each finding is keyed by its vulnerability identifier (e.g. the CVE id or a native advisory id) so that multiple affected packages sharing the same identifier are merged into a single finding.

The parser distinguishes operating-system package results from language/library results based on the result's `Type`: OS package types (such as Alpine, Debian, Ubuntu, CentOS, RHEL, Fedora, Amazon Linux, Oracle Linux, Photon OS, SUSE/openSUSE/SLES, Windows) populate the scan result's package list and scan-context fields, while non-OS types are treated as scanned libraries. Result types the parser does not recognize do not cause the conversion to fail. The conversion preserves the caller-supplied fields already present on the scan result (such as `JSONVersion` and `ServerUUID`) and produces stably-ordered, reproducible output.

**Impact:**

This integration enables vulnerability management workflows where teams can use Trivy for scanning and Vuls for centralized reporting and analysis, by turning Trivy JSON directly into the Vuls scan-result model.

## Requirements
- The parser unmarshals the report as a Trivy `Results` list; if the JSON cannot be unmarshalled it returns a nil result and the error.

- For each `Vulnerabilities[]` entry, create (or reuse, if the identifier was already seen) a `models.VulnInfo` keyed by the vulnerability identifier (`VulnerabilityID`) in `ScannedCves` and set its `CveID` to that identifier; multiple affected packages sharing the same identifier are merged into the single `VulnInfo` for that identifier.

- Each created `VulnInfo` carries exactly one `models.Confidence` whose `Score` equals `100` and whose `DetectionMethod` equals the string `"TrivyMatch"`.

- Store the per-vulnerability content in `VulnInfo.CveContents` under the map key `"trivy"`, populating `Title` from the Trivy `Title`, `Summary` from the Trivy `Description`, and `Cvss3Severity` from the Trivy `Severity` (the severity string is carried through as provided, e.g. CRITICAL/HIGH/MEDIUM/LOW/UNKNOWN).

- Convert the vulnerability's `References` into `models.References`, where each entry has `Source` set to the string `"trivy"` and `Link` set to the original reference URL, and sort the references for each vulnerability in ascending order by `Link`.

- Provide an exported helper that reports whether a given Trivy result `Type` string is a supported operating-system family; the recognized families are the Alpine, Debian, Ubuntu, CentOS, RHEL, Fedora, Amazon Linux, Oracle Linux, Photon OS, SUSE/openSUSE (including Leap and Tumbleweed), SLES, and Windows identifiers exposed by the Trivy/fanal OS analyzer package.

- When a result's `Type` is a supported OS family, add the package to the scan result's `Packages` map keyed by package name (as `models.Package` with its name and `Version` from the Trivy package name/`InstalledVersion`), and set the scan result's `Family` to the result `Type`, `ServerName` to the result `Target`, `ScannedBy` and `ScannedVia` to the string `"trivy"`, and `Optional` to a map containing the key `"trivy-target"` whose value is the result `Target`.

- When a result's `Type` is not a supported OS family, treat the finding as a library result: append a `models.LibraryFixedIn` to the `VulnInfo`'s `LibraryFixedIns` with `Key` set to the result `Type`, its name set to the Trivy package name, and its fixed version set to the Trivy fixed version, and accumulate the library (name and installed version) under a `models.LibraryScanner` keyed by the result `Target`.

- After processing all results, deduplicate each library scanner's libraries by name+version, sort each scanner's libraries ascending by name, sort the resulting `LibraryScanners` ascending by `Path` (the `Target`), and assign the collected `ScannedCves`, `Packages`, and `LibraryScanners` onto the returned scan result; the caller-supplied fields already present on the scan result (such as `JSONVersion` and `ServerUUID`) are preserved.

- Every result whose `Type` is not a supported OS family is handled through the library path described above, regardless of the specific ecosystem (language/library ecosystems such as `npm`, `composer`, `pipenv`, `bundler`, and `cargo` are examples, not an exhaustive recognized set); a Trivy result whose `Type` is neither a supported OS family nor such an ecosystem does not cause the conversion to fail.

- The new package at `contrib/trivy/parser` must be declared as `package parser`.

- Populate only the fields listed above and nothing else: `models.Package.Version` is the raw `InstalledVersion` and `Release` stays empty; each `CveContent` carries only `Title`, `Summary`, `Cvss3Severity`, and `References` (leave `Type`, `CveID`, and all other fields unset); `Optional` holds only the `"trivy-target"` key; do not set `Platform`, `Container`, `ReportedAt`, `Errors`, or any other `ScanResult` field not named in these requirements.

- Every vulnerability yields an affected-package fix-status entry on its `VulnInfo` regardless of the result `Type`, including library-ecosystem results (for example a cargo advisory with no fixed version yields such an entry marked as not-yet-fixed in addition to its `LibraryFixedIns` entry).

## New Interfaces
- Name: IsTrivySupportedOS
- Type: function
- Input: family string (a Trivy result type / operating-system family name)
- Output: bool (true if the family is a Trivy-supported OS)
- Description: Reports whether the given Trivy result type string corresponds to a supported operating-system family.
</change_description>

<questions>
[D1] What is the exact name, file path, and full Go signature (parameter names and types, return types) of the exported parsing function in the new parser package, and how does it relate to a caller-supplied destination scan result (does it populate and return it)?
</questions>

How to work:
- Investigate the repository: read the code around the change, existing similar features, naming and
  error conventions, configuration and registration patterns, documentation and existing tests. You may
  run read-only commands (search, list, print, git log, language tooling that does not write files).
- Do NOT implement the change and do NOT create, modify or delete any file in the repository. Scratch
  files may go only under /tmp/atom_probe/.
- There is no network access and the tests that will grade the change are not available.
- Answer from what the repository and the description show, as an engineer new to this project would.
  Do not rely on any memory you may have of this project's later versions or of this particular change
  (for example how the upstream project eventually implemented it). If an answer comes from such memory
  rather than from evidence in the repository, give it but set its basis to "recall".
- For every question give your best concrete answer, the exact form you would implement (exact names,
  signatures, file paths, messages, values, rules), even when you are not sure. Then say what it is based
  on and how confident you are.

When you are done, write /tmp/atom_probe/answers.json with the file editor tool, in exactly this
structure. Check that the file exists and parses as JSON (in a separate step), and only then finish:

{
  "answers": [
    {
      "question_id": "<id of the question>",
      "answer": "<your concrete answer>",
      "basis": "existing_code | visible_spec | convention | language_default | guess | recall",
      "evidence": "<files, lines or reasoning that support the answer>",
      "confidence": <number from 0 to 1>
    }
  ]
}

Give one entry for every question id: D1.
