---
description: Weekly Onboarding run: feature scan, AM collaboration scan, situations, full step check, measurer, then rebuild the board.
---

Run after the Monday data is complete. Follow onboarding/CLAUDE.md. Read-only agents.

1. Run `/onboarding:daily-run` first so the accounts and scans are current.
2. In parallel: all-scan-features (`/onboarding:weekly-feature-scan`), all-scan-am-collab (`/onboarding:weekly-am-collab`), all-scan-situations, start-scan-access.
3. all-report-weekly-moves compares this week with the newest archive: moves between stages, milestones reached, Operating on-track.
4. qa-review-outputs audits each output (maximum 2 retries).
5. Rerun the board build script step (see daily-run step 6) so the Features, Situations and Adopting tabs use the new files.
6. Report to Linh: result, evidence, next steps by channel (email, in-app, webinar, best practice article). Never send anything.

Every fix message to an agent must say: save the replaced output to `onboarding/out/scratch/<name>_failed_<n>` before rewriting it. The agent does this itself; the message repeats it.

Before promoting `out/latest` and before `build_board.py`: run `python3 onboarding/scripts/run_checks.py` (model check, invariants, golden cases). A non-zero exit stops the run; show Linh the failure. Weekly: also `python3 onboarding/scripts/sample_previews.py` for the reviewer (10 previews read verbatim).
