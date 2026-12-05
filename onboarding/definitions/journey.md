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
Every sent email must add at least one new content key (otherwise T17 Hold). A guidance email keeps the open steps of the milestone's own recommendation (not only the single action an FU carried) and acknowledges observed progress (`ack:` keys). Follow-up content follows its own objective (redesign 4 Dec 2026, rules in `scripts/followup_content.py`, wording in `programs/model.json` email.journey.fu and email.journey.steps): FU1 is barrier discovery and enablement (opening linked to the previous email, progress line, the one carried action with role, links and videos, the other open topics, then a barrier question: the specific question only when the carried step is verified missing and the model has one, otherwise a simplified first move and an open question); FU2 is product value and expectation discovery (value of the carried action, a practical use case, the concise next action and what the customer will see, an expectation question; no checklist, no instruction video, a demonstration only when one is approved, OB-019c); FU3 is adoption intent clarification (names the one capability, one intent question, support stays available; silence is Adoption Intent Unknown, not rejection). The OB-054 and OB-055 question wording is superseded because it used a vague \"this\". Initial Adoption Failure (Not Engaged) and Milestone Progression Failure (Stalled) personalise follow-ups; they are not email types.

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

## Follow-up format (4 Dec 2026)
- Follow-ups keep the tiles (heading "Your team's recent activity", each tile states its own window), the four-milestone bar, the signature and the 350 word limit. The milestone card says CURRENT FOCUS, not THIS WEEK. Tiles are left out when no metric is available; nothing is invented.
- No follow-up asks an Account Admin to forward the email. A step that needs an Account Admin is addressed to an Account Admin and carries a role line.
- FU2 selects the value of the carried action (else the first open action of the current milestone), never automatically the next milestone's value.
- Journey Preview Board scenarios S10 to S17 render FU1 to FU3 for each program with milestone 1 to 4 in focus.

Follow-up content levels (Linh, 4 Dec 2026): each follow-up works at its own level, and the model keeps them as separate fields in `email.journey.steps` (action, head, improve, case) and `email.journey.capabilities` (name, gives). FU1 is the action level: the missing action, the responsible role, a tip, and the question "Is there anything preventing your team from [action]?". FU2 is the customer value level: the outcome (head), how the work improves, a realistic example, and the question "Is this the kind of result your team is hoping to achieve with Katalon?". FU3 is the capability level: the broader capability and what it gives the team, then "Would your team like to start [capability] now, or would this be more relevant at a later stage?". FU3 never asks intent for an isolated setup action. The individual journey ends at three emails, so its FU2 also carries the personal intent question. `check_journey_board.py` (levels, redundancy, milestone wording) enforces this.

Follow-up language (Linh, 4 Dec 2026): subjects, openings and examples are hand-written model fields, never action, outcome or capability names inserted into a template. Steps carry `s1` (FU1 subject), `s2` (FU2 subject), `lead` (FU2 opening), `improve` and `case`, both worded as possibilities; capabilities carry `s3` (FU3 subject) and `open` (FU3 opening). Progress reads "Your team has N of M actions in place". The To and CC header lines are labelled preview placeholders: the real recipients come from the recipient plan (`definitions/recipients.md`), not from the journey preview.

Language and cultural localization (Linh, 4 Dec 2026): the language layer (selection rules, locale mapping, cultural guidelines, glossary, packs, production gate) is specified in `definitions/localization.md`, summarised in spec section 7a. Packs: `programs/localization/`; checks: `scripts/check_localization.py` (run by `build_journey_board.py`); the Journey Preview Board has a language selector. Languages: en, fr-FR, es-ES, de-DE, nl-NL, zh-Hans, zh-Hant. Linguistic review is pending, so production sending stays English. Country never selects a language; no new data access.
