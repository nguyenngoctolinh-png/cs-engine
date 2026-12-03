# Signals: review and scheduling (agreed with Linh, 1 Dec 2026)

Source: Genie check, 1 Dec 2026. Use these definitions for all-check-program-steps steps (h), (i), (j), (k) and (p). Never mark them unknown when the source has rows.

## Reviewing results (Milestone 3)
- Viewed results, reports or dashboards: `gold_obj.fct_user_usage` columns `true_platform_view_test_result_count`, `true_platform_view_report_count`, `true_platform_view_dashboard_count`, per user per week. About 290 to 340 accounts a week.
- Detail views of one execution (`fct_testops_user_activity`, action_name `view_page`, table_source `events.tou_pages`) are not counted in WATU. Say "viewed, not counted" when used as evidence.
- Katalon AI on a failed result (step h): `gold_obj.fct_testops_ai_user_activity`, `agent_name = 'test_analysis_agent'`. About 13 to 14 accounts a week.
- Trends, Release health, Live monitor: page views in `fct_testops_user_activity` (`tou_pages`, by `page_url`); these count toward WATU.

## Scheduling (Milestone 4, step p)
- Scheduled runs: `gold_stg.stg_testops__execution` with `scheduler_id IS NOT NULL`. About 200 accounts and 11K runs a week, table updated daily.
- Schedule actions (`fct_testops_user_activity`, table_source `events.tou_tracks`): `create-test-schedule`, `open-schedule-dialog`, `edit-schedule-dialog`, `schedule-test-run-success`.
- Caution: `create-test-schedule` shows 135 to 137 accounts in some weeks but only 3 to 4 users, so one person (likely internal or support) acts for many accounts. Never use it as proof the customer created a schedule.
- `stg_testops__run_configuration.trigger_mode` (0 or 1): meaning unknown. Do not use.

## Open checks
- `execute_test_case` in `fct_trueplatform_user_active_action` drops from 1,679 accounts (week of 26 Oct) to about 115 to 144 a week from 2 Nov. Cause unknown. Check before trusting its trend; WATU is built on this table.

## Users needed (Linh, 1 Dec 2026)
Per account, from `out/latest/step_check.json` (`purchased`, `need_adopting`, `need_operating`, `users.at_15`):
- `need_adopting` = max(1, ceil(10% of purchased licences)).
- `need_operating` = floor(50% of purchased licences) + 1.
- Users at 15 (WATU) = `users.at_15`: licensed users flagged active by the warehouse in the last full Monday to Sunday week (see "Users at 15" below).
- Users needed = the need for the account's next stage minus users at 15, never below 0.
- Next stage by warehouse stage: Not started or Onboarding -> `need_adopting`; Adopting -> `need_operating`; Operating -> not applicable ("n/a").
- "unknown" only when purchased licences or users at 15 is missing for that account. Studio + KRE accounts have no value (no True Platform licences).
- The board assembler writes it as `uneed` per account. The board block `gp2` holds `uneed` x 15 (counted actions still missing, as in the old block); an unknown account has no `gp2` entry.

## Users at 15 (Linh, 1 Dec 2026)
- Users at 15 (WATU) = licensed users with `gold_obj.fct_user_usage.is_true_platform_active = TRUE` on any day of the last full Monday to Sunday week. The flag turns TRUE the day a user's weekly total of `usetime` reaches 15 and stays TRUE to Sunday. The board stage (`true_platform_active_user`) comes from the same source, so the two agree.
- Evidence, kept next to it as `users.at_15_by_actions`: licensed users whose weekly SUM of `usetime` in `fct_trueplatform_user_active_action` is 15 or more in that account. `usetime` is an action count.
- The two differ because the flag adds a user's actions across all accounts and has no licence check. On 3 accounts, 148 of 149 users matched (Genie, 1 Dec 2026).
- Each daily step check reports how many accounts differ between the flag and the per-account count.

