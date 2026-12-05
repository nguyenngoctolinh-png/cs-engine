# Adoption & Operating engine: implementation report (shadow)

Date 4 Dec 2026. Inputs: `spec/adoption_operating_playbook_v1.md` and the Onboarding Technical Design. Nothing was sent, published, enabled or committed. Real ledger holds no confirmed send.

## Phase results

| Phase | Implemented | Validated | Blocked or open | Next phase |
|---|---|---|---|---|
| 1 Reconciliation | 43 rows with verified source references (14 Reusable, 13 Extend, 9 Missing, 5 Blocked, 2 Conflict) | Every cited file and symbol is read by the script | Operating cadence and FU3 are reported as conflicts, not resolved; Operating Action List and stage lens stay open | Proceeded |
| 2 Catalog and library | 43 capabilities, 24 bundles, 28 relationships, 10 strategies, 40 steps; weekly catalog diff | 61 of 61 entries match the Playbook; 28 of 28 relationships traced to exact quotes; bundles: 16 valid, 6 with limits, 2 need correction | 10 entries blocked by knowledge; two capabilities missing from the catalog; link and video defects (D11, D12) | Proceeded |
| 3 Customer profile and strategy | Profile with five evidence classes, workflow maturity W0 to W2, need decision, gates, experimental ranking, all ten strategies | Gate, tie, no-strategy and entitlement tests pass | W3 and W4 need external or outcome evidence (D08) | Proceeded |
| 4 Progression | Pure progression function, `STRATEGY_DECISION` record, replacement keeps journey, counters and deadline | AC01 to AC18 and 16 extra scenarios: 34 of 34 pass | None | Proceeded |
| 5 Portfolio, rendering, acceptance | 99 Adopting and 80 Operating accounts evaluated and persisted; email paths; board section | Full regression RC 0; strategy check 42 of 42; browser check clean | Most accounts are Verify or Investigate for lack of feature-level evidence | Complete in shadow |

## Portfolio result (evidence of 3 Dec 2026)

Adopting 99 accounts: 12 Recommend, 70 Verify, 17 Investigate. All 12 recommendations are AS04 step S1 (review results), Member Gap, participation-first. Operating 80 accounts: 74 Sustain (monitor only), 6 Recover (investigation, no email). Readiness: Analysis Ready 179, Recommendation Ready 12, Content Ready 12, Send Eligible 0.

Historical baselines (109 Adopting, 91 Member, 8 Activity, 10 out of scope, 80 Operating) were used only for reconciliation: the current scan has 99 in scope; Operating matches 80.

Chapter 11 cases were re-evaluated on current evidence. Momentum 1005214, Merchants Fleet 1290458 and Cityway 1720444 keep their expected candidates but need evidence first (Verify). 1675257 stays Investigate or Verify. 1293947 and 1685894 are Recover investigations. 1398402 is Sustain; it is no longer flagged as newly Operating in the latest week. No case is send eligible.

## What the engine cannot do today

Feature-level completion is unknown for most account and feature pairs. AI setting is unknown for every account. Operating accounts have no feature-level usage, so Optimize and Expand are never selected from real data. Ranking weights, bundle relationships and the Operating policy are proposals. Full register: `docs/strategy_dependencies.md`.

## Source locations

Engine: `scripts/strategy_engine.py` (profile, need_adopting, gate_check, candidates, score, select, decide_adopting, decide_operating). Progression and record: `scripts/strategy_flow.py` (progression, persist, close_on_operating); `scripts/ops_ledger.py` (`STRATEGY_DECISION` type and folded `strategy` state). Emails: `scripts/strategy_email.py` (render, path, direction card). Portfolio: `scripts/strategy_portfolio.py`. Scenarios: `scripts/strategy_scenarios.py`. Diff: `scripts/strategy_catalog_diff.py`. Check: `scripts/check_strategy.py`. Libraries: `programs/capability_map.json`, `bundle_library.json`, `strategy_library.json`, `strategy_config.json` built by `scripts/strategy_build_libraries.py` and checked by `scripts/strategy_validate.py`. Board: `scripts/build_journey_board.py` injects `scripts/strategy_board.js` and `strategy_board.css` into the existing journey board. Pipeline: `scripts/run_checks.py`.

## Generated files (git-ignored output)

`out/latest/strategy_validation.json`, `strategy_reconciliation.json`, `strategy_scenarios.json`, `strategy_portfolio.json`, `strategy_board.json`, `strategy_catalog_diff.json`, `strategy_check.json`, `journey_board.html`. Ledger: `out/operational/ledger.jsonl` (179 strategy decisions), `ledger_strategy_synthetic.jsonl`, `strategy_catalog_baseline.json`. Reports: `docs/strategy_validation.md`, `docs/adoption_operating_reconciliation.md`, `docs/strategy_dependencies.md`.

## Verification

| Item | Result |
|---|---|
| Full regression `run_checks.py` | Pass (RC 0) |
| `check_strategy.py` | Pass, 42 of 42 |
| `check_operations.py` (existing) | Pass, 38 of 38 |
| Synthetic scenarios AC01 to AC18 plus extras | Pass, 34 of 34 |
| Restart and idempotency: portfolio re-run | Pass, 0 new events |
| Deterministic replay | Pass, same digest |
| Browser check (Chromium, desktop and 390 px) | Pass: no JavaScript error, 10 rows per page, right drawer, no horizontal scroll inside the new section |

Not validated: the older board sections still overflow horizontally at 390 px (existing behaviour, not changed). Visual review in Linh's own browser was not done. Qualified linguistic review does not apply (English only).

## Decisions needed from the business owner

Approve or change the Operating cadence (D05), the ranking weights and bundle relationships (D14), and name the official Operating Action List (D01) and the stage lens (D02). Production send, automation and publishing are not requested (D15).

## Post-implementation audit (4 Dec 2026)

Adopting moved from 12 Recommend / 70 Verify / 17 Investigate to 3 / 88 / 8. The earlier 12 included recommendations contradicted by evidence (result type) or missing communication guards. Operating Sustain was a false label: 73 of 80 are now Unassessed, 1 Deepen, 6 Recover. Weights and cadence affect no decision today. See `docs/strategy_audit.md`.
