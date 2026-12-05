# Evidence coverage and recommendation quality audit (shadow)

Date 4 Dec 2026. Nothing was sent, published, enabled or committed. Account-level tables are in `out/latest/strategy_audit.json` and on the journey board (git-ignored). This file holds aggregates only.

## 1. Old advisor versus strategy engine

Same cohort: True. Same scan date and week: True (scan 2026-12-03, week 20261123). The old advisor reported 86 Ready to recommend of 99 in scope. Any recommendation: a people lever (activate dormant users) with or without a feature. 62 of 86 were people levers only; 24 carried a selected feature and 15 of those were authorized

One feature strategy step passed every gate: package, entitlement, availability, prerequisites, knowledge, restrictions, link, with an entry condition that is observed

The two numbers count different objects. The old 86 is mostly a people-lever count; its comparable feature figure is the authorized features.

| Relation of the old result to the new decision | Accounts |
|---|---|
| Different object | 59 |
| Consistent | 16 |
| Old supported, evidence now missing | 14 |
| Old unsupported | 10 |

| Assessment of the new decision | Accounts |
|---|---|
| Evidence missing | 46 |
| Catalog metadata missing: availability date or send-time role check (gate is right, evidence is absent) | 39 |
| Supported by current evidence | 11 |
| New engine correct: communication guard | 3 |

## 2. Verify and Investigate by root dependency (Adopting, 88 accounts)

| Evidence ID | Dependency | Accounts affected | Unlocked by this alone | Resolvable without extra access | Implemented |
|---|---|---|---|---|---|
| EV01 | Availability not verified | 80 | 39 | Yes (documentation), needs catalog owner confirmation | Not implemented in this pass |
| EV02 | Completion signal not pulled | 80 | 5 | Yes: same tables already read by the scans | Not implemented in this pass |
| EV03 | Recipient role and licence | 47 | 0 | Yes | Not implemented in this pass |
| EV04 | AI setting | 52 | 0 | Yes | Not implemented in this pass |
| EV05 | Requirement need | 80 | 0 | No: needs a customer statement or a new source | Not implemented in this pass |
| EV06 | Release review need | 70 | 3 | No | Not implemented in this pass |
| EV07 | Failure evidence | 74 | 0 | Yes: same tables | Not implemented in this pass |
| EV08 | Prerequisite not met or unknown | 72 | 5 | Yes | Not implemented in this pass |
| EV09 | Jira or ADO connection | 80 | 0 | Unknown until the table is found | Not implemented in this pass |
| EV10 | Product knowledge incomplete | 47 | 0 | Yes | Not implemented in this pass |
| EV11 | Catalog entry missing | 47 | 12 | Yes | Not implemented in this pass |
| EV12 | Browser or device need | 44 | 0 | No | Not implemented in this pass |
| EV13 | Authoring evidence | 18 | 0 | Yes | Implemented: step_check authoring evidence feeds the profile |
| EV14 | No established workflow | 9 | 0 | Yes (investigation uses existing recipient, seat and support data) | Implemented in part: step_check e, f, o, p, t, q, n establish workflows for 9 accounts that were Investigate |
| EV15 | AI task and permission | 55 | 0 | No | Not implemented in this pass |
| EV16 | Result type mismatch | 21 | 0 | Yes | Implemented: entry condition for AS02 and AS04 on True Manual accounts |
| EV17 | Communication guard | 4 | 1 | Yes | Implemented: customer_restrictions reads recipient-plan holds, support issues and email holds |

## 3. Customer Understanding sources

| Source | Status | Gap |
|---|---|---|
| Account and subscription history | Consumed | Subscription history before the current term, renewal and migration are in stage_scan and not read |
| Licence assignment and reassignment | Partial | New and reassigned licence events (scan_seats) are not read by the engine |
| User roles and activation | Partial | Portal roles in the recipient plan are not read by the user_entitlement gate (EV03) |
| Studio and KRE execution history (True Automation) | Consumed after this audit | Studio milestone detail for non-Studio+KRE accounts is not collected |
| True Platform execution history | Consumed | Pass and fail results are not pulled (EV07) |
| Uploaded results | Consumed | none |
| Project and test asset information | Partial | Asset counts and names per project are not used as workflow evidence |
| Scheduling evidence | Partial | schedule_issues covers 9 accounts with a broken schedule and is not consumed |
| Report and dashboard usage | Consumed after this audit | Step g merges five pages and stays unknown |
| Execution source and environment | Partial | Browser, device and OS of runs are not in any scan |
| Historical usage patterns | Consumed for Adopting; Operating after this audit | Health score history is not used for any decision |
| Support records | Consumed after this audit | Support topics are not used as confirmed needs |
| Communication history | Partial | Gmail thread history and replies are not read by the engine: no confirmed needs exist |
| Workflow situations | Consumed | Used only as a label |
| AM and account collaboration | Available, unused | Account-management context is not part of the strategy decision |

## 4. Operating evidence

Modes now: {'Sustain': 18, 'Unassessed': 39, 'Recover': 10, 'Deepen': 7, 'Watch': 6}. Latest warehouse status: {'yellow': 18, 'red': 57, 'green': 5}. step_check, scan_weeks and accounts.json hold step and status evidence for all 80 and were not used for workflows or stability before this audit (now used)

The Adopting scans (scan_adopting, step_check) read the same authorized tables and are account-list driven. step_check already covers all 80 Operating accounts. Running the feature-signal pulls for the 80 uses the same tables and needs no new access; not run in this pass.

## 5. AS04 review

AS04 was the only strategy whose entry capability had both a determinate completion signal (steps u and g) and a passing availability gate, so it won by default.

