# Board sections: data, feeder, freshness (Linh, 2 Dec 2026)

One row per section of every tab. `scripts/assemble_board_data.py` reads this table, compares each section's source files with its max age, writes `section_freshness` in `out/latest/board_assembly_report.json`, and the board shows a small "updated <date>" or "stale since <date>" note under each live section heading.

Rules:
- Source date = the file's own date (`_meta.generated_at`, `date`, `run_date` or `last_scan`) when it has one, otherwise the file's modified date. A section is as fresh as its oldest source.
- Kind `live-daily` (max age 1 day) is refreshed by the daily run. Kind `live-weekly` (max age 7 days) is refreshed by a weekly agent, so it is stale until that agent runs. Kind `static` is text or reference data nobody refreshes automatically; it is never marked stale and shows no note.
- Age = run date minus source date. Stale means age is greater than max age. "Stale since" = source date + max age + 1 day.
- Source files are relative to `onboarding/`; several files are separated by `;`.

| Key | Tab | Section | Data used | Source files | Feeding agent or script | Max age (days) | Kind |
|---|---|---|---|---|---|---|---|
| ov-op-count | Overview | Operating accounts | Operating count and share of all accounts | data/accounts.json; out/latest/scan_weeks.json | prep-build-account-list; all-scan-weeks-moves; assemble_board_data.py | 1 | live-daily |
| ov-op-seg | Overview | Operating accounts by segment | Operating per sales team | data/accounts.json; out/latest/scan_weeks.json | prep-build-account-list; all-scan-weeks-moves | 1 | live-daily |
| ov-quarter | Overview | Operating accounts by quarter | Quarter of the first Operating week | out/latest/scan_operating.json | all-scan-weeks-moves | 1 | live-daily |
| ov-conditions | Overview | Operating Stage Conditions | Operating bar text (50 percent, 15 actions) | docs/board_data.md | none (template text, definitions/stages.md) | - | static |
| ov-start | Overview | Where to start | Level (Easy, Medium, Hard) and package per account; counted-action boxes are template text | out/latest/scan_start.json; out/latest/step_check.json; out/latest/scan_weeks.json | start-scan-signals; all-check-program-steps; all-scan-weeks-moves | 1 | live-daily |
| ov-accounts | Overview | Accounts | Account list with main signal, seats, trend, milestone, change stars | data/accounts.json; out/latest/scan_weeks.json; out/latest/scan_start.json; out/latest/step_check.json; out/latest/scan_studio_kre.json; out/latest/changes.json | prep-build-account-list; start-scan-signals; all-check-program-steps; studiokre-scan-milestones; diff_snapshots.py | 1 | live-daily |
| ov-notdetect | Overview | Not detectable yet | Note on missing sources | docs/board_data.md | none (template text) | - | static |
| ob-hero | Onboarding | All 4 milestones done, by group (shown above the tracker, Linh 3 Dec 2026) | Milestones done per group and sub-group (new account, seat, SKU), same population and test as the tracker header | out/latest/scan_start.json; out/latest/scan_studio_kre.json; data/seat_events.json; out/latest/stage_scan.json | start-scan-signals; studiokre-scan-milestones; start-scan-new-seats; all-watch-account-changes | 1 | live-daily |
| ob-tracker | Onboarding | Milestone tracker by week | Milestone per week since the first action | out/latest/scan_start.json; out/latest/scan_studio_kre.json; data/seat_events.json | start-scan-signals; studiokre-scan-milestones; start-scan-new-seats | 1 | live-daily |
| ob-next | Onboarding | Where the accounts can go next | Users needed, level, suggested action per account | out/latest/scan_start.json; out/latest/step_check.json; out/latest/scan_weeks.json | start-scan-signals; all-check-program-steps; all-scan-weeks-moves | 1 | live-daily |
| ob-profile | Onboarding | Account profile (drawer) | ARR (internal only), expiry, SKU, projects, members, roles, licences | data/account_profile.json | prep-build-account-profile | 7 | live-weekly |
| ad-conditions | Adopting | Adopting and Operating conditions | Bar text (10 to 50 percent, over 50 percent) | docs/board_data.md | none (template text, definitions/stages.md) | - | static |
| ad-count | Adopting | Adopting accounts | Adopting count | out/latest/scan_adopting.json; out/latest/scan_weeks.json | adopting-scan-next-feature; all-scan-weeks-moves | 1 | live-daily |
| ad-seg | Adopting | Adopting accounts by segment | Adopting per sales team | out/latest/scan_adopting.json; out/latest/scan_weeks.json | adopting-scan-next-feature; all-scan-weeks-moves | 1 | live-daily |
| ad-package | Adopting | Usage by package | Package cards, steadiness, effort to reach Operating | out/latest/scan_adopting.json; out/latest/scan_weeks.json | adopting-scan-next-feature; all-scan-weeks-moves | 1 | live-daily |
| ad-table | Adopting | Accounts per package (table and drawer) | Weekly actions, runs, users, next feature and video per account | out/latest/scan_adopting.json; out/latest/scan_weeks.json; out/latest/step_check.json | adopting-scan-next-feature; all-scan-weeks-moves; all-check-program-steps | 1 | live-daily |
| op-placeholder | Operating | Operating | Placeholder text, no data yet | none | none | - | static |
| ft-features | Features | Features | Primary and secondary features per product, counted for Operating, docs links | adopting/feature_catalog.json | all-scan-features (weekly) | 7 | live-weekly |
| si-situations | Situations | Situations | Accounts per situation (scan); checks, goal and steps (adopting/situation_map.json, definitions) | out/latest/scan_situations.json | all-scan-situations (weekly) | 7 | live-weekly |
| si-roles | Situations | Enough licences, too few users at 15 actions | Role suggestions | docs/board_data.md | none (template text) | - | static |
| lc-lifecycle | Lifecycle | Testing Lifecycle | Feature by phase and role, Required or Optional | adopting/lifecycle_map.json | none (reference map kept by Linh) | - | static |
| ma-current | Materials | Current milestone by package | Accounts per package and milestone | out/latest/scan_start.json; out/latest/scan_studio_kre.json; out/latest/scan_weeks.json | start-scan-signals; studiokre-scan-milestones; all-scan-weeks-moves | 1 | live-daily |
| ma-four-weeks | Materials | Four weeks, four milestones | Program steps and videos per package | programs/true_automation_videos.md; programs/true_manual_videos.md; programs/studio_kre_videos.md | none (template text from programs/ and the video library) | - | static |
| ma-email-templates | Materials | Email Template | The four emails of an Account journey (initial, FU1, FU2, FU3) on a sample company | journey engine (scripts/journey_sim.py), email.journey slots in programs/model.json | none (sample company and sample numbers, no customer data; empty in the publish-safe board) | - | static |
| re-renewal | Renewal | Renewal tracker (Q2 and Q3) | Copy of the renewal trackers, "Data as of 15 Nov 2026" | board/renewal/renewal-q2.html; board/renewal/renewal-q3.html | none (renewal project) | - | static |

## Weekly and static sections: what it takes to refresh daily
- Features and Situations are weekly feeds. To refresh them daily, `all-scan-features` and `all-scan-situations` would run in the daily run. Linh decides.
- Situations counts come from `out/latest/scan_situations.json` once the weekly scan has run and passed review; `adopting/situation_map.json` keeps the definitions only.
- Lifecycle, the conditions text, the program steps and the Renewal copy are static. They change only when Linh edits them.
