# Implementation changes implied by the spec

Phase A update, production sending disabled. DRAFT for go-live: nothing sends today.

All items are "not started". Nothing is retired or edited now. Technical dependencies and missing resources: `implementation_dependency_register.md`. Rules: `decision_register.md` (OB-xxx).

## 1. Documents that must reference the spec (after approval)
| Document | Where | Reference to add |
|---|---|---|
| CLAUDE.md | After the Layout table (line 10) and next to the hard rule at line 15 | Pointer to onboarding/spec/ and the go-live note (OB-145) |
| onboarding/CLAUDE.md | Recipients section (line 86); Hard rules (line 33 and 35); Guarantee layer (line 118) | Pointer to the spec and to OB-ids |
| onboarding/definitions/recipients.md | Top status block (line 3) and Sequences (line 63) | "Superseded in part by onboarding/spec/" |
| onboarding/definitions/issues.md | "How an issue is used" (line 41) | Case priority OB-134, OB-135 |
| onboarding/lessons.md | Support and schedule signals table (line 32) | New row when the rule changes (rule in CLAUDE.md line 126) |
| onboarding/programs/model.json | `email` section | OB-ids in a _note only after approval (customer text is edited in the model only) |
| .claude/agents/onboarding/start-scan-new-seats.md | Context (line 14) | Individual format OB-128 |
| .claude/agents/onboarding/start-scan-access.md | Lines 25 and 31 | Case priority OB-134 |
| onboarding/tests/golden_recipients/README.md | Top | Policy OB-129, OB-131 |

## 2. Duplicated or outdated rules (status Superseded in the registers; the full list with effective condition is superseded_rules.md; old documents, scripts and checks stay unedited until the shadow engine implements the replacement)
| Rule | Where | Superseded by |
|---|---|---|
| Support never holds onboarding | onboarding/CLAUDE.md:54; onboarding/definitions/issues.md:42; onboarding/lessons.md:32; onboarding/scripts/check_no_support_hold.py | OB-134, OB-135 |
| Linh sends every customer email herself | CLAUDE.md:15; onboarding/CLAUDE.md:33 | OB-002 at go-live only |
| One objective and one video per account per week | onboarding/CLAUDE.md:35 | OB-094 |
| Katalon-internal addresses always excluded | onboarding/definitions/recipients.md:42; onboarding/scripts/recipient_rules.py:12,66 | OB-012, OB-080 |
| Visible layout, names visible up to 10, first-name greeting | onboarding/definitions/recipients.md:25; onboarding/scripts/recipient_rules.py:17-19 | OB-131 |
| To and BCC = licensed members plus Admins and Owners | onboarding/definitions/recipients.md:38; onboarding/scripts/recipient_rules.py:126 | OB-129 |
| Individual and account sequence limits 2 and 3 | onboarding/definitions/recipients.md:64,65 | OB-103 to OB-105 |
| Weekly program plan "week n = milestone n" | onboarding/CLAUDE.md:121 | OB-050 |
| Closing line "reply to this email" | onboarding/programs/model.json:1177 | OB-068 |
| Flat 350-word limit (not superseded: length guard is Open, no scaling guard is defined) | onboarding/programs/model.json:1265; onboarding/scripts/check_email_previews.py:120 | OB-086 |
| Seat email carries the full program | onboarding/CLAUDE.md:108; .claude/agents/onboarding/start-scan-new-seats.md:14 | OB-128 |
| "Day 7 with data through day 4" (draft only) | earlier spec drafts | OB-051 |

## 3. Code and check changes (all not started)
| Change | File | Decision |
|---|---|---|
| Rename and rewrite check_no_support_hold.py as a case-hold check with a real trigger | onboarding/scripts/check_no_support_hold.py | OB-134, OB-135 |
| Four outcomes and three outcome dimensions in the decision log | new log, build_recipient_plan.py | OB-140, OB-124 |
| Visibility policy and recipient validation (cross-account, duplicates, Reply-To) | onboarding/scripts/recipient_rules.py, check_recipients.py | OB-129 to OB-133 |
| Rename leader_source value account_admin_fallback in output | recipient_rules.py:42 | OB-130 |
| Remove internal and test exclusion per agreed scope | recipient_rules.py:66,69 | OB-012, OB-080 |
| Journey counters, deadline, Close outcome | new | OB-102 to OB-114 |
| Watermark and freshness record per source | new | OB-051, OB-121 |
| Length guard scaling with steps; question or CTA field; follow-up templates | onboarding/programs/model.json, check_email_previews.py | OB-151, OB-086 |
| Wording lints: no thank-you opener, no lettered options | check_email_previews.py | OB-019 |
| Send log written before sending with a lock | new (data/actions.json) | OB-092 |
| Overlap resolver | new | OB-132 |

