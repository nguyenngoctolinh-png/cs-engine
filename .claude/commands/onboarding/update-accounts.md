---
description: Daily refresh of onboarding/data/accounts.json (account list), then review.
---

Refresh the Onboarding account list. Follow `onboarding/CLAUDE.md` and `.claude/agents/onboarding/prep-build-account-list.md` exactly. Agents are read-only: no email, Slack or Salesforce writes.

1. **prep-build-account-list** rebuilds `onboarding/data/accounts.json` and `onboarding/out/latest/account_list_changes.json` (previous file archived to `onboarding/out/archive/<date>/`).
2. **qa-review-outputs** audits it: rows equal Genie rows, no duplicate ids, three accounts re-read against Genie, count within 5 percent of the previous file. FAIL: the updater first copies each file it will rewrite to `onboarding/out/scratch/<name>_<date>_failed_<n>`, then fixes the listed items (say this in every fix message), then the reviewer runs again (maximum 2 retries, then stop and tell Linh).
3. Show Linh the count by team and stage, accounts added and dropped with reasons, and the unknown cases. Show every verdict, and any FAIL with its reason.
