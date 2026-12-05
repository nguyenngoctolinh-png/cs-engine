# Strategy library v2: specification reconciliation matrix (shadow)

Date 2026-12-05. Status: APPROVED, PROPOSED-SHADOW or UNRESOLVED. Nothing here changes a production rule.

## R01 Existing approved safety, lifecycle, communication and recipient rules prevail

- Status: APPROVED
- Existing implementation: ops_guards.json, journey_transitions.json, ops_engine and ops_flow are unchanged
- Gap or conflict: none
- Required change: none; v2 is a pure decision layer that never sends
- Technical dependency: protected-file md5 baseline
- Validation method: AC26 compares 23 protected files; AC25 shows no send path

## R02 Separate lifecycle stage, health, objective, opportunity, decision and release eligibility

- Status: APPROVED
- Existing implementation: v1 engine returns outcome and mode only; stage is sticky in v3 data
- Gap or conflict: v1 has no separate objective or release_eligibility field
- Required change: strategy_v2.decide() returns all seven dimensions; v1 engine kept untouched
- Technical dependency: strategy_v2_portfolio facts
- Validation method: Portfolio rows carry every dimension; check_strategy_v2 asserts the keys

## R03 Decisions Develop, Investigate, Verify, Monitor, Hold

- Status: APPROVED
- Existing implementation: v1 vocabulary is Recommend, Verify, Investigate, No Recommendation
- Gap or conflict: vocabulary differs
- Required change: v2 vocabulary used in the v2 layer; v1 records are not rewritten; the comparison page maps both
- Technical dependency: none
- Validation method: Every portfolio decision is in the five-word set

## R04 A conditional Develop is not send eligibility

- Status: APPROVED
- Existing implementation: release_eligibility not modelled in v1 strategy output
- Gap or conflict: gap
- Required change: release_eligibility.eligible is always False; conditional flag kept as separate field
- Technical dependency: Release Agent guards
- Validation method: AC25 and portfolio release_eligible = 0

## R05 Preserve unresolved recovery signals independently of capability assessment

- Status: APPROVED
- Existing implementation: v3 enriched decision moved Recover into Monitor for accounts without a capability need
- Gap or conflict: v3 conflicts with the spec
- Required change: v2 keeps the signal and never lets a capability Monitor clear it
- Technical dependency: recovery signal definition (qualified then lapsed)
- Validation method: AC20; 26 of 26 signals preserved in the portfolio

## R06 Participation codes P01-P06 as conditional enablers or primary candidates

- Status: APPROVED
- Existing implementation: P01-P06 exist as pools in v3 user data
- Gap or conflict: P01 has no evidence source (unassigned capacity not stored)
- Required change: participation() derives P02-P06; P01 reported as unresolved dependency
- Technical dependency: licence allocation source for P01
- Validation method: AC05, AC06; blocker register item D07

## R07 Eight profile sections with evidence id, grain, window, watermark, freshness

- Status: PROPOSED-SHADOW
- Existing implementation: v3 coverage register holds source, grain, window, status
- Gap or conflict: profile sections are not stored as eight named sections; evidence id per fact is not stored
- Required change: facts keep source and grain through the v3 coverage register; the eight-section profile is reported as partial
- Technical dependency: evidence store with ids
- Validation method: Coverage tab; blocker item D10

## R08 Workflow maturity W0-W4

- Status: PROPOSED-SHADOW
- Existing implementation: v3 has review levels L0-L4 and Operating op_levels
- Gap or conflict: no W0-W4 field
- Required change: maturity not stored as a field; review levels used as evidence only; W4 never claimed
- Technical dependency: measured improvement baseline
- Validation method: No portfolio row claims W4

## R09 Select by profile, workflow, opportunity, all candidates, gates, select or abstain

- Status: APPROVED
- Existing implementation: v1 selection by need decision and eligibility
- Gap or conflict: v1 compares by strategy, not by variant
- Required change: decide() compares every variant, applies five selection and two release gates, may abstain
- Technical dependency: library v2
- Validation method: AC01-AC11; 179 portfolio decisions

## R10 Gate states Pass, Fail, Unknown, N/A with rationale; Unknown blocks the dependent step only

- Status: APPROVED
- Existing implementation: v1 gates are need-level
- Gap or conflict: step-level gates absent
- Required change: gates() returns state and reason per step; AC07 shows unrelated candidates continue
- Technical dependency: none
- Validation method: AC07, AC11, AC18

## R11 Experimental ranking weights 30/25/20/15/10

- Status: PROPOSED-SHADOW
- Existing implementation: strategy_config ranking: score only when every dimension has evidence
- Gap or conflict: no portfolio account has complete scorable evidence
- Required change: ranking not computed; candidates compared by qualitative rationale; weights not hardcoded as policy
- Technical dependency: scorable evidence for all five dimensions
- Validation method: Portfolio shows no score column

## R12 Retain AS01-AS10 and B01-B24; map exact catalog ids; PRE/COM/PRO/ALT/CON

- Status: APPROVED
- Existing implementation: v1 library AS01-AS10 generic S1-S4
- Gap or conflict: generic sequences
- Required change: strategy_library_v2.json with 18 variants and 69 steps, relation types, independent version 2.0.0
- Technical dependency: capability_map, strategy_validation
- Validation method: strategy_v2_validation register

## R13 Each arrow is logical progression, not a verified prerequisite

- Status: APPROVED
- Existing implementation: v1 treated order as sequence
- Gap or conflict: gap
- Required change: unverified PRE relations are demoted to PRO; verified PRE only where the catalog proves it
- Technical dependency: catalog prerequisites
- Validation method: Register: 7 verified PRE, 46 logical only