### 3b. Exact edits to make when the shadow engine implements each replacement (not started)
| Superseded | Exact edit |
|---|---|
| SR-01 | Replace the sentence "Support status is an email topic for Linh, never a hold" in onboarding/CLAUDE.md:54; edit onboarding/definitions/issues.md:42; update the lessons row at onboarding/lessons.md:32; rewrite onboarding/scripts/check_no_support_hold.py (lines 3, 11-19, 22) as the case-hold check; the `hd` and support hold fields in the board and support_issues.json `_meta.hold` follow |
| SR-02 | Edit nothing in files (agreement not in repo); Linh informs the manager (OB-159) |
| SR-03 | Edit onboarding/CLAUDE.md:121 to mark the week mapping guide-only |
| SR-04 | Edit onboarding/definitions/recipients.md:64,65 to point to OB-103 to OB-105 |
| SR-05 | Edit onboarding/definitions/recipients.md:25,35,36 and onboarding/scripts/recipient_rules.py:17-19,33 and the layout checks in onboarding/scripts/check_recipients.py:90-112 |
| SR-06 | Edit onboarding/definitions/recipients.md:38 and onboarding/scripts/recipient_rules.py:126 (add renewal contact and shared procurement or licensing mailbox) |
| SR-07 | Edit onboarding/definitions/recipients.md:42 and onboarding/scripts/recipient_rules.py:12,66,69 (replace exclusion by the allowlist from DEP-23) |
| SR-08 | Edit onboarding/CLAUDE.md:108, .claude/agents/onboarding/start-scan-new-seats.md:14 and onboarding/definitions/recipients.md:73 |
| SR-09 | Edit onboarding/scripts/recipient_rules.py:42 and the leader fields in the plan output |
| SR-10 | Edit onboarding/definitions/recipients.md:56,59 wording to pause and reassess |

## 4. Open decisions: one preferred option and impact
| ID | Preferred option | Impact |
|---|---|---|
| OB-074 | See OB-086 | none |
| OB-081 | Separate in-app spec later | No code now |
| OB-082 | Webinar invite on a negative signal only | None now |
| OB-085 | 20 per day in week 1 | Sender cap |
| OB-086 | Keep the flat 350 guard until Linh defines a scaling formula; prototype base plus allowance per step | Replaces the flat check only after approval |
| OB-088 | Option A | None (current behaviour) |
| OB-089 | Account-level signals only | No new people-level pulls |
| OB-090 | Mandrill or a sending system with suppression list | Sender component |
| OB-091 | Change the rule on go-live day | Two CLAUDE.md edits |
| OB-092 | Local append-only JSON log with a lock | Unblocks five gates |
| OB-093 | Studio steps before the project step when Studio is owned and no project exists | Model change |
| OB-094 | One objective per email, one video per step | Edit one line |
| OB-095 | Bar as roadmap plus one checklist | None |
| OB-096 | Keep out of auto-send until defined | About 1,000 accounts excluded |
| OB-097 | SFDC | Case input |
| OB-098 | Confirm unmarked sections | None |
| OB-099 | CC drop only for commercial cases | One rule |
| OB-100 | 30 days then Linh review | Timer |
| OB-119 | Write criteria with Linh per milestone | Criteria file |
| OB-121 | Validate latency per source | Watermark rule |
| OB-139 | Address level, account reassessed | One rule |
| OB-142 | Excluded from auto-send until defined | None now |
| OB-151 | See OB-086 | none |
| OB-152 | Linh supplies the links and videos | Model update |
| OB-156 | Linh and Thanh confirm compliance before go-live | Go-live gate |
| OB-157 | List and verify the five technical items (DEP-24) | Verification list |
| OB-158 | Linh supplies the allowlist | Dependency DEP-23 |
| OB-159 | Linh informs the manager | None in code |
