# Customer Strategy Library v2: business validation (shadow)

Date 2026-12-05. Aggregates only: no emails, no user ids, no customer text. Nothing sent. No production authorization.

## Populations

- 78 participation accounts sit inside 99 Adopting EV07 accounts (21 Adopting only); 80 Operating accounts are separate; 179 in total.

## Decisions (179)

- All: {"Develop": 61, "Investigate": 74, "Hold": 5, "Monitor": 31, "Verify": 8}.
- Participation 78: {"Develop": 49, "Investigate": 28, "Verify": 1}. Adopting 99: {"Develop": 50, "Investigate": 34, "Hold": 5, "Monitor": 9, "Verify": 1}. Operating 80: {"Develop": 11, "Investigate": 40, "Monitor": 22, "Verify": 7}.
- Objectives: Adopting {"establish_develop": 61, "recover": 32, "advance": 6}; Operating {"recover": 18, "optimize": 17, "sustain": 30, "expand": 15}.
- Recovery signals preserved: 26 of 26. Changed from v3: 83. Send eligible: 0.

## Reconciliation matrix

- {"APPROVED": 22, "PROPOSED-SHADOW": 5, "UNRESOLVED": 2}.

## Representative cases

- LimoLink: spec Verify / Develop; engine Develop / establish_develop; differs, flagged for business decision.
- FOCUS Broadband: spec Investigate / Recover; engine Investigate / recover; matches.
- Safe - Guard Products International: spec Conditional Develop / Recover; engine Investigate / recover; differs, flagged for business decision.
- ACMA: spec Conditional Develop / Establish; engine Develop / establish_develop; matches.
- Farm Bureau Insurance of Michigan: spec Investigate; engine Investigate / recover; matches.
- Asia Commercial Bank: spec Conditional Develop / Develop + Recover; engine Develop / establish_develop; matches.
- American Board of Pediatrics: spec Investigate / Optimize; engine Investigate / recover; matches.
- Nicus Software: spec Investigate / Expand; engine Investigate / expand; matches.
- AAOS: spec Monitor / Sustain; engine Monitor / sustain; matches.
- Aurora Parts: spec Investigate / Recover; engine Investigate / recover; matches.
- Deepen: Insufficient evidence. Eighteen stable accounts show an established review workflow, but none shows a complementary need (a trend question, tags in use, a release scope or a requirement workflow). Usage of one view family does not show a need for the next.

## Acceptance (synthetic)

- 38 Pass, 0 Fail, 0 Not Validated (26 acceptance, 12 extra).

## Blockers

- B1 Stage definition conflict (owner: Linh decision)
- B2 AI and add-on entitlement is only on the admin page (owner: Admin source)
- B3 No universal failure threshold (owner: Linh approval before production)
- B4 Report and dashboard events are merged (owner: Data team)
- B5 Jira, Azure DevOps, release and sprint use is not observable (owner: Product data)
- B6 Failure type and stopped status are unknown (owner: Data team)
- B7 Weekly flag rule versus raw count (owner: Data team confirmation)
- B8 Residual scan discrepancies (owner: Linh approves a user-grain rerun)
- B9 True Manual accounts with external Studio or KRE (owner: Admin source)
- B10 Maintenance evidence: no updated_at (owner: Data team)
- D01 Official Operating Action List (owner: Linh)
- D02 Feature links, availability and prerequisites not all verified (owner: Product data)
- D03 Meaningful-progress predicates (owner: Linh and Data team)
- D04 Operating decline threshold (owner: Linh approval)
- D05 Operating follow-up limit and cooldown (owner: Linh decision)
- D06 Telemetry latency (owner: Data team)
- D07 P01 licence allocation: unassigned capacity is not stored (owner: Admin source)
- D08 User-level Operating evidence (owner: Linh approves retrieval)
- D09 Send history, reply, bounce, case owner, arbitration and authorization inputs (owner: Linh)
- D10 Evidence ids and eight-section profile are not stored per fact (owner: Data team)
- D11 Regression baseline for check_adopting_acceptance semantic counts (owner: Linh)
- D12 Deepen has no evidenced case (owner: Data team and Linh)
- D13 Cloud copy and device copy of the repository have diverged (owner: Linh)
