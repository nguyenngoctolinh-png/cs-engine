# Strategy review v3: evidence completion and workflow strategy (shadow)

Date 2026-12-05. Aggregates only: no emails, no user ids, no customer text. Nothing sent, no engine rule, threshold or template changed.

## 1. Metric reconciliation

- All 78 participation accounts hold lifecycle stage ADOPTING. Stage is sticky, so it records the highest level ever reached, not current health.
- 39 accounts have stage_target = adopting (Operating is not feasible next); 35 of them are below the Adopting threshold in the last full week. Those are recovery or development cases, not advance cases.
- Lifecycle thresholds stay unchanged until the stage-definition conflict is decided (definitions/stage_lens_conflict.md).
- Official weekly flag fires below 15 raw usetime for 21 user-weeks in 11 accounts and never the other way. It explains the 6 any-week-below-best accounts and the 5 flag-vs-count accounts.
- Zero-action counts differ for 7 accounts: 2 explained by licence population, 5 residual (1 to 5 users), not traceable from stored counts.
- AS08 zero-AI count: 14 (interim 15 was a manual tally).
- Objective classes: {"develop": 38, "recover": 28, "advance": 8, "hold": 4}.

## 2. Customer evidence

- Participation: 657 users, 78 accounts, per-user weekly activity. Pools: {"first_value": 252, "return": 218, "usage_development": 85, "recover_lapsed_qualifiers": 49, "no_project_role": 84, "active": 166}.
- Operating: 80 of 80 accounts at account grain (test cases, executions, scheduling, uploads, projects, review viewers, AI).
- EV07: 99 of 99 accounts, weekly series and repeated failures.

## 3. Access semantics

- Licence plus role is not access: 299 users hold both and show no counted action in 12 weeks, so their effective access stays unknown.
- Licence verified 657, role verified 573, authentication observed 451, effective access observed 274 of 657 users.

## 4. EV07 (descriptive)

- Patterns: {"repeating, with pass after fail observed": 63, "isolated failures": 29, "no failures observed": 5, "repeating, no pass after fail observed": 2}.
- Distribution: {"basis": "accounts with at least 50 completed executions in the last 4 weeks (78 of 99)", "failure_rate_4w": {"p50": 0.5741, "p75": 0.7083, "p90": 0.826}, "interruption_share_4w": {"p50": 0.0268, "p75": 0.0984, "p90": 0.1606}, "tests_failing_3plus_days": {"p50": 8.0, "p75": 34.75, "p90": 110.5}, "error_share_12w_p90": 0.2114}.
- Investigation candidates: 20 (criteria I1 to I5; not AS05 recommendations).

## 5. Strategies

- Participation primary: {"P05": 40, "P04": 29, "P03": 5, "None": 4}; decisions: {"Develop": 64, "Investigate": 10, "Monitor": 4}; changed from v2: 52.
- Operating enriched decisions: {"Monitor": 22, "Investigate": 30, "Develop": 28}; engine needs: {"Monitor": 24, "Investigate": 49, "Develop": 7}.
- Opportunity types: {"None needed now": 12, "Deeper capability: AI assistance": 3, "Unclear": 10, "Efficiency: scheduling instead of manual upload": 18, "Deeper capability: results review": 23, "Adjacent workflow: run the manual tests in True Platform": 5, "Recovery of established adoption": 9}.

## 6. Journeys

Six progressive journey designs for LimoLink, FOCUS Broadband, Safe-Guard, ACMA, Farm Bureau and Asia Commercial Bank are in the review page. No email was rendered.

## Blockers

- B1 Stage-definition conflict (WATU stage vs ladder, sticky stage) (owner: Linh)
- B2 AI setting and add-on ownership exist only on the admin page (owner: Linh or an authorized feed)
- B3 Failure threshold for AS05 is a business decision (owner: Linh)
- B4 Per-feature view events are merged (Reports, Dashboards, Trends) (owner: Data team)
- B5 Jira, Azure DevOps, Release and Sprint use are not observable; only configuration is (owner: Product data)
- B6 Failures cannot be split into test and infrastructure; no stopped status exists (owner: Data team)
- B7 Official weekly flag fires below 15 raw usetime for 21 user-weeks; the rule is not stored (owner: Data team)
- B8 Scan counts differ from user-level counts for 5 accounts (residual 1 to 5 users) (owner: Linh to approve a user-grain re-run of the scan query)
- B9 Five True Manual accounts show large Studio or KRE execution; Studio entitlement and upload are unverified (owner: Linh (admin page))
- B10 Test case maintenance is not observable (no updated_at) (owner: Data team)
