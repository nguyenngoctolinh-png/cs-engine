---
description: Weekly Q3 renewal refresh — outreach sync, scores, review, report, in the order set in renewal/CLAUDE.md.
---

Run the weekly refresh for the Q3 Renewal Tracker. Follow renewal/CLAUDE.md ("Workflow" and "File layout") exactly. Agents are read-only: no email, Slack or Salesforce writes.

0. **outreach-sync** writes `renewal/out/outreach_proposed.json` from Gmail Sent (read-only).
   - If Gmail is not connected, stop and tell Linh.
   - **reviewer** audits it: spot-check 5 threads in Gmail, counts add up, no body text stored, no account dropped.
   - FAIL: outreach-sync fixes the listed items, then the reviewer runs again (maximum 2 retries, then stop and tell Linh).
   - After PASS, show Linh the diff against `renewal/data/outreach.json`: accounts changed, new emails, new replies, and the `needs_linh` list. Do not show message text.
   - Copy `renewal/out/outreach_proposed.json` to `renewal/data/outreach.json` only after Linh says yes. Keep the old file as `renewal/out/scratch/outreach_<date>_before.json`.
1. **observer** archives `renewal/out/latest/` if a new week has started, then writes `renewal/out/latest/weekly_scores.json` (and `score_history.json` when due).
2. **reviewer** audits the scores. FAIL: observer fixes, reviewer re-runs (maximum 2 retries).
3. **measurer** writes `renewal/out/latest/weekly_report_DRAFT.md` from the PASS-reviewed scores.
4. **reviewer** audits the draft. Only on PASS is it renamed to `renewal/out/latest/weekly_report.md`.
5. Show Linh each verdict. Any FAIL is shown with the reason.

At the end, tell Linh: `python3 renewal/board/serve.py` shows the board from `renewal/out/latest` and `renewal/data/`.
