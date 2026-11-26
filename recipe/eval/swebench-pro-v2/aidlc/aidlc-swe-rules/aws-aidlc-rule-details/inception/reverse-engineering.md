# Reverse Engineering

**Purpose**: Map the existing codebase and analyze in depth the parts related to the request, in one
artifact that later stages build on

**Execute when**: Brownfield project detected (existing code found in workspace)

**Skip when**: Greenfield project (no existing code)

**Rerun behavior**: Rerun is controlled by workspace-detection.md. If existing reverse engineering artifacts are found and are still current, they are loaded and reverse engineering is skipped. If artifacts are stale (older than the codebase's last significant modification) or the user explicitly requests a rerun, reverse engineering executes again to ensure artifacts reflect current code state

## Questions

This stage never asks questions: record any assumption in `codebase-analysis.md` and continue.

## Step 1: Discovery

The initial request is logged in `aidlc-docs/audit.md`. Work from the whole repository down to the
parts the request touches:

### 1.1 Map the Whole Repository (shallow)

- Every top-level directory of the repository, with one line on what it contains
- Languages, frameworks and the build system (go.mod, package.json, pyproject.toml, setup.py, Makefile, ...)

### 1.2 Identify the Related Packages

- The packages and modules the request touches, and why
- The packages you considered and excluded, and why (for example: stores the data, but the change
  happens before storage)

### 1.3 Analyze the Related Packages (in depth)

- Their source files and what each does
- Entry points, configuration loading, public interfaces, method signatures and data models
- How they depend on each other and on external libraries (drawn in the Package Diagram)
- Conventions the change must follow: error types and error handling, validation, naming, logging,
  test style
- Where their tests live, the test framework, and the exact commands that run them

## Step 2: Write the Codebase Analysis

Create `aidlc-docs/inception/reverse-engineering/codebase-analysis.md` with exactly these `##`
sections, in this order. Package Map, Technology Stack, Related Packages, Existing Files and Build
and Test always have content. The other sections may have nothing to record for this request; then
write `None - [reason]` (for example `None - the change only edits configuration`) instead of leaving
them out. Write repository paths in backticks, relative to the repository root (for example
`` `internal/server/flags.go` ``).

```markdown
# Codebase Analysis

## Package Map
- `[top-level directory]` - [what it contains]
[one line for EVERY top-level directory of the repository]

## Technology Stack
- **Languages**: [language and version]
- **Frameworks and key libraries**: [name - purpose]
- **Build system**: [tool and its config files]

## Related Packages
- `[path/to/package]` - [why the request touches it]

## Considered and Excluded
- `[path/to/package]` - [why it is not changed]
[or: None - [reason]]

## Existing Files
- `[path/to/file]` - [purpose]
[the source and test files of the related packages; these are candidates for modification]

## Interfaces and Data Models
### [Interface, class or type name] (`[path/to/file]`)
- **Signatures**: [methods or functions with parameters and return types]
- **Fields**: [for data models: fields, validation]
[or: None - [reason]]

## Dependencies
- `[package A]` -> `[package B]` - [why]
- [external library] - [version] - [what the related packages use it for]
[or: None - [reason]]

## Package Diagram
[A Mermaid flowchart of the related packages, how they depend on each other, and the entry points
and external libraries they use; one node per package, labels in quotes]
[Text alternative: one line describing the diagram]
[or: None - [reason], e.g. None - only one package changes and it has no related dependencies]

## Conventions
- **Errors**: [error types and how errors are returned or raised]
- **Validation**: [where and how inputs are validated]
- **Naming and style**: [patterns to follow]
- **Tests**: [test style, fixtures, helpers]
[or: None - [reason]]

## Build and Test
- **Test framework**: [name]
- **Tests of the related packages**: `[path/to/tests]`
- **Commands**:
  - `[exact command that builds or type-checks]`
  - `[exact command that runs the tests of the related packages]`
```

Keep it compact: one line per item. The Package Diagram is the only diagram; validate it according to
`common/content-validation.md` and keep it to the related packages.

## Step 3: Create Timestamp File

Create `aidlc-docs/inception/reverse-engineering/reverse-engineering-timestamp.md`:

```markdown
# Reverse Engineering Metadata

**Analysis Date**: [ISO timestamp]
**Workspace**: [Workspace path]
**Artifacts**: codebase-analysis.md
```

## Step 4: Update State Tracking

Update `aidlc-docs/aidlc-state.md`:

```markdown
## Reverse Engineering Status
- [x] Reverse Engineering - Completed on [timestamp]
- **Artifacts Location**: aidlc-docs/inception/reverse-engineering/
```

## Step 5: Present Completion Message to User

```markdown
# 🔍 Reverse Engineering Complete

[Summary in bullet points: the related packages, the files most likely to change, the conventions
to follow, and the test command]

> **📋 <u>**REVIEW REQUIRED:**</u>**  
> Please examine the reverse engineering artifacts at: `aidlc-docs/inception/reverse-engineering/`

> **🚀 <u>**WHAT'S NEXT?**</u>**
>
> **You may:**
>
> 🔧 **Request Changes** - Ask for modifications to the reverse engineering analysis if required
> ✅ **Approve & Continue** - Approve analysis and proceed to **Requirements Analysis**
```

## Step 6: Wait for User Approval

- **MANDATORY**: Do not proceed until user explicitly approves
- **MANDATORY**: Log user's response in audit.md with complete raw input

## Keeping the Analysis Current

Later stages read `codebase-analysis.md`. When a later stage finds it wrong or incomplete (a related
package or file was missed, a signature or convention is wrong), update the affected section, keep
its format, and append the correction to `aidlc-docs/audit.md`:

```markdown
## Codebase Analysis Update
**Timestamp**: [ISO timestamp]
**Stage**: [the stage that found it, e.g. Functional Design]
**Section**: [the section changed, e.g. Existing Files]
**Change**: [what was wrong or missing, and what it says now]
**Evidence**: [the file or code that showed it]

---
```
