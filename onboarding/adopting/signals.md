# Adopting: user situation -> best practice

Read top to bottom. Use the first row that matches; one best practice per account per week.
Signals and windows come from `signal_dictionary.md`. Thresholds marked TODO need Linh's confirmation.

| # | Situation (signal) | Best practice | Send to | Video |
|---|---|---|---|---|
| 1 | Licensed users with no activity in 30 days. Type A: users active in 30 days < floor(licences x 0.5) + 1. Type B: otherwise (Linh, 1 Dec 2026) | A: get dormant users to their first action. B: raise weekly actions of active users. Never write "reassign seats" | Account Admin | A: `H7107k05Ea0`; B: none yet (Linh to choose) |
| 2 | One user does all authoring or all runs (concentration) | Add a second contributor to the project | Project Admin | `UnKOkh1iTR8` |
| 3 | Runs exist, no scheduled run in 30 days (`gold_stg.stg_testops__execution`, `scheduler_id IS NOT NULL`; see `definitions/signals.md`) | Schedule the main suite | Executor | `lOoggwtwmvs` |
| 4 | Runs exist, no result views in 30 days (`gold_obj.fct_user_usage` view_test_result, view_report, view_dashboard counts; see `definitions/signals.md`) | Review results weekly | Executor or lead | `_vsxQJFKQn0` |
| 5 | Failure rate above TODO% in last 4 weeks | Investigate failures with AI | Executor | with AI `uQbU_AX8muA` (Katalon AI; shown as the with-AI option) |
| 6 | Studio runs only local, no True Platform results | Send results to True Platform | Studio user | `_PliEdCEEao` |
| 7 | Jira used by the team, not connected | Connect Jira, then check coverage gaps | Account Admin | `e8SBsXDgILw` |
| 8 | Many Draft test cases, few Published | Publish reviewed drafts so coverage counts | Author | `4YvXNU2j-5M` |
| 9 | Reviews results but never trends or readiness | Use trends and release readiness before release | Lead | `GeFKXGFRV0s` |
| 10 | Owns TestCloud, no TestCloud runs in 90 days | Run a suite on TestCloud | Executor | `gEz8ZYIYX9Q` |
| 11 | None of the above | No email this week | None | none |

## Rules
- Skip a row if the account does not own the feature (check `dim_license_source`). Row 3 is the exception: it is evaluated for every True Manual account from data (Linh, 1 Dec 2026; see `definitions/signals.md`).
- Row 1 Type B video and ties: see `definitions/signals.md` (Type B video and row 1).
- Never repeat a video already sent to that account (check outreach history before proposing).
- Health flags (rows 1-2) are reported, never used to change the stage.