Evidence imbalance, not customer need: other strategies were blocked by missing release dates (EV01) and missing completion signals (EV02) for the same accounts. See rejected_only_by_metadata_or_signal.

9 of the 12 were True Manual accounts whose results are uploaded automated results; the entry capability (manual coverage reports) did not match. That mismatch is now an entry condition (EV16).

## 6. Before and after

| Move | Accounts |
|---|---|
| Operating: No Recommendation (Sustain) -> Verify (Unassessed) | 34 |
| Operating: No Recommendation (Sustain) -> Investigate (Recover) | 10 |
| Adopting: Investigate -> Verify | 9 |
| Operating: No Recommendation (Sustain) -> Recommend (Deepen) | 7 |
| Operating: No Recommendation (Sustain) -> No Recommendation (Watch) | 6 |
| Operating: Investigate (Recover) -> Verify (Unassessed) | 5 |
| Adopting: Recommend -> Verify | 1 |
| Operating: Investigate (Recover) -> No Recommendation (Sustain) | 1 |

Adopting before: {'Recommend': 12, 'Verify': 70, 'Investigate': 17}. After: {'Recommend': 11, 'Verify': 80, 'Investigate': 8}. Operating before: {'Sustain': 74, 'Recover': 6}. After: {'Sustain': 18, 'Unassessed': 39, 'Recover': 10, 'Deepen': 7, 'Watch': 6}.

## 7. Do the ranking weights or the Operating cadence affect results?

Ranking weights only act when two or more candidates pass every gate. Before this audit at most one candidate passed per account, so the weights affected 0 decisions. Same for the Operating cadence: no Operating email is eligible (Recover is investigation only, Deepen is 1 account).

Accounts with more than one eligible candidate: before 0, after 0.

## 8. Improvement plan

| Priority | ID | Missing | Source | Accounts | Feasibility | Status |
|---|---|---|---|---|---|---|
| 1 | EV01 | Release date or verified availability of the entry capability | adopting/feature_catalog.json released (43 of 88 rows empty); release notes on docs.katalon.com (katalon-docs, | 80 | High | Not implemented in this pass |
| 2 | EV02 | Completion signal for the entry step | step_check covers steps a to u; knowledge use_step maps 13 of 88 capabilities; other capabilities have no mapp | 80 | High | Not implemented in this pass |
| 3 | EV05 | Requirement and coverage need | Not observable in warehouse; Jira or ADO links, replies, support cases, customer statement | 80 | Low | Not implemented in this pass |
| 4 | EV09 | Jira or ADO connected | step s 'account-level Jira connection is not pulled'; integration table not identified | 80 | Medium | Not implemented in this pass |
| 5 | EV07 | Failure and investigation opportunity (pass and fail evidence) | Pass and fail results exist in the warehouse (fct_execution, stg_testops__execution_test_result, used by the o | 74 | High | Not implemented in this pass |
| 6 | EV08 | Technical prerequisite of the entry step | step_check steps (q, s, c, t, a, m, l ...) | 72 | n/a | Not implemented in this pass |
| 7 | EV06 | Release review need | Release health page views exist (step j) but a release rhythm is not observable | 70 | Low | Not implemented in this pass |
| 8 | EV15 | Relevant task and verified AI permission for AS08 and AS09 | AI setting (admin page); task relevance not observable | 55 | Low | Not implemented in this pass |
| 9 | EV04 | Whether AI is on for the organization | Admin page only; observed Katalon AI use in 4 weeks (scan_adopting a[0], step_check h) proves AI was on while  | 52 | Medium | Not implemented in this pass |
| 10 | EV03 | Licence and role of the people the step is for (admin-only steps) | data/recipients recipient_plan evidence (portal role, licensed, admin; verified 23 Nov); send-time checks stay | 47 | Medium | Not implemented in this pass |
| 11 | EV10 | Product knowledge for the capability | adopting/feature_knowledge.json class 'Needs additional product knowledge' (9 capabilities) | 47 | Medium | Not implemented in this pass |
| 12 | EV11 | Catalog entry for the entry capability | Capability 'TestCloud browser selection' has no catalog entry; AS10 entry step cannot be evidenced | 47 | Medium | Not implemented in this pass |
| 13 | EV12 | Browser, device or capacity need | TestCloud runs are observed (rm.tc), the need is not | 44 | Low | Not implemented in this pass |
| 14 | EV16 | Result type matches the capability (manual versus automated results) | scan_adopting rm (manual, automated, uploaded), step t; program comes from the subscription | 21 | Done | Implemented: entry condition for AS02 and AS04 on True Manual accounts |
| 15 | EV13 | Authoring evidence | step q and n, counted create and edit actions | 18 | Done | Implemented: step_check authoring evidence feeds the profile |
| 16 | EV14 | Any established workflow | step_check e, f, o, p, t, q, n; scan_adopting rm | 9 | Medium | Implemented in part: step_check e, f, o, p, t, q, n establish workflows for 9 accounts that were Investigate |
| 17 | EV17 | Communication guard clear (hold reasons, support issue, commercial case) | recipient_plan hold_reasons, support_issues, email_holds | 4 | Done | Implemented: customer_restrictions reads recipient-plan holds, support issues and email holds |
| 0 | OP01 | Evidence of stable workflow before Sustain | scan_weeks status series (12 weeks), first Operating week | 80 | Done | Implemented |
| 0 | OP02 | feat_sig and run mix per Operating account | Same authorized tables as scan_adopting (fct_trueplatform_user_active_action, fct_testops_user_activity, stg_t | 80 | High | Not run in this pass: needs new read-only pulls |
| 0 | OP03 | A validated definition of meaningful decline | Business decision after validation (Playbook section 7) | 73 | Needs business owner | Not implemented: no threshold is invented |
