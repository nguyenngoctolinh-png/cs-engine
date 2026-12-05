# Strategy library v2: portfolio assessment and v3 to v2 comparison (shadow)

Date 2026-12-05. Decisions are compared with evidence and rationale, not with a target volume.

- Accounts: 179. Changed from v3: 83.
- Decisions: {"all": {"Develop": 61, "Investigate": 74, "Hold": 5, "Monitor": 31, "Verify": 8}, "participation_78": {"Develop": 49, "Investigate": 28, "Verify": 1}, "adopting_99": {"Develop": 50, "Investigate": 34, "Hold": 5, "Monitor": 9, "Verify": 1}, "operating_80": {"Develop": 11, "Investigate": 40, "Monitor": 22, "Verify": 7}}.
- Transitions: {"Develop -> Develop": 54, "Develop -> Investigate": 40, "Investigate -> Investigate": 26, "Develop -> Hold": 4, "Monitor -> Investigate": 8, "Investigate -> Develop": 5, "Investigate -> Monitor": 7, "Develop -> Monitor": 8, "Monitor -> Monitor": 16, "Develop -> Verify": 5, "Monitor -> Develop": 2, "Investigate -> Hold": 1, "Investigate -> Verify": 3}.

## Reasons for change

- guard: available results alone are not a review need: 16 accounts
- guard: existing cases or drafts do not justify creating more cases: 14 accounts
- guard: available results alone are not a review gap: 12 accounts
- recovery signal kept apart from the capability assessment (v3 cleared it when no capability opportunity was found): 7 accounts
- v2 rules: no actionable opportunity and no unresolved recovery signal: no proactive message: 7 accounts
- restriction blocks outreach: : 5 accounts
- a selection gate is Unknown: AS04-SRR: evidence_integrity Unknown: results reach True Platform only by upload while executions are reported elsewhere: uploads and execut: 5 accounts
- guard: zero schedules is not inefficiency: 4 accounts
- unknown gate stated explicitly: AS04-SRR: evidence_integrity Unknown: results reach True Platform only by upload while executions are reported elsewhere: 2 accounts
- participation or capability opportunity is evidenced: participation: one user holds all counted work among 8 licensed: relevant work is concentrated; conditional on the acces: 1 accounts
- participation or capability opportunity is evidenced: AS04-SRR passed every selection gate; open verifications before release: user_entitlement_permission: 1 accounts
- opportunity rests on a hypothesis: 0 users qualified earlier and lapsed, 1 acted only before the window: a previously observed workflow lapsed; the workflow itself is not veri: 1 accounts
- no actionable opportunity after the guards: 1 accounts
- participation or capability opportunity is evidenced: AS01-TM passed every selection gate; open verifications before release: user_entitlement_permission: 1 accounts
- v2 rules: AS04-SRR passed every selection gate; open verifications before release: user_entitlement_permission: 1 accounts
- participation or capability opportunity is evidenced: participation: 1 users act a little each week (1 to 14 counted actions): develop continuity inside the work they do; con: 1 accounts
- unknown gate stated explicitly: participation: 3 of 4 licensed users hold no project role: role, authentication and effective access are verified separa: 1 accounts
- v2 rules: hypothesis without discriminating evidence: AS04-SRR: results are available and nobody has reviewed them: whether review is relevant to this: 1 accounts
- participation or capability opportunity is evidenced: participation: 1 users with a role authenticated in 12 weeks and never acted: guide a first useful task for relevant par: 1 accounts
- v2 rules: AS01-TM passed every selection gate: 1 accounts
