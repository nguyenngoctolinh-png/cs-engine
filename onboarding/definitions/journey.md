# Journey continuity (New Account, shadow mode) — Phase 3, Linh 3 Dec 2026

Scope: New Account only. Shadow: decisions are simulated, nothing is sent, no sending history is written. Code: `scripts/journey_engine.py`; matrix: `programs/journey_transitions.json` (authoritative) rendered in `definitions/journey_matrix.md`; flowchart: `definitions/journey_flow.mmd` (and `.svg`); tests: `scripts/check_journey.py` (part of `run_checks.py`).

## The five questions the engine answers
1. What did the previous email recommend? `emails[].recommended_steps`, `content_keys`.
2. What outcome was expected? `emails[].expected_evidence` (step, evidence source, completion criterion).
3. What changed since? `assess()` compares baseline step statuses and progress indicators with the current snapshot (`observed_changes`).
4. Which recommended actions remain open? Rows of the assessment whose class is not completed.
5. What should the next email say and why? `decide()` picks the email by the matrix; `content_plan()` lists what it inherits, acknowledges, drops and adds.

## Stored context (git-ignored: `out/shadow/journeys.json`)
Journey id (hash of the account id, no raw id), email ids, family, program, shadow flag, deadline, counters (consecutive follow-ups, total proactive), evidence watermark, barrier / expectation / intent codes, next decision, and per email: type, status (`preview` or `sent`), timestamp and its kind (`actual` or `simulated`), target milestone, recommended step ids, expected evidence references, baseline statuses and indicators, content keys (identifiers, never text), observed changes. Never stored: email bodies, subjects, recipients, personal names. `journey_engine.lint()` rejects those keys and address-like strings; a `sent` email must be `simulated`.

## Progress assessment
- Achieved: the milestone proof is satisfied.
- Progressing: a recommended step moved Missing to Done while the reliable watermark advanced, Unknown moved to Done with reliable event time after the baseline, or a measurable indicator rose toward its target.
- Stalled: reliable evidence, relevant activity after the baseline, no progress.
- Not Engaged: reliable evidence, every recommended step observable at baseline and now, no relevant activity. Unrelated activity is ignored.
- Insufficient Evidence: the watermark did not advance, evidence is incomplete, or any recommended step cannot be observed. Missing evidence is never inactivity; Unknown to Done without timing is not progress.

## Content continuity
Every sent email must add at least one new content key (otherwise T17 Hold). A guidance email keeps the open steps of the milestone's own recommendation (not only the single action an FU carried) and acknowledges observed progress (`ack:` keys). FU1 carries one open action plus enablement; FU2 asks the expectation question and shows a specific outcome (a recorded demo only when an approved video exists, OB-019c); FU3 only asks the intent question. Initial Adoption Failure (Not Engaged) and Milestone Progression Failure (Stalled) personalise follow-ups; they are not email types.

## Counters
Progress or an achieved milestone resets only the consecutive follow-up counter. The total counter (cap 6, OB-104) is never reset; progress after the limit does not allow email 7. Three consecutive follow-ups without progress close the discovery sequence with Adoption Intent Unknown (OB-056).

## Known limits
- Meaningful-progress criteria per milestone are still Open (OB-119): partial progress uses explicit indicators supplied by the snapshot, none are invented.
- Telemetry latency per source is not validated (OB-121): the watermark is supplied; no fixed day offset.
- Human replies, case state and suppression are inputs to the engine; Gmail stays read-only and no reader exists yet.
- FU2 demo video needs an approved video; product links and videos remain the documented dependencies.
- Every post-baseline event in the tests is simulated; non-baseline accounts are synthetic clones of real routes.

## Journey preview board (Phase 4)
`scripts/journey_sim.py` simulates eight scenarios on the engine; `scripts/build_journey_board.py` renders every email with the approved layout (`board_template.html` `EMJ`, text slots in `programs/model.json` `email.journey`) into `out/latest/journey_board.html` (local, git-ignored); `scripts/check_journey_board.py` validates decision continuity, rendered content continuity, content quality and communication control per scenario. Follow-up and guidance emails omit tiles, hook, milestone value and the sentence "You reach milestone N when": numbers after the baseline are simulated, so the board never shows them. The individual journey (T18, T20) is synthetic: one initial and at most two follow-ups; progress handling for an individual is undefined (OB-123) and holds.
Limits: the account cap is 6 (OB-104); the individual cap is 3 (OB-105). Assumed partial-progress indicator (S5): users added to the project, simulated, not production telemetry.

## Finalization notes

- Account journey: at most 6 proactive emails in total, 3 consecutive follow-ups without progress, 7 days between proactive emails to one recipient across journeys. Progress resets only the consecutive counter.
- Individual journey: one initial email plus two follow-ups. FU1 covers personal usage barriers, FU2 covers personal value, expectations and adoption intent. There is no FU3.
- Boundary scenario S9 proves email 6 is allowed, email 7 is blocked, and progress after the limit does not allow another email.
- Hold, Pause, Suppress and Close scenarios with no customer email classify content quality and content continuity as Not Applicable, while prohibited outreach is still tested.
