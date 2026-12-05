# Strategy library v2: acceptance report (synthetic scenarios)

Date 2026-12-05. Scenarios run on constructed facts and a private synthetic ledger. Full regression and device sync are reported in the hand-off note.

Summary: {"Pass": 38, "Fail": 0, "Not Validated": 0, "acceptance": 26, "extra": 12}.

| ID | Scenario | Result | Kind |
|---|---|---|---|
| AC01 | No relevant opportunity: Monitor, no message | Pass | acceptance |
| AC02 | Unknown evidence: Verify, never Develop | Pass | acceptance |
| AC03 | External CI already efficient: scheduling is not recommended | Pass | acceptance |
| AC04 | Drafts exist: review and publish, never create more | Pass | acceptance |
| AC05 | New participant on an existing capability: guidance for that participant only | Pass | acceptance |
| AC06 | Licence and role without activity: access Unknown, verify separately | Pass | acceptance |
| AC07 | AI setting unknown blocks only AI-dependent steps | Pass | acceptance |
| AC08 | Merged report and dashboard views are not feature completion | Pass | acceptance |
| AC09 | A configured integration is not active use | Pass | acceptance |
| AC10 | Repeated failures start an investigation, never a recommendation | Pass | acceptance |
| AC11 | Release scope unknown blocks the multi-project step | Pass | acceptance |
| AC12 | Completed steps are skipped on evidence | Pass | acceptance |
| AC13 | Partial progress continues the same step | Pass | acceptance |
| AC14 | No progress: FU1, FU2, FU3 stay on the same objective | Pass | acceptance |
| AC15 | Progress after a follow-up keeps the total cap of four | Pass | acceptance |
| AC16 | Cap or 28-day deadline closes the journey | Pass | acceptance |
| AC17 | Reply, case hold, suppression and deferral block outreach | Pass | acceptance |
| AC18 | An entitlement change invalidates dependent steps and holds the journey | Pass | acceptance |
| AC19 | Operating reached closes Adopting and it never reopens | Pass | acceptance |
| AC20 | A recovery signal survives a capability Monitor | Pass | acceptance |
| AC21 | A new release keeps counters, history and the deadline; no email on release | Pass | acceptance |
| AC22 | A baseline at a different grain prevents any outcome claim | Pass | acceptance |
| AC23 | Replay and restart write nothing twice and decide the same | Pass | acceptance |
| AC24 | A recipient who received mail under seven days ago holds a second journey | Pass | acceptance |
| AC25 | No production release without authorization | Pass | acceptance |
| AC26 | No regression to Onboarding and seat flows (protected files unchanged) | Pass | acceptance |
| N01 | Mutation: without lapse evidence the same account is no longer Verify | Pass | negative |
| N02 | Mutation: verified AI setting opens the AI entitlement gate | Pass | negative |
| N03 | Six single-signal patterns never select a recommendation | Pass | negative |
| B01 | Boundary: three sent allows FU3, four sent closes | Pass | boundary |
| B02 | Boundary: no fourth consecutive follow-up | Pass | boundary |
| B03 | Boundary: the 28th day is inside the window, the 29th is outside | Pass | boundary |
| B04 | Boundary: Operating limits are proposed, not approved (two consecutive follow-ups) | Pass | boundary |
| E01 | Evidence integrity: unreconciled counts prevent Develop | Pass | evidence |
| E02 | Evidence integrity: stale evidence holds | Pass | evidence |
| E03 | Evidence integrity: unstored draft counts are re-verified before release | Pass | evidence |
| E04 | Privacy: the synthetic ledger holds no address and verifies | Pass | evidence |
| X01 | A strategy change in the same journey keeps counters and history | Pass | replay |
