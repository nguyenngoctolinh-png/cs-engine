# Customer strategy review (shadow)

Date 5 Dec 2026. Business-design review before further implementation. No engine rule, threshold or email template was changed. Nothing was sent, published, enabled or committed. Account-level material is in `out/latest/strategy_review.html` and `strategy_review.json` (git-ignored); this file holds aggregates only.

## 1. Layers kept apart
| Layer | Accounts |
|---|---|
| Accounts with at least one eligible strategy candidate | 18 |
| Engine recommendations | 85 |
| Content ready | 84 |
| Send eligible | 0 |
| Account-level entitlement verified | 0 |
| User-level entitlement verified | 0 |

Engine gates labelled pass mean no contrary evidence was found. They are not verification from the admin page.

## 2. Participation review (78 accounts)
Gap kinds: {'Member Gap: activation': 57, 'Member Gap: dormant usage': 15, 'Member Gap: approaching qualification': 6}. For each account the review shows package, seats, activated and qualified users, required users, gap, target population, roles and access, workflow, action, reasoning, expected behaviour and success evidence.

Findings:
- 17 actions cannot close the gap alone.
- Every action is one task for the team through one recipient. None targets a named inactive user or a team lead, and project role per user is unknown.
- 8 accounts have only admin-role members, so the inactive users are probably the admins; per-user activity is not joined to role.
- 6 accounts have no established workflow, so the action is a first task, not a way into existing work.
- An existing active user doing another feature action never counts as closing a gap.

## 3. Detailed profiles and strategy comparison
Twelve requested profiles (plus five more journey accounts) show entitlement, participation, assets, execution, reports, scheduling and integration, support and communication, and observed facts, supported inferences, hypotheses and unknowns. No hypothesis about customer need is stated because none is supported.

All ten Playbook strategies are assessed per account. Missing telemetry is separated from lack of need: a strategy at Verify is missing evidence, a strategy at Excluded has evidence of no fit. One account has no strategy evaluated because it has no established workflow. Only strategies with every gate passing are suitable; multiple candidates are not forced.

## 4. The eleven journeys
Each journey shows all emails with objective, audience, feature, reason, link to the previous step, value, expected behaviour, completion evidence, next step and follow-up, and the full rendered email. Email 1 is planned. Emails 2 and 3 are labelled conditional and simulated.

Order rule in the data: Test results reports come first when no use signal for them exists (Playbook step S1). Analytics & Trends comes first when reports already carry a use signal, then reports return as the shared-review step. Reasons to review:
- 4 of 11 journeys recommend a capability that already carries a use signal.
- Use signals are account-level and not dated to a window, so completed may mean old or single-user use.

## 5. Operating
Seven Deepen accounts have step, workflow and weekly-activity evidence in the review. 78 account-strategy pairs show entry evidence for Optimize (22 accounts) or Expand (12 accounts); all are blocked by {'availability not verified': 54, 'completion signal not pulled': 60, 'prerequisite not verified': 3} and none is a recommendation.

Why Optimize and Expand are absent: mainly missing evidence (no feature-level, failure or adjacent-need data for Operating accounts); partly the availability register not yet being read by the gate and partly thin product knowledge. A genuine lack of opportunity is not shown.

## 6. Evidence status
The review lists, for each of 17 evidence items, whether the requirement is documented, the source identified, the data retrieved, validated, mapped to a decision rule, and what is unavailable. Notable: the capability availability register and execution integrity data are retrieved and validated but not read by any rule; AI setting, requirement need, release need, Jira or ADO connection and browser or device need are unavailable.

Also noted: AS08 shows complete for 26 accounts from one capability signal while the AI setting is unknown.

## 7. Stop for business review
Decisions needed from the business owner: how a participation action should address inactive users and leads, whether a use signal without a window can mark a step complete, and what counts as account-level entitlement evidence.
