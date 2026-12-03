---
description: Weekly AM collaboration scan: active trial users and low licence use, then review and a brief per AM.
---

Run the weekly AM collaboration scan. Follow `onboarding/CLAUDE.md`, `onboarding/definitions/am_collab.md` and `.claude/agents/onboarding/all-scan-am-collab.md` exactly. Agents are read-only: no email, Slack or Salesforce writes.

1. Make sure `onboarding/data/accounts.json` is current (run `/onboarding:update-accounts` first if it is older than a day).
2. **all-scan-am-collab** writes `onboarding/out/latest/am_collab.json` and `am_collab_report.md` (previous files archived).
3. **qa-review-outputs** audits it: rows equal accounts, three cases re-read against Genie, no inactive trial user reported, every case has evidence. FAIL: the scanner fixes the listed items, then the reviewer runs again (maximum 2 retries, then stop and tell Linh).
4. Show Linh the cases per AM, what is new or resolved, and the unknown cases. Linh forwards each brief to the AM herself. Show every verdict, and any FAIL with its reason. Do not set the schedule yourself: Linh sets it with `/schedule` (weekly, Monday morning).
