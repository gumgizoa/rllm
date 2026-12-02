Implement the change the issue asks for.

**Input**: The issue in the task message, between `<issue_description>` and `</issue_description>`, and the "What We Figured Out" summary you wrote at the end of explore.

**Steps**

1. **Create the working folder**
   ```bash
   mkdir -p /openspec/changes/issue/checks
   ```
   Scripts you write to reproduce or check behavior go in `/openspec/changes/issue/checks/`, never in `/testbed`.

2. **Run the baseline**

   Before the first code change, run the repository tests that cover the code you are about to change, and keep the command and which tests fail. Verify compares its runs against this baseline.

3. **Implement the change**

   - Make the code changes required
   - Keep changes minimal and focused

   **When it does not go as expected** (nobody will answer; decide, record, continue):
   - The issue is unclear → implement the most plausible reading, and note that reading for the verify report
   - Implementation shows that explore's summary was wrong → follow what the code and the tests show, and note what changed and why for the verify report
   - Error or blocker encountered → try to resolve it; never drop, narrow, defer, or accept exceptions to what the issue asks to make it fit

4. **On completion**

   Completion: everything the issue asks for is implemented. Then open the verify stage document (`/opsx/stages/03-verify.md`) and continue.

**Guardrails**
- Keep code changes minimal and scoped to the issue
- If the issue is ambiguous, implement the most plausible reading and record it
- On errors or blockers, try to resolve them
- Never silently narrow, defer, or simplify away behavior the issue asks for
