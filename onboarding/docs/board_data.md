# Board data (`data/board_data.json`)

`build_board.py` turns this file and `board/board_template.html` into the board. Descriptions stay short on purpose. Which agent feeds which section, and how old each section may be, is in `docs/board_sections.md`.

Top level: `sources` (dates and counts shown in the board text, taken from the files), `asof_week` (Monday of the last full week, yyyymmdd), `activity_to` (last day of the 28-day activity window), `cohort` (accounts not yet Operating, plus Studio + KRE accounts), `operating` (accounts already Operating).

## `operating` rows
`[account_id, name, team, week_first_Operating, licences_purchased, health_colour]`. Team is the sales team code. Health colour is the stage status of the last full week.

## `cohort` account fields
Every field has a feeder or is marked "no source yet". A field the feeder did not pull is `unknown` and is listed in the account's `unk` list; the board then shows "unknown", or a neutral 0 where the template cannot show text (the `unk` list says which).

| Field | Meaning | Fed by |
|---|---|---|
| id, n, tm, sku, ks, kr, tc, t5, st | Identity, team, SKU, products, subscription start | prep-build-account-list |
| h, stg, c, w | Last 12 weeks, stage, stage status, WATU in the last full week | all-scan-weeks-moves |
| s, rq, gp | Licences purchased (scan_weeks), users needed (half plus one), gap | all-scan-weeks-moves; rq and gp derived by the assembler |
| uneed, gp2 | Users needed by the stage rule, and the counted actions still missing (users needed x 15) | all-check-program-steps (`definitions/signals.md`) |
| lic, l14, a14, su, sx, tx, tup | Licensed users, logged in 14 days, counted actions 14 days, Studio users and suite runs 28 days, True Platform runs, uploaded runs | start-scan-signals for Not started and Onboarding accounts |
| lic (Adopting accounts) | Licensed users now | adopting-scan-next-feature (`us`) |
| l14, a14, su, sx, tx, tup (Adopting accounts) | Not fed: the Adopting tab reads the Adopting scan instead | no source needed; shown as unknown, not displayed |
| ev, un, cd, cn | Licensed users who logged in, members without licence, open case, days open | start-scan-signals (ev is 0 when lic is 0: no live licensed user) |
| dl, u8, t4, tr | Date, weekly Studio suite runs (8 weeks), last 4 weeks against the 4 before, trend | start-scan-signals |
| tg[0] | New License Assignment | start-scan-new-seats (`data/seat_events.json`) |
| tg[2] | Changed SKU | start-scan-signals (flag from the account list changes) |
| tg[3] (Recent Migration) | Migrated to Gen 3 in the last 28 days (window to confirm) | start-scan-signals: `migrated_at` and `migration_recent` from `gold_obj.dim_account.migrated_at` (Linh, 2 Dec 2026). Unknown only for accounts not in scan_start |
| ra (License Reassignment) | Seat reassigned in the window | start-scan-new-seats (`scan_seats.json`, `license_reassignment`). Scan missing: unknown. A list: counted, 0 when empty. The scan itself says "unknown" because the warehouse removal signal does not work (98.9% of removed rows keep updated_at = created_at), so the board shows "unknown" until the scan can label it |
| rd | Ready date | **no source yet**: not displayed |
| rw, pr, as | Review weeks (last 4), True Platform runs (= tx), scheduled runs (28 days), for milestones 3 and 4 | start-scan-signals (`definitions/signals.md`, Linh 2 Dec 2026); unknown only when the source has no rows |
| m, prog, last_run, trial | Studio + KRE milestones, program, last Studio run, trial flag | studiokre-scan-milestones |
| d, wk, sg | Days and week since subscription start, main signal | derived by the assembler |
| wo | Was Operating (internal): last Operating week | derived from all-scan-weeks-moves history |

Main signal rule (`sg`; Linh, 2 Dec 2026: a counted action in 14 days or a True Platform run never gives "No recent activity"; the scan has runs over 28 days only, so tx is used): no licence, never logged in, open case within 90 days, no Studio or True Platform activity in 28 days, Studio only, logged in without counted action, otherwise active below the bar.

## Dates and counts in the board text
Taken from the data at build time, never typed in the template: the Salesforce cases date (`sources.cases_to`, from scan_start), the Adopting header total, the situation counts and date (`adopting/situation_map.json`), the release-notes range of the Features text (`adopting/feature_catalog.json`), and the 8-week and 12-week ranges (from `asof_week`).

