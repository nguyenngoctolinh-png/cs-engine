# Implementation dependency register

Phase A update, production sending disabled. DRAFT for go-live: nothing sends today.

Everything here is technical or a missing resource. Owner "Linh" means a business input only Linh can give; "Claude Code" means a technical investigation or build that can proceed alone once the related decision is approved. All items are not started. Decision IDs are in `decision_register.md`; companion list of document and code changes: `implementation_changes.md`.

## 1. Missing links and videos (owned by Linh; not verified, not invented)
| ID | Resource | Email steps that reference it (onboarding/programs/model.json) | Affected email types | Owner | Decisions |
|---|---|---|---|---|---|
| DEP-01 | Release health page link | True Automation step j (line 322); True Manual p5 guide step (line 707) | Milestone, FU1 for M3 and M4 | Linh | OB-152, OB-049 |
| DEP-02 | Live monitor page link | True Automation step k (line 340) | Milestone M3, FU1 | Linh | OB-152 |
| DEP-03 | Reports page link | True Automation step g (line 265); True Manual step u (line 653) | Milestone M2 and M3, True Manual M4 | Linh | OB-152 |
| DEP-04 | Video: Run the test suite in Studio | True Automation step e3 (line 216); Studio + KRE step k4 (line 795) | Milestone M1, FU1 | Linh | OB-152 |
| DEP-05 | Video: Create a test suite in True Platform | True Automation step n (line 428) | Milestone M4 | Linh | OB-152 |
The model today holds one verified link template (Trends) in onboarding/programs/model.json email links and no video id for the steps above. They are not checked or filled here.

## 2. Technical dependencies
| ID | Item | Needed by | Owner | Status |
|---|---|---|---|---|
| DEP-10 | Send log (data/actions.json absent): never emailed, last 7 days, counters, decision log | OB-031, OB-032, OB-006, OB-103 to OB-108, flow step 16 | Claude Code (design) after Linh picks the form (OB-092) | not started |
| DEP-11 | Sender component with narrow permission, suppression list, emergency stop | OB-002, OB-144 | Linh (tool choice OB-090), then Claude Code | not started |
| DEP-12 | Reply classifier and task queue for the duty person | OB-020, OB-137 | Claude Code after approval | not started |
| DEP-13 | Telemetry latency per source and watermark record | OB-051, OB-121 | Claude Code (read access already approved sources only) | not started |
| DEP-14 | Journey and counter engine (limits, deadlines, close outcome) | OB-102 to OB-114 | Claude Code | not started |
| DEP-15 | Four outcomes (Send, Hold, Suppress, Close) and three outcome dimensions in the decision log | OB-140, OB-124 | Claude Code | not started |
| DEP-16 | Overlap resolver at recipient level | OB-132 | Claude Code | not started |
| DEP-17 | Visibility policy and recipient validation in recipient_rules.py and check_recipients.py | OB-129 to OB-133 | Claude Code after approval | not started |
| DEP-18 | `cta` field and follow-up templates in model.json; length guard that scales with steps | OB-049, OB-151, OB-086 | Claude Code after approval | not started |
| DEP-19 | Case hold with real trigger; retire the never-a-hold rule and its check | OB-134, OB-135, OB-045 | Claude Code after approval | not started |
| DEP-20 | Meaningful-progress criteria, independent actions, dependencies per milestone | OB-119 | Linh and Claude Code | not started |
| DEP-21 | Studio + KRE email route and M3, M4 definitions | OB-096 | Linh | not started |
| DEP-22 | Adopting new-capability journey definition | OB-142 | Linh | not started |

## 2b. Items owned by Linh or Linh and Thanh
| ID | Item | Owner | Decisions | Status |
|---|---|---|---|---|
| DEP-23 | Allowlist of designated internal and test accounts; never derived from is_test_account or the Katalon domain; shadow mode only tags candidates and lists them | Linh | OB-080, OB-158 | not started |
| DEP-25 | Compliance confirmation as a go-live gate (nobody can certify it in this work) | Linh and Thanh | OB-156 | not started |
| DEP-26 | Inform the manager that the 20 October weekly milestone email agreement is superseded by progress-gated delivery (nobody is contacted by this work) | Linh | OB-159, OB-050 | not started |
| DEP-27 | Go-live in Linh's own words | Linh | OB-145 | not started |

## 2c. Technical compliance items that can be verified (DEP-24; not a certification)
| Item | File today | Status |
|---|---|---|
| Opt-out enforcement | onboarding/scripts/recipient_rules.py:62 excludes known opted-out contacts; send-time re-check not built | Partly built |
| Bounce handling | onboarding/scripts/recipient_rules.py:63 excludes known bounced addresses; bounce processing from replies not built | Partly built |
| Unsubscribe header support | not built (sender not chosen, OB-090) | Not built |
| Audit log | not built (send log and decision log, DEP-10) | Not built |
| Reply handling | not built (DEP-12); rules in onboarding/definitions/recipients.md:54-61 | Not built |

## 3. Recipient work in progress (counts only; not duplicated)
Sources: onboarding/out/scratch/recipients_sfdc_summary_2026-12-03.json, recipients_sfdc_contacts_summary_2026-12-03.json, onboarding/out/latest/recipient_plan_counts.json, onboarding/scripts/build_recipient_plan.py. Counts: 1,153 scope accounts; 18,089 SFDC contact records over 1,068 accounts; plan of 392 emails (262 visible, 125 BCC, 16 no recipient, 3 individual); 406 accounts in scope, 747 out (150 Adopting, 597 unknown stage); first-send and 7-day gates unknown without a send log; active renewal thread unknown on 406. This work builds the plan only and sends nothing. It follows the current visible layout, which OB-131 would change.

## 4. Scenario headings (matrix generated after approval)
Happy path; no initial engagement; stalled at M2 or M3; progress after FU1 (counter handling); missing telemetry; delayed telemetry; new seat in an Operating account (no stage reset); licence reassignment; account and individual overlap; multiple overlapping account triggers; customer waiting for Katalon; open case without a pending Katalon response; human reply; auto-reply; bounce; opt-out; journey limit reached; deadline reached; no response (Adoption Intent Unknown, not Declined); missing video or link; unsupported AI capability; cross-account recipient; missing mandatory visual components; no go-live authorization.
