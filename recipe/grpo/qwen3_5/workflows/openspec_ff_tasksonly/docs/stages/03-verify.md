Verify that an implementation matches the change's tasks and the issue.

**Input**: Optionally specify a change name (here: `issue`). If omitted, check if it can be inferred from conversation context.

**Steps**

1. **Select the change**

   If a name is provided, use it. Otherwise:
   - Infer from conversation context if the user mentioned a change
   - Auto-select if only one active change exists

   Always announce: "Using change: issue".

2. **Check status to understand the schema**
   ```bash
   openspec status --change "issue" --json
   ```
   Parse the JSON to understand:
   - `schemaName`: The workflow being used (e.g., "spec-driven")
   - `planningHome`, `changeRoot`, `artifactPaths`, and `actionContext`: path and scope context
   - Which artifacts exist for this change

3. **Get planning context and load artifacts**

   ```bash
   openspec instructions apply --change "issue" --json
   ```

   This returns the change directory, `contextFiles` (artifact ID -> array of concrete file paths), `taskTrackingConfigured`, and top-level `tasks` and `progress` aggregated from every concrete file matched by the schema's `apply.tracks` configuration that could be read. Read all available artifacts from `contextFiles`.

   Treat apply `state` and `instruction` as context, not a verification verdict. Do not implement tasks or archive the change during verification.

4. **Initialize verification report structure**

   Create a report structure with three dimensions:
   - **Completeness**: Track tasks and what the issue asks for
   - **Correctness**: Track whether the code does what the issue asks
   - **Coherence**: Track pattern consistency

   Each dimension can have CRITICAL, WARNING, or SUGGESTION issues.

   This change has no specs and no design: the issue takes their place in the checks below. Reserve **Not verified** for checks whose evidence is missing or unusable.

5. **Verify Completeness**

   **Task Completion**:
   - If `taskTrackingConfigured` is false, report **Task Completion** as not applicable. Do not treat empty `tasks` as missing evidence.
   - Otherwise, use the top-level `tasks` and `progress` fields. They already aggregate every readable concrete file matched by `apply.tracks`, regardless of the tracked artifact's ID; do not infer tracking from a `contextFiles` key.
   - If `unavailableTrackingFiles` is nonempty, mark **Task Completion** as not verified and include every unavailable path and reason. Continue using any readable task evidence, but do not infer completion from the partial `tasks` and `progress` fields.
   - If `taskTrackingConfigured` is true and `tasks` is empty, mark **Task Completion** as not verified and record the reason from apply `state` and `instruction`. Nonzero totals alone do not establish evaluable task descriptions.
   - Report complete vs total tasks from `progress`.
   - If `progress.remaining` is greater than 0:
     - Add CRITICAL issue for each listed incomplete task. If the remaining count exceeds the listed incomplete tasks, also report the incomplete checkboxes without descriptions and recommend adding descriptions and completing them. Do not infer completion from the listed tasks alone.
     - Recommendation: "Complete task: <description>" or "Mark as done if already implemented"

   **Issue Coverage**:
   - List each behavior the issue asks for.
   - For each one:
     - Search codebase for keywords related to it
     - Assess if implementation likely exists
   - If a behavior appears unimplemented:
     - Add CRITICAL issue: "Not implemented: <behavior>"
     - Recommendation: "Implement <behavior>: <description>"

6. **Verify Correctness**

   - For each behavior the issue asks for:
     - Search codebase for implementation evidence
     - If found, note file paths and line ranges
     - Assess if the implementation matches what the issue asks
     - Check if it is verified by an existing repository test or by a check script under `/openspec/changes/issue/checks/`
     - If divergence detected:
       - Add WARNING: "Implementation may diverge from the issue: <details>"
       - Recommendation: "Review <file>:<lines> against the issue"
     - If the behavior appears uncovered:
       - Add WARNING: "Behavior not covered: <behavior>"
       - Recommendation: "Add a check under `checks/` or fix the code for: <description>"

