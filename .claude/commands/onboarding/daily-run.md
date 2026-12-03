---
description: Daily Onboarding run: update accounts, run all stage scanners in parallel, review, reconcile, assemble and build the board.
---

Run the full daily refresh. Follow onboarding/CLAUDE.md. Agents are read-only: no email, Slack or Salesforce writes. Show Linh each verdict; any FAIL is shown with its reason.

1. **prep-build-account-list** (same as `/onboarding:update-accounts`) refreshes `data/accounts.json`. Wait for it. Then **prep-build-account-profile** refreshes `data/account_profile.json` (incremental; customer data, never copied into reports); qa-review-outputs audits it (field coverage, no opted-out recipient, evidence per field).
2. In parallel, start: start-scan-signals, all-scan-weeks-moves, studiokre-scan-milestones, start-scan-new-seats, all-check-program-steps, all-watch-account-changes (stage scan and change watch). After all-scan-weeks-moves finishes, start adopting-scan-next-feature.
3. **qa-review-outputs** audits every output. On FAIL the owner fixes the listed items and the qa-review-outputs runs again (maximum 2 retries, then stop and tell Linh).
4. Run `python3 onboarding/scripts/diff_snapshots.py` for the daily changes.
5. **qa-reconcile-counts** checks counts. If BLOCKED, stop and show the fixes.
6. Board build (a script step, no agent): confirm `out/latest/reconcile_<date>.md` says READY, run `python3 onboarding/scripts/assemble_board_data.py`, then `python3 onboarding/scripts/build_board.py` (full local board). The daily run only rebuilds the local board: never publish or update any artifact (Linh, 2 Dec 2026). A publish needs her message to say "publish"; the full board needs "publish bản đầy đủ". Read `out/latest/board_assembly_report.json` and list `stale_inputs` in plain words. Counts must equal the qa-reconcile-counts's.
7. Report to Linh: result, evidence (counts, new Operating, accounts that moved, stale parts), next steps. Linh works at http://localhost:8765/#onboarding; start the server (`/onboarding:serve-board`) if it is not running. Never publish: only her message with the word "publish" counts.

Every fix message to an agent must say: save the replaced output to `onboarding/out/scratch/<name>_failed_<n>` before rewriting it. The agent does this itself; the message repeats it.

Before promoting `out/latest` and before `build_board.py`: run `python3 onboarding/scripts/run_checks.py` (model check, invariants, golden cases). A non-zero exit stops the run; show Linh the failure. Weekly: also `python3 onboarding/scripts/sample_previews.py` for the reviewer (10 previews read verbatim).
