# Strategy library v2: remaining dependency and blocker register (shadow)

Date 2026-12-05. Missing evidence is never treated as cleared.

## B1 Stage definition conflict

- Handling: Stage and thresholds preserved; health and objective kept separate
- Owner: Linh decision
- Affected: all 179 accounts carry unchanged stage
- Capabilities: none
- Decisions affected: advance objective for 6 Adopting accounts
- Evidence required: Linh decision on the stage definition
- Type: decision

## B2 AI and add-on entitlement is only on the admin page

- Handling: Unknown blocks AI-dependent steps only
- Owner: Admin source
- Affected: no account has task-specific AI value evidenced, so no AI step is selectable for any of the 179 accounts
- Capabilities: AS08-PLAN, AS08-RUN, AS09, TestCloud steps of AS10
- Decisions affected: no AI step can be Develop
- Evidence required: admin-page AI setting and TestCloud type per account
- Type: evidence

## B3 No universal failure threshold

- Handling: Descriptive criteria only; failure investigation never selected
- Owner: Linh approval before production
- Affected: 22 accounts have a failure pattern that stays Investigate
- Capabilities: AS05
- Decisions affected: AS05 stays a hypothesis
- Evidence required: approved descriptive policy and failure type
- Type: decision

## B4 Report and dashboard events are merged

- Handling: Family-level only; never feature completion
- Owner: Data team
- Affected: 59 accounts show the quality-trend guard
- Capabilities: AS04-QTA, AS04-SRR completion
- Decisions affected: Deepen cannot be evidenced
- Evidence required: separate events per report type
- Type: evidence

## B5 Jira, Azure DevOps, release and sprint use is not observable

- Handling: Configuration is not usage
- Owner: Product data
- Affected: 52 accounts show the configured-integration guard
- Capabilities: AS06, AS07, AS05 integration step
- Decisions affected: no requirement or release step selected
- Evidence required: usage events for each integration
- Type: evidence

## B6 Failure type and stopped status are unknown

- Handling: Test failure versus infrastructure stays unknown
- Owner: Data team
- Affected: accounts with repeated failures (see B3)
- Capabilities: AS05, AS10-INVESTIGATE
- Decisions affected: investigation only
- Evidence required: failure type and stopped status per result
- Type: evidence

## B7 Weekly flag rule versus raw count

- Handling: Official flag and raw count kept apart
- Owner: Data team confirmation
- Affected: participation accounts where the flag fires below 15 raw usetime (see v3 reconciliation)
- Capabilities: none
- Decisions affected: health reading only
- Evidence required: data team confirmation of the flag rule
- Type: evidence

## B8 Residual scan discrepancies

- Handling: Evidence integrity Unknown for those accounts
- Owner: Linh approves a user-grain rerun
- Affected: 40 accounts have an unknown evidence-integrity gate (includes residual scan counts and upload versus execution grain)
- Capabilities: AS04 steps
- Decisions affected: Verify instead of Develop
- Evidence required: user-grain rerun for the five residual accounts; reconciliation of uploads and executions
- Type: approval

## B9 True Manual accounts with external Studio or KRE

- Handling: Entitlement and upload verified through an authorized admin source
- Owner: Admin source
- Affected: five True Manual accounts (v3 count; the cloud facts mark many more as external-only, so the five are not re-derived here)
- Capabilities: AS02-TM, AS04-SRR
- Decisions affected: Investigate; manual expansion needs verified intent
- Evidence required: entitlement and upload path
- Type: evidence

## B10 Maintenance evidence: no updated_at

- Handling: AS03 never selected
- Owner: Data team
- Affected: all accounts (AS03 not_met)
- Capabilities: AS03-TM
- Decisions affected: none selectable
- Evidence required: updated_at on test cases
- Type: evidence

## D01 Official Operating Action List

- Handling: Not invented; Operating actions stay proposed
- Owner: Linh
- Affected: 80 Operating accounts
- Capabilities: O02-O04 actions
- Decisions affected: Operating Develop is shadow only
- Evidence required: the approved list
- Type: decision

