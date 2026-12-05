# Strategy review v2: evidence and decision integrity (shadow, 5 Dec 2026)

Aggregates only. Customer detail is in the standalone review page (not committed). Nothing sent, no engine rule, threshold or template changed.

## 1. Metric reconciliation
- 15 differences in users needed: the review read qualified users from `scan_adopting us[2]` (distinct users at 15 in any of 4 weeks). The engine reads `step_check at_15` (flagged users, last full week 23-29 Nov). Engine arithmetic is right in all 78.
- 24 differences in required users: the threshold is floor(50% of purchased seats)+1 (signals.md). 23 accounts have assigned below purchased, 1 has more. Threshold unchanged; stage conflict stays in `definitions/stage_lens_conflict.md`.
- 11 vs 18 eligible candidate accounts: 11 Adopting + 7 Operating Deepen = 18.
- Five separate measures are now shown: purchased, assigned, verified access, recently active, weekly qualified, sustained. No user is called 'activated' from counted actions.
- 5 accounts differ between the official weekly flag and the counted-actions evidence; the flag stays authoritative.

## 2. Participation (P01-P06)
- Primary: {'P03': 57, 'P04': 15, 'P05': 6}. Also supported: {'P02': 31, 'P05': 39, 'P06': 26, 'P03': 17, 'P04': 15}.
- Owner, target participants and email recipients are separate fields. Recipients are never the target and are not named.
- `closes_gap_alone` is replaced by potential contribution (upper bound) plus remaining requirements. A single counted action never means weekly qualification.
- P02 access check applies to 31 accounts where some licensed users lack a project role (step c). P01 seat allocation is supported for 0 accounts.
- Per-user evidence exists for six case accounts only (44 users, Genie read-only, 5 Dec).

## 3. Capability completion
- Levels: Unknown, Previously Observed, Recently Used, Established, Sustained, with capability-specific evidence rules.
- AS08: 26 accounts were Complete from one catalog signal. Review: AI level {'Recently Used': 9, 'Established': 3, 'Previously Observed': 14}; proposed status {'In progress': 12, 'Previously observed only': 14}. 14 have no AI action in 4 weeks.
- Report and Trends views are one merged action, so completion is capped at Recently Used until a per-feature event exists.
- Four journeys (Farm Bureau, ACMA, Hercules, Megacable): one step each recommends a previously observed capability; each is valid only as a new-participant reason, now explicit.

## 4. Entitlement
- Five gates, each Verified, Denied or Unknown. No account is Denied: the warehouse can miss add-ons, so absence is Unknown.
- Verified: core product availability (docs, 5 Dec), True Platform package line, live seats and project roles for six accounts. Unknown: AI setting, add-ons, Jira or ADO, Release or Sprint.

## 5. Evidence to decision rules
- Availability register: validated, not consumed. Reading it clears availability for 41 of 54 availability-blocked Operating pairs.
- EV07 failure evidence: retrieved for 99 Adopting accounts, not consumed (threshold is a business decision). SKIPPED reconciled without rewriting history.
- Operating pairs: 78 blocked; completion signal missing for 60, prerequisite 3; 61 still blocked after the register. No Optimize or Expand forced.

## Remaining genuine blockers
Stage-definition conflict, admin-page entitlement (AI, add-ons), AS05 failure threshold, per-user pull for the other 72 accounts, merged view events, Operating feature signals, Jira/ADO and Release or Sprint connection.