7. **Verify Coherence**

   **Code Pattern Consistency**:
   - If implementation changes cannot be identified, mark **Code Pattern Consistency** as not verified and explain the missing evidence.
   - Otherwise, review new code for consistency with project patterns
   - Check file naming, directory structure, coding style
   - If significant deviations found:
     - Add SUGGESTION: "Code pattern deviation: <details>"
     - Recommendation: "Consider following project pattern: <example>"

8. **Run the Evidence**

   After your last code change, run the repository tests that cover the code you changed and every check script under `/openspec/changes/issue/checks/`. In the report, name each command and its result. A run that fails is a CRITICAL issue. A failing test left out of a re-run (`-k`, `--deselect`, `--ignore`) still counts as failing. A test that also failed in the baseline (the `## Baseline` section of `tasks.md`, run before any code change) is not a CRITICAL issue: name it in the report as failing before the change. Without a baseline run, every failing test counts as a failure of the change. If you ran nothing after your last code change, mark the affected checks `Not verified` and do not claim readiness.

9. **Generate Verification Report**

   Write the report to a file in the change directory: `/openspec/changes/issue/verify.md`.

   **Summary Scorecard**:
   ```markdown
   ## Verification Report: issue

   ### Summary
   | Dimension    | Status                    |
   |--------------|---------------------------|
   | Completeness | X/Y tasks, N behaviors    |
   | Correctness  | M/N behaviors covered     |
   | Coherence    | Followed/Issues           |
   ```

   In each Status cell, report the results of checks that ran and `Not verified (<reason>)` for every skipped check. If all checks in a dimension were skipped, start the cell with `Not verified`. Never score a skipped check as passing. Treat every not verified or partially verified check as skipped in the final assessment.

   **Issues by Priority**:

   1. **CRITICAL** (Must fix before archive):
      - Incomplete tasks
      - Behavior the issue asks for that is not implemented
      - A test or check script that failed when you last ran it after your final edit (a test that also failed in the baseline is not one)
      - Each with specific, actionable recommendation

   2. **WARNING** (Should fix):
      - Divergences from the issue
      - Behavior not covered by a test or a check script
      - Each with specific recommendation

   3. **SUGGESTION** (Nice to fix):
      - Pattern inconsistencies
      - Minor improvements
      - Each with specific recommendation

   **Final Assessment**:
   - If CRITICAL issues: "X critical issue(s) found. Fix before archiving." If any check was skipped, also name every skipped check and its reason.
   - If no CRITICAL issues, one or more warnings, and no checks were skipped: "No critical issues. Y warning(s) to consider. Ready for archive (with noted improvements)."
   - If only suggestions and no checks were skipped: "No critical issues or warnings. Z suggestion(s) to consider. Ready for archive (with noted improvements)."
   - If no issues and no checks were skipped: "All checks passed. Ready for archive."
   - If any check was skipped and there are no CRITICAL issues: do not claim readiness. Say "No critical issues found in the checks that ran. <check(s)> not verified: <reason>." Include the warning count when nonzero.
   - Include the suggestion count when nonzero in every final assessment.

   **Next step**: if the report holds a CRITICAL issue and you have gone back fewer than two times, go back to the apply action (`/opsx/stages/02-apply.md`) and fix each CRITICAL item, even though apply reports its tasks done; then run verify again and rewrite this report. Otherwise go to the archive step in `/opsx/core-workflow.md`; what is left stays recorded in this report.

**Verification Heuristics**

- **Completeness**: Focus on objective checklist items (checkboxes, the behaviors the issue states)
- **Correctness**: Use keyword search, file path analysis, reasonable inference - don't require perfect certainty
- **Coherence**: Look for glaring inconsistencies, don't nitpick style
- **False Positives**: When uncertain, prefer SUGGESTION over WARNING, WARNING over CRITICAL
- **Actionability**: Every issue must have a specific recommendation with file/line references where applicable

**Output Format**

Use clear markdown with:
- Table for summary scorecard
- Grouped lists for issues (CRITICAL/WARNING/SUGGESTION)
- Code references in format: `file.ts:123`
- Specific, actionable recommendations
- No vague suggestions like "consider reviewing"