## Type B video and row 1 (Linh, 1 Dec 2026)
- Type B video = the video of the weakest of the 6 counted activities: Use Katalon AI, Create/edit test cases, Create/edit test suites, Execute test cases, View reports and analytics, View dashboards. Weakest = fewest counted actions in the last 4 weeks.
- Tie order by program. True Automation: test cases, suites, execute, reports, dashboards, AI. True Manual: test cases, execute, reports, dashboards, AI (no suite video).
- All six at 0: no video. Write "no pick, needs a conversation".
- Katalon AI video `uQbU_AX8muA` ("Investigate failures with Katalon AI") is for failed automated results: never use it for True Manual accounts. The AI activity is no longer skipped while AI on is unknown: see "Two options for every suggestion".
- Video ids come only from the onboarding-video-library skill. Linh approved the Type B map on 2 Dec 2026: test cases -Y7NlJMKoVE, reports _vsxQJFKQn0, all six at 0: no video. Still open: whether TrueTest counts as True Platform, and the 1143447 window flip.

## True Manual M1 and M2: manual test cases created (Linh, 2 Dec 2026)
- Single source of truth: `gold_obj.dim_test_case` with `test_case_place` TRUE_PLATFORM, `test_case_type` MANUAL, `deleted_at` null, no time window. The step check (step q) computes it; the stage scan reads step q for M1. Events such as `save_ai_gen_test_cases` never count.
- M1 met: at least 1 such case with a saved status, meaning any status except null, SAVE_ERROR and PENDING_SAVE. DRAFT, READY_TO_REVIEW, IN_REVIEW, PUBLISHED and INACTIVE count. Null does not count, including the 15 legacy rows of 71952 and 85611 (created 2020-01-01, no creator). Null rows are 99.9 percent AI drafts never saved (`testops.ai_test_case`, origin KATALON_AI).
- M2 met: at least 1 such case with status PUBLISHED.
- Internal flag `automated_cases_from_studio` (never in customer email): a True Manual account with no TRUE_PLATFORM MANUAL case of any status but at least one Studio AUTOMATED case (219 accounts on 2 Dec 2026, evidence `out/scratch/manual_status_distribution_2026-12-02.json`). It shows M1 not met; the flag only tells Linh why.
- Definition change on 2 Dec 2026: the 3 Dec snapshot is re-baselined with the reason "M1 definition changed, not customer activity", so the change is not shown as customer activity.

## True Automation M2: results shared to True Platform (Linh, 2 Dec 2026)
- M2 is met when results from any source are shared to True Platform: Katalon Studio, Runtime Engine (KRE) or a CI upload. Not only the first Studio run. The stage scan reads one result date (`first_true_platform_result_date` or the equivalent column in `fct_testops_execution`; the scan states the exact column and filter in `_meta`), and unknown stays unknown.
- Decision (Linh, 2 Dec 2026): keep it as is. "Any source" includes results from runs started inside True Platform, such as Local Agent and TestCloud, not only results shared from Studio, KRE or CI. The date has no source filter (`fct_testops_execution`, `is_deleted = false`, `date_id` 20260606 to 20261201). If only external sources counted (`cloud_type_service` null or LOCAL_AGENT), M2 would be false on 50 of the 176 accounts with a known M2 instead of 48: 116095 and 985185 would flip from true to false. Caveat: 12 true_automation accounts have a first result date before 2026-06-06 (the filter is on `date_id`, not the timestamp); M2 stays true because a row exists in the window.
- Before this change M2 used the first Studio run in `fct_testops_execution` (11 of 80 rule (e) accounts met it; older scan rule for the other accounts). Counts before and after are in `stage_scan.json` `_meta`.
- Studio + KRE M2 (a run with `execution_place` KRE) and True Manual M2 (Published) do not change.

## Scheduling in True Manual accounts (Linh, 1 Dec 2026)
- Program is set by the subscription (no Studio in the subscription = True Manual), never by usage. Genie check, 1 Dec 2026: 20 of the 91 True Manual Adopting accounts had a scheduled run in 30 days (90 could be checked; 99998 has no project row).
- Adopting row 3 is evaluated from data for every True Manual account (`stg_testops__execution` with `scheduler_id` not null). "unknown" only when the account has no project row.
- Internal flag `schedules_without_studio` (never in customer email): a True Manual account with a scheduled run in the last 30 days. Listed for Linh; the program is not changed.

