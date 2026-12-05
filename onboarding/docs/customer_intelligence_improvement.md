# Customer Intelligence: evidence resolution and content readiness (shadow)

Date 5 Dec 2026. Nothing was sent, published, enabled, access-expanded or committed. Account-level tables stay in `out/latest` (git-ignored).

## 1. Customer-facing wording policy
Emails use the customer's objective and a practical action, never a catalog name. Wording lives in `programs/customer_wording.json`. Each feature carries headline, outcome, action, navigation, follow-ups and a docs validation block.

- Analytics & Trends: "Understand your team's testing outcomes". Home > Analytics & Trends, project scope, default past four weeks.
- Test results reports: "Get more insights from your existing test results". Analytics > Reports > Test Results Analysis.
- Live Monitor, Analytics, Trends and Deep Reports are never offered together unless they serve one objective.
- Held: Release Health (needs a release or sprint in Plan, not observable) and Live Monitor (no documented click path).
- Nine of the ten previously held accounts are now Content Ready. One stays held on the Release Health precondition.

## 2. Shared reporting for True Manual
The purchased product is never reclassified. Shared reporting is documented, entitlement stays unknown at account and user level, and historical use is a separate observation. Manual-specific features are never recommended from automated results. The True Manual population (64 in scope) is now 45 Participation, 10 Both and 9 None.

## 3. Evidence work
- EV01: 15 unverified capabilities re-checked against Katalon Docs on 5 Dec 2026. 13 established with prerequisites, one partial (Test Execution Cloud established, Production Insights has no page), one unverified (manual run scheduling has no UI page, only an MCP tool). See `out/latest/evidence_validation_register.json`.
- EV02 to EV11: signals, roles, prerequisites, Jira/ADO needs, product knowledge and aliases recorded in the register. Jira/ADO connection state is not observable for most accounts, so linkage and defect capabilities keep that prerequisite.

## 4. Execution data integrity
Eight accounts differed. Genie re-ran the original grain. No duplicates, no NULL status. A seventh status, SKIPPED, was missing from the first pull, and the residual equals the SKIPPED count in all eight. Nothing was corrected silently. Test-result level counts were not queried because the source is execution grain.

## 5. Small-population decline (experimental)
Absolute and relative user loss, continuity, seat change, interruption and data completeness are weighed. States: decline, investigate, watch, stable, unassessed. Of 19 assessed by this path: 2 decline, 3 watch, 14 stable. 7 stay unassessed.

## 6. Backtest
Thresholds 20, 30 and 50 percent with persistence of one to three weeks are in the Evidence audit tab (Backtest views): triggered counts, rule overlap, recovery versus continued decline, invalid baselines and timelines. Rules R1 2, R2 1, R3 5, no overlap. Expectation changes and their reasons are in `programs/expectation_changes.json`.

## 7. Participation to Capability continuity
When participation succeeds the workflow is reassessed and the same journey continues. Counters, deadlines and history are kept, and no new intervention resets the email allowance. With no capability opportunity the journey continues participation guidance or closes and monitors.

## 8. Results (99 Adopting, 80 Operating)
| Lane | Accounts |
|---|---|
| Participation only | 67 |
| Capability only | 0 |
| Both | 11 |
| Verify | 19 |
| Investigate | 2 |
| Content Ready | 77 |
| Send Eligible | 0 |

Operating modes: Sustain 18, Unassessed 39, Recover 10, Deepen 7, Watch 6.

## 9. Remaining genuine blockers
1. Live Monitor: product confirmation or a UI check of the click path.
2. Release Health: a release or sprint in Plan cannot be observed.
3. Manual run scheduling UI and Production Insights: no documentation page.
4. Account and user entitlement for shared reporting: admin page not read.
