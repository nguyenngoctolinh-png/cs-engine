# Journey transition matrix (New Account, shadow)

Generated from `programs/journey_transitions.json` by `scripts/check_journey.py --write`. Do not edit by hand.

Rules are evaluated top to bottom; the first true condition decides. Limits: 3 consecutive follow-ups, 6 proactive emails in total (never reset), one email per recipient per 7 days.

| Rule | Condition | Decision | Email | Target | Consecutive counter | Total counter | Reason | Spec |
|---|---|---|---|---|---|---|---|---|
| T01 | unsupported_family | Hold | none | none | keep | keep | Out of scope: only New Account and Individual journeys are handled by this engine | Linh 3 Dec 2026 |
| T02 | suppressed | Suppress | none | none | keep | keep | Opt-out, bounce or no-reply address: prohibited by a rule, never interchangeable with Hold | OB-021, OB-137 |
| T03 | human_reply | Pause | none | none | keep | keep | Unresolved human reply pauses account-level proactive outreach; handle it, then reassess | OB-020, OB-137 |
| T04 | customer_waiting | Hold | none | none | keep | keep | Customer waiting for Katalon (or case in progress): answer before any proactive email | OB-018, OB-134 |
| T05 | journey_closed | Close | none | none | keep | keep | Journey already closed; never auto-restart | OB-114 |
| T06 | completed | Close | none | none | keep | keep | All four milestones achieved: close outreach, keep eligible monitoring | OB-114 |
| T07 | deadline_reached | Close | none | none | keep | keep | Customer achievement deadline reached: close the proactive sequence, record remaining milestones | OB-112, OB-114 |
| T08 | total_cap_reached | Close | none | none | keep | keep | Six proactive emails sent: close; the total counter is never reset and progress after the limit does not allow another email | OB-104, OB-108 |
| T18 | individual_cap_reached | Close | none | none | keep | keep | Individual journey limit reached: one initial plus at most two follow-ups | OB-105 |
| T09 | insufficient_evidence | Hold | none | none | keep | keep | Progress cannot be reliably assessed: Hold and validate evidence; missing evidence is never inactivity | OB-052, OB-120 |
| T20 | individual_progress_undefined | Hold | none | none | keep | keep | Progress handling for an individual journey is not defined (OB-123 defines FU1 and FU2 only): Hold and validate | OB-123 |
| T10 | rate_limited | Hold | none | none | keep | keep | At most one proactive email per recipient in a rolling 7 days: Hold until the gap has passed | OB-106 |
| T11 | achieved | Send | milestone | next | reset | increment | Milestone achieved: next eligible milestone; consecutive follow-up counter resets, total does not | OB-101, OB-117 |
| T12 | progressing | Send | milestone_guidance | same | reset | increment | Meaningful progress: acknowledge it and guide the remaining actions; the discovery sequence stops | OB-117, OB-118 |
| T13 | discovery_exhausted | Close | none | none | keep | keep | Three consecutive follow-ups without meaningful progress: close; record Adoption Intent Unknown | OB-103, OB-056 |
| T14 | stalled_or_not_engaged_fu1 | Send | FU1 | same | increment | increment | No meaningful progress: first follow-up addresses the barrier and enables the action | OB-053 |
| T15 | stalled_or_not_engaged_fu2 | Send | FU2 | same | increment | increment | Still no meaningful progress: second follow-up shows product value and asks about expectations | OB-054 |
| T16 | stalled_or_not_engaged_fu3 | Send | FU3 | same | increment | increment | Still no meaningful progress: third follow-up asks about adoption intent | OB-055 |
| T17 | no_new_value | Hold | none | none | keep | keep | Every email must add new customer value; nothing new is available, so nothing is sent | Linh 3 Dec 2026 |

Follow-ups: FU1 Address the barrier and enable the action (OB-053); FU2 Show product value and discover expectations (OB-054); FU3 Clarify adoption intent (OB-055).
Initial Adoption Failure (Not Engaged) and Milestone Progression Failure (Stalled) personalise follow-up content; they are not email types.
