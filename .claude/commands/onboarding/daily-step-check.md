---
description: Daily Onboarding step check — all-check-program-steps, review, diff and report, in the order set in onboarding/CLAUDE.md.
---

Run the daily step check for the Onboarding board. Follow onboarding/CLAUDE.md ("Workflow" and "File layout") and the `<agreements>` and `<daily_run>` sections of `.claude/agents/onboarding/all-check-program-steps.md` exactly. Agents are read-only: no email, Slack or Salesforce writes.

1. **all-check-program-steps** archives the previous `onboarding/out/latest/step_check.json` to `onboarding/out/archive/<date>/` (never overwrite an existing archive file), then writes the new `onboarding/out/latest/step_check.json`.
   - Accounts in scope: stage Not Started or Onboarding, program not Studio + Runtime Engine.
   - Reuse the query in `onboarding/out/scratch/step_check_query.sql` for the facts; classify test cases as manual or automated before checking status.
2. **qa-review-outputs** audits it: counts match accounts in scope, every step has a status and evidence, three accounts re-read against Genie, no suggested step is marked done.
   - FAIL: the all-check-program-steps fixes the listed items, then the qa-review-outputs runs again (maximum 2 retries, then stop and tell Linh).
3. Diff against the archived file: accounts whose earliest missing step, group, or gap changed, and accounts newly able to reach Adopting or Operating.
4. Show Linh the diff and the unknown cases, grouped by reason. Only after Linh says yes, refresh the Onboarding board (artifact NwUrVnR8GCw5QwdDtcuoL8): replace the JSON in `<script id="scdata">` with the new `do`, `first`, `gap`, `u15`, republish to the same URL, and check the table renders.
5. Show Linh each verdict. Any FAIL is shown with the reason.

Every fix message to an agent must say: save the replaced output to `onboarding/out/scratch/<name>_failed_<n>` before rewriting it. The agent does this itself; the message repeats it.
