# Adoption & Operating engine: dependency and blocker register

Business decisions belong to the business owner. Claude reports the effect and keeps the engine in shadow. Nothing here authorizes a send.

| ID | Dependency or blocker | Owner | Effect today | Needed to proceed |
|---|---|---|---|---|
| D01 | Official versioned Operating Action List (the business weekly list) is not located | Business owner | Operating action mapping uses catalog 1.0.0 only; no action is invented | The list, with a version |
| D02 | Stage lens conflict: WATU lens versus milestone ladder is unresolved | Business owner | Both are shown; the engine reads the warehouse stage and resolves nothing | A decision recorded in definitions/stage_lens_conflict.md |
| D03 | Account and user entitlement, AI setting and TestCloud add-ons are only on the admin page | Linh | AI is unknown for every account; add-on strategies stay Verify | Admin-page check per account or an authorized feed |
| D04 | Source freshness and feature-level completion signals | Data owner | Most account and feature pairs are unknown, so most accounts are Verify or Investigate | Signals pulled per feature; watermarks per source |
| D05 | Operating cadence: 4 emails in 42 days, FU1-FU2, 30-day cooldown conflicts with the approved Adopting policy (28 days) | Business owner | Operating policy stays experimental and shadow only | Approval or a different policy |
| D06 | Operating decline thresholds and stability windows are not defined | Business owner | None applied; a colour change only triggers an investigation | Definitions after validation |
| D07 | Operating feature-level usage does not exist | Data owner | Optimize and Expand are never selected from real data | Feature usage for Operating accounts |
| D08 | External CI, Jira and Git evidence is unavailable | Integration owner | W3 and W4 are never assigned | Verified connected-workflow evidence |
| D09 | Support, reply and bounce feeds; full historical send coverage | Operations | Release guards stay unknown; history is partial | Feeds and a full history import |
| D10 | Qualified linguistic review for non-English packs | Localization owner | English only | Reviewed packs |
| D11 | Link and video fixes: TA-02 video is Drive-only; TA-11 and TA-15 video titles look mismatched; TM-07 and TM-08 have no documentation link | Content owner | Those entries cannot carry a customer link | Verified YouTube ids and documentation |
| D12 | Catalog corrections: B22 duplicates TC-02; B23 has no TC primary; capabilities REUSE_SUITES and REUSE_MANUAL_SUITES are missing; TM-14 covers only the AI variant; TM-03 merges two capabilities; TA-07 is counted with no action named | Product owner | Affected bundles carry limits or need correction | Catalog edits |
| D13 | Ten catalog entries have incomplete product knowledge | Product owner | They are never recommended | Knowledge completed |
| D14 | Ranking weights and bundle relationships are proposals | Business owner | Experimental score, shadow only; near ties investigate | Approval |
| D15 | Production send, automation and external publishing | Linh | Not requested; every send is blocked | Explicit authorization |

## Evidence audit register (4 Dec 2026)

Account-level detail is on the journey board (Evidence audit tab) and in `docs/strategy_audit.md` as aggregates. Ranking weights and Operating cadence changed no decision, so no approval is requested for them yet.

| ID | Missing evidence | Source | Status |
|---|---|---|---|
| EV01 | Release date or verified availability of catalog entries (43 of 88 empty) | Release notes on docs.katalon.com or product confirmation | Open: catalog owner |
| EV02 | Feature completion signals for unmapped capabilities | Pulls on existing usage tables | Open: data owner, no new access |
| EV07 | Pass and fail pull plus a business threshold | Existing execution tables; threshold is a business decision | Open |
| EV09 | Jira and ADO connected-workflow evidence | Source discovery | Open |
| EV05, EV06, EV12 | Customer-stated needs | Customer replies or interviews | Open: cannot be inferred |
| OP02 | Feature-level usage for Operating accounts | Same tables as Adopting, not yet pulled | Open |
| OP03 | Operating decline threshold | Business decision | Open |
| PL01 | Product line for True Manual accounts that only upload automated results | Program rule decision | Open |

Implemented in this audit: step-check workflow reconstruction, communication and support guards, result-type entry condition for manual capabilities, Operating Unassessed mode. No guard was weakened.


## Update 5 Dec 2026
EV01 re-checked: 13 of 15 formerly unverified capabilities are established from current docs, 1 partial, 1 unverified. Prerequisites (Jira or Azure DevOps, a Release or Sprint, requirement links) are recorded in `out/latest/evidence_validation_register.json`. Execution data integrity is resolved for all eight accounts (a seventh status, SKIPPED).
