Verify that the implementation does what the issue asks.

**Input**: The issue in the task message, and the code change apply made.

**Steps**

1. **Initialize verification report structure**

   Create a report structure with two dimensions:
   - **Completeness**: Track what the issue asks for
   - **Correctness**: Track whether the code does it

   Each dimension can have CRITICAL, WARNING, or SUGGESTION issues.

2. **Verify Completeness**

   - List each behavior the issue asks for.
   - For each one:
     - Search codebase for its implementation
     - If found, note file paths and line ranges
   - If a behavior appears unimplemented:
     - Add CRITICAL issue: "Not implemented: <behavior>"
     - Recommendation: "Implement <behavior>: <description>"

3. **Verify Correctness**

   - For each behavior the issue asks for:
     - Assess if the implementation matches what the issue asks
     - Check if it is verified by an existing repository test or by a check script under `/openspec/changes/issue/checks/`
     - If divergence detected:
       - Add WARNING: "Implementation may diverge from the issue: <details>"
       - Recommendation: "Review <file>:<lines> against the issue"
     - If the behavior appears uncovered:
       - Add WARNING: "Behavior not covered: <behavior>"
       - Recommendation: "Add a check under `checks/` or fix the code for: <description>"

4. **Run the Evidence**

   After your last code change, run the repository tests that cover the code you changed and every check script under `/openspec/changes/issue/checks/`. In the report, name each command and its result. A run that fails is a CRITICAL issue. A failing test left out of a re-run (`-k`, `--deselect`, `--ignore`) still counts as failing. A test that also failed in the baseline (the run apply made before any code change) is not a CRITICAL issue: name it in the report as failing before the change. Without a baseline run, every failing test counts as a failure of the change. If you ran nothing after your last code change, mark the affected checks `Not verified` and do not claim readiness.

5. **Generate Verification Report**

   Write the report to a file in the working folder: `/openspec/changes/issue/verify.md`.

   **Summary Scorecard**:
   ```markdown
   ## Verification Report: issue

   ### Summary
   | Dimension    | Status              |
   |--------------|---------------------|
   | Completeness | X/Y behaviors found |
   | Correctness  | M/N behaviors covered |
   ```

   In each Status cell, report the results of checks that ran and `Not verified (<reason>)` for every skipped check. Never score a skipped check as passing.

   **Issues by Priority**:

   1. **CRITICAL** (Must fix):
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
   - If CRITICAL issues: "X critical issue(s) found. Fix before finishing." If any check was skipped, also name every skipped check and its reason.
   - If no CRITICAL issues, one or more warnings, and no checks were skipped: "No critical issues. Y warning(s) to consider. Ready (with noted improvements)."
   - If no issues and no checks were skipped: "All checks passed. Ready."
   - If any check was skipped and there are no CRITICAL issues: do not claim readiness. Say "No critical issues found in the checks that ran. <check(s)> not verified: <reason>."

   **Next step**: if the report holds a CRITICAL issue and you have gone back fewer than two times, go back to the apply action (`/opsx/stages/02-apply.md`) and fix each CRITICAL item; then run verify again and rewrite this report. Otherwise call `finish`; what is left stays recorded in this report.

**Verification Heuristics**

- **Completeness**: Focus on what the issue states
- **Correctness**: Use keyword search, file path analysis, reasonable inference - don't require perfect certainty
- **False Positives**: When uncertain, prefer SUGGESTION over WARNING, WARNING over CRITICAL
- **Actionability**: Every issue must have a specific recommendation with file/line references where applicable