## Board milestone fields rw, pr, as (Linh, 2 Dec 2026)
- `rw` (milestone 3, review): number of the last 4 full weeks in which licensed users of the account viewed results, reports or dashboards (`fct_user_usage` view counts above). Milestone 3 is met at 2 or more weeks.
- `pr` (milestone 4, runs from True Platform): equals `tx`, the True Platform runs in the 28-day window.
- `as` (milestone 4, schedule): scheduled runs in the 28-day window (`stg_testops__execution` with `scheduler_id` not null, mapped through `dim_testops_project`). Milestone 4 is met when `pr` and `as` are both above 0.
- "unknown" only when the source has no rows for the account (no `fct_user_usage` rows; no project row). A source that was read and is empty gives 0.
- Fed by start-scan-signals for Not started and Onboarding accounts. Adopting accounts are not in that scan: unknown, not displayed. Studio + KRE accounts use their own milestones.

## Two options for every suggestion (Linh, 2 Dec 2026)
Replaces "skip AI while AI on is unknown". Every suggestion (step check, Adopting pick, weekly report, board) shows two options so the user chooses: "without AI" and "with AI". The with-AI option carries the note "Available when AI is turned on for your organization". Where no AI video exists, show one option and write "no AI version".
- Pairs live in `programs/ai_pairs.json` (ids from the onboarding-video-library skill; never guess an id). True Automation: M1 FzTjW1ieB4M / 7E5JE6b85Uc; M3 _vsxQJFKQn0 / uQbU_AX8muA; M2 and M4 one option, "no AI version". True Manual: M1 -Y7NlJMKoVE / AKJpdyQ_DFM (Excel file) or oHBxiB5hAhQ (Jira stories); M3 manual run (Live Testing ua9Ra89_EDI only if owned) / ijUVo-d7izI; M2 and M4 one option, "no AI version".
- Katalon AI failure video `uQbU_AX8muA` stays out of True Manual. A True Manual account with `_vsxQJFKQn0` gets one option, "no AI version".
- Type B map (approved 2 Dec): the existing pick (test cases -Y7NlJMKoVE, reports _vsxQJFKQn0, all six at 0: no pick) is the without-AI option. Add the with-AI video from the pair for the account's program where one exists; otherwise "no AI version". Pairs apply only to the program they are listed for (test cases -Y7NlJMKoVE pairs for True Manual only).
- A pick with no pair (for example schedule runs, connect to True Platform) shows one option and "no AI version".
- Options follow the first missing step; both option videos belong to that step (Linh, 2 Dec 2026). A first missing step with no AI version (for example publish, True Manual M2) shows one option, "no AI version". Never show the pair of a later step while an earlier step is missing.
- Output fields: every suggestion carries `options` = {"without_ai": {"text", "video"}, "with_ai": {"text", "video", "note"} or "no AI version"}.

## Recent Migration (Gen 3) (Linh, 2 Dec 2026)
- `migrated_at`: date the account moved to Gen 3, from `gold_obj.dim_account.migrated_at` (UTC). Null means not migrated or born on G3.
- `migration_recent`: true when `migrated_at` is within the last 28 days. The 28-day window is an assumption to confirm.
- No row in the 180-day query means false, not unknown. Unknown only when the query failed.
- Fed by start-scan-signals into `scan_start.json`; counts and ids are in `_meta.migration`.

## One field per row (Linh, 2 Dec 2026)
One field per row: `next.first`. `do`, `who`, `video` and `options` all come from `programs/step_actions.json`, keyed by program and the first missing step. Admin-only steps (a, b, c, s) name the Account Admin in `who`. Check: `out/scratch/check_next_one_step_2026-12-02.py`.
- No missing step (Linh, 2 Dec 2026): when `next.first` is empty, `next` comes from `programs/step_actions.json` key `no_missing_step`, in order: users needed for target above 0 (activate users, admin video H7107k05Ea0 only if licensed is below need); else the weakest counted activity with an approved video (test cases, reports); else all six at 0 "Needs a conversation". Script `out/scratch/build_next_no_missing_step_2026-12-02.py`.
- Milestone and order (Linh, 2 Dec 2026): `next.milestone` (1 to 4, Setup = 1) comes from the step map in `programs/step_actions.json`; True Automation with M3 not reached and an M4 first step shows the first missing M3 step (h, i, j, k) first, then M4. Customer text never contains "no AI version", "if owned" or "(owned)"; ownership is resolved per account. Check: `scripts/check_step_check.py`.