## Block files (`data/board_blocks/*.json`)
Written by `assemble_board_data.py`, read by `build_board.py`. Each fills one tab or panel.

| Block | Tab | Fed by |
|---|---|---|
| scdata | Onboarding: suggested actions | all-check-program-steps (`step_check.json`) |
| gp2, fa, ns | Onboarding: users needed, first action, new seats | gp2: step_check (users needed x 15 actions, see `definitions/signals.md`); fa: start-scan-signals; ns: start-scan-new-seats |
| chg | Daily change stars | `diff_snapshots.py` |
| adopt12 | Adopting detail | adopting-scan-next-feature |
| fd, docs | Features | `adopting/feature_catalog.json`, fed weekly by all-scan-features |
| sd | Situations | `adopting/situation_map.json`, fed weekly by all-scan-situations (has not run yet) |
| ld | Lifecycle | `adopting/lifecycle_map.json` (reference map kept by Linh) |
| vl | Videos | static (video library) |
| profile | Onboarding drawer (all accounts that have a drawer) | `data/account_profile.json` from `prep-build-account-profile`: ARR (internal only), expiry, SKU, projects, members with account role, project roles, licence status, last active, flags. Customer data: gitignored block `data/board_blocks/profile.json` |
| fresh | Every tab | `docs/board_sections.md` and the file dates; the "updated" and "stale since" notes |

The Renewal tab is a static copy in `board/renewal/` ("Data as of 15 Nov 2026"). Update it from the renewal project.

Inferred, to confirm: `u8` is Studio suite runs per week (8 weeks, oldest first) and `t4` = [older 4 weeks, recent 4 weeks]. `rw`, `pr`, `as` are defined in `definitions/signals.md`.

## Internal flag `wo` (was Operating; Linh, 2 Dec 2026)
An account that was Operating in the weekly history and is not any more keeps the warehouse stage on the board and gets `wo` = its last Operating week (internal, shown only in the drawer evidence; never in emails). It does not count toward the Operating target. Listed in `board_assembly_report.json` as `was_operating_not_operating_now`.

## Two builds (Linh, 2 Dec 2026)
- `python3 onboarding/scripts/build_board.py` builds the full local board (`out/latest/board_standalone.html`, `site/`). It embeds the profile (member emails, ARR, roles) and is gitignored. Never publish it.
- `python3 onboarding/scripts/build_board.py --publish-safe` writes `out/latest/board_standalone_safe.html` and `out/latest/site_safe/` and never touches the full files. The profile block is `{}`, the drawer says "Details available in the local board", and the output holds no `@` character: script text uses the escape `\u0040`, other text uses `&#64;`, and each `@media` rule becomes a `<style media="...">` block with the same effect. Publish only this build, and only on Linh's yes.

## Onboarding tab layout (Linh, 2 Dec 2026)
- The tab shows the group hero (ob-hero, `#obhero`) above "Milestone tracker by week" (Linh, 3 Dec 2026; it was hidden on 2 Dec). "Where the accounts can go next" (ob-next, `#pcc`) stays in the page hidden with `display:none`; its data and code are unchanged.
- The hero and the tracker header use the same population (every account on the board, 1088 on 3 Dec) and the same milestone test (`cur(a) === 4`, milestone flags from `stage_scan.json` m1 to m4). Both write their totals into `data-done` and `data-total` (on `#obhero` and `#tksum`) and the page-health check fails when they differ, when `#obhero` is hidden or when it is empty. The tracker header no longer has a typed "3 of them are already done": the number is computed.
- The hero groups: Onboarding (within 28 days) with New Accounts, New License Assignment (and License Reassignment, Recent Migration, Changed SKU), and Re-Onboarding (greater than 28 days), each as done of total.
- The tracker has an "Email content" column. For True Automation and True Manual accounts with a first missing step, the cell and the email preview follow the suggested action: one objective (`do`), the recipient from `who` (Account Admin for admin-only steps, otherwise the most active licensed user), and the video with both options ("Without AI", "With AI" or "no AI version"), all from `step_check.json` via the `scdata` block. Other accounts keep the milestone-based preview. Linh sends every email herself.