## D02 Feature links, availability and prerequisites not all verified

- Handling: Unmapped or blocked steps cannot be selected
- Owner: Product data
- Affected: 1 unmapped and 8 blocked steps in the library
- Capabilities: see the validation register
- Decisions affected: availability gate Unknown for those steps
- Evidence required: catalog confirmation per step
- Type: evidence

## D03 Meaningful-progress predicates

- Handling: Only completion evidence in the library is used; partial progress is not defined for most steps
- Owner: Linh and Data team
- Affected: all journeys
- Capabilities: all steps
- Decisions affected: Continue versus Follow-up
- Evidence required: approved predicates per step
- Type: decision

## D04 Operating decline threshold

- Handling: Experimental setting only (30 percent, two weeks)
- Owner: Linh approval
- Affected: 18 Operating accounts in the recover objective
- Capabilities: none
- Decisions affected: Investigate for recovery
- Evidence required: approved threshold and stability window
- Type: decision

## D05 Operating follow-up limit and cooldown

- Handling: Two follow-ups and 30-day cooldown kept proposed
- Owner: Linh decision
- Affected: 80 Operating accounts
- Capabilities: none
- Decisions affected: Operating communication preview
- Evidence required: approval of the Operating policy
- Type: decision

## D06 Telemetry latency

- Handling: Freshness gate holds stale evidence
- Owner: Data team
- Affected: any account at release time
- Capabilities: none
- Decisions affected: Hold on stale evidence
- Evidence required: watermark per source
- Type: evidence

## D07 P01 licence allocation: unassigned capacity is not stored

- Handling: P01 not assessed
- Owner: Admin source
- Affected: all participation accounts
- Capabilities: P01
- Decisions affected: none selectable
- Evidence required: unassigned licence capacity and intended users
- Type: evidence

## D08 User-level Operating evidence

- Handling: Operating account-level coverage does not show target-user readiness
- Owner: Linh approves retrieval
- Affected: 80 Operating accounts
- Capabilities: all
- Decisions affected: Operating user entitlement gate stays Unknown, so Develop is conditional
- Evidence required: user-level Operating retrieval
- Type: approval

## D09 Send history, reply, bounce, case owner, arbitration and authorization inputs

- Handling: Release gates evaluate only at release; no production authorization
- Owner: Linh
- Affected: all accounts
- Capabilities: none
- Decisions affected: release_eligibility false for all 179
- Evidence required: historical send coverage and production authorization record
- Type: approval

## D10 Evidence ids and eight-section profile are not stored per fact

- Handling: Source, grain and window kept through the coverage register
- Owner: Data team
- Affected: all accounts
- Capabilities: none
- Decisions affected: evidence integrity cannot cite a fact id
- Evidence required: evidence store with ids
- Type: evidence

## D11 Regression baseline for check_adopting_acceptance semantic counts

- Handling: Counts V5 9, V15 9, V14 50 are reported as existing lines, not as a baseline comparison
- Owner: Linh
- Affected: regression report only
- Capabilities: none
- Decisions affected: none
- Evidence required: a stored baseline
- Type: evidence

## D12 Deepen has no evidenced case

- Handling: Reported as insufficient evidence with near-misses
- Owner: Data team and Linh
- Affected: 18 stable Operating accounts with established review
- Capabilities: AS04-QTA
- Decisions affected: none selected
- Evidence required: feature-level use at user grain and a stated or verified quality question
- Type: evidence

## D13 Cloud copy and device copy of the repository have diverged

- Handling: Sync adds only new v2 files; no divergent file is overwritten
- Owner: Linh
- Affected: ops_flow.py, ops_history.py, ops_scenarios.py differ; ops_reconcile_sent.py exists only on the device
- Capabilities: none
- Decisions affected: regression results on the device may differ from the cloud
- Evidence required: decide which copy is current, then reconcile
- Type: decision
