# Runbook: export members of one account (Internal Portal)
1. Open /accounts, search the account id, wait up to 30s; confirm the row id before clicking (unfiltered rows 1727xxx mean the search was lost: retype once).
2. Eye icon > Support Access > select the account > IMPERSONATE.
3. Close popups (Katalon AI tour, tunnel maintenance).
4. Account > Organization > User Management > Export > confirm the dialog.
5. Press CLOSE (top-right of impersonation). Rename the downloaded User_*.csv to <id>_<Name>.csv under raw/.
6. Check: row count, ORGANIZATION matches, list Admin emails. Append a line to inputs/portal_progress.txt.
Blocked cases: "No account found" twice, no active subscription, or IMPERSONATE does nothing: use the Salesforce fallback.
Portal redirects to /login mid-run: wait 20-30s, the SSO session recovers.