## R14 Each step has one objective, one primary action and at most two supporting capabilities

- Status: APPROVED
- Existing implementation: v1 steps carry several features
- Gap or conflict: gap
- Required change: library builder fails on a step with more than two supporting capabilities
- Technical dependency: none
- Validation method: Library validation finds no breach

## R15 Independent versions of Feature Catalog, Operating Action Catalog and Strategy Library

- Status: APPROVED
- Existing implementation: versions object in strategy_validation
- Gap or conflict: strategy library v2 had no version
- Required change: library v2 has its own version and sha256 and lists the catalog versions it depends on
- Technical dependency: none
- Validation method: Library _meta

## R16 Operating modes O01-O05 (Sustain, Optimize, Deepen, Expand, Recover)

- Status: PROPOSED-SHADOW
- Existing implementation: strategy_config.operating.modes lists the five modes
- Gap or conflict: none in naming
- Required change: objective values sustain, optimize, deepen, expand, recover map one to one
- Technical dependency: approved decline threshold
- Validation method: Portfolio objectives for the 80 Operating accounts

## R17 Decline thresholds remain experimental; no invented production threshold

- Status: UNRESOLVED
- Existing implementation: strategy_config: decline thresholds not defined; v3 uses a 30 percent, two-week experimental setting
- Gap or conflict: no approved threshold
- Required change: recover signal uses the experimental setting only and says so
- Technical dependency: Linh approval
- Validation method: Blocker item D04

## R18 Strategy steps are not email numbers

- Status: APPROVED
- Existing implementation: strategy_flow.progression separates strategy_position and communication_position
- Gap or conflict: none
- Required change: journeys keep strategy position and email number as separate fields
- Technical dependency: none
- Validation method: AC12, AC14

## R19 Skip completed steps; continue partial; FU1 to FU3 for no progress; unknown or stale holds

- Status: APPROVED
- Existing implementation: strategy_flow.progression
- Gap or conflict: none
- Required change: reused unchanged
- Technical dependency: none
- Validation method: AC12, AC13, AC14, AC17

## R20 Meaningful progress resets consecutive follow-ups only, not the total cap or deadline

- Status: APPROVED
- Existing implementation: ledger counters come from SEND_CONFIRMED only
- Gap or conflict: none
- Required change: reused unchanged
- Technical dependency: none
- Validation method: AC15, AC21

## R21 Adopting policy: 28 days, four proactive, seven-day recipient interval, three consecutive follow-ups, no reopen

- Status: APPROVED
- Existing implementation: ops_guards.json and ops_engine
- Gap or conflict: none
- Required change: none
- Technical dependency: none
- Validation method: AC16, AC19, AC24, B01-B03

## R22 Operating policy proposed: 42 days, four proactive, two consecutive follow-ups, 30-day cooldown

- Status: UNRESOLVED
- Existing implementation: strategy_config.operating: followups FU1 and FU2, marked proposed, not approved; Playbook 8.3 still mentions FU3 if allowed
- Gap or conflict: Playbook wording leaves FU3 open; spec and config say two
- Required change: keep two follow-ups, shadow only; the Playbook sentence is not changed here
- Technical dependency: Linh decision
- Validation method: B04; blocker item D05

## R23 Extend existing decision records and ledger, not a second ledger

- Status: APPROVED
- Existing implementation: ops_ledger tamper-evident ledger; strategy_flow.persist
- Gap or conflict: v2 fields are not yet persisted
- Required change: v2 outputs are shadow JSON; persistence uses the existing persist() on a synthetic ledger only; nothing is written to the real ledger
- Technical dependency: production authorization
- Validation method: AC23; real ledger untouched

## R24 Reuse the eight agents; no new agent or dashboard; only Content uses an LLM

- Status: APPROVED
- Existing implementation: eight logical agents documented
- Gap or conflict: none
- Required change: no agent added; v2 modules are pure functions callable by the Planner
- Technical dependency: none
- Validation method: Review page is a static shadow page like v3

## R25 Twenty-six acceptance tests, negative and boundary cases, Pass/Fail/Not Validated

- Status: APPROVED
- Existing implementation: AC01-AC18 in strategy_scenarios with different numbering
- Gap or conflict: numbering differs from the spec
- Required change: new AC01-AC26 in strategy_v2_scenarios; v1 scenarios kept and still run
- Technical dependency: none
- Validation method: Acceptance tab

## R26 Ten representative cases plus one Deepen case or insufficient evidence

- Status: PROPOSED-SHADOW
- Existing implementation: six journeys in v3
- Gap or conflict: four new cases; no Deepen case
- Required change: strategy_v2_journeys builds ten records; Deepen reported as insufficient evidence
- Technical dependency: feature-level Operating evidence
- Validation method: Business validation tab

## R27 Compare prior and new decisions with rationale, not target volume

- Status: APPROVED
- Existing implementation: v3 decisions stored
- Gap or conflict: none
- Required change: v3-to-v2 comparison with a reason for each change
- Technical dependency: none
- Validation method: Comparison tab: 83 changed rows with reasons

## R28 Do not render email templates; no new customer-facing email

- Status: APPROVED
- Existing implementation: no v2 email path
- Gap or conflict: none
- Required change: email_rendered is False on every journey
- Technical dependency: none
- Validation method: check_strategy_v2 asserts email_rendered false

## R29 Device sync with backup and checksum; no claim without a run

- Status: APPROVED
- Existing implementation: earlier syncs used backup and md5
- Gap or conflict: device holds 3 ops files that differ and 1 that is absent in the cloud copy
- Required change: sync adds only new v2 files and the run_checks change; divergent files are not overwritten
- Technical dependency: device availability
- Validation method: Sync report
