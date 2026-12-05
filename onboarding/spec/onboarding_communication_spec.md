# Onboarding communication specification

Phase A update, production sending disabled. DRAFT for go-live: nothing sends today.

Business rules only. Every rule has a Decision ID in `decision_register.md` (D-xxx) and is referenced here, never redefined. Conflicts are X-xx in `conflict_register.md`. The scenario test matrix is generated only after Linh approves the registers (`acceptance_test_matrix.md` is a placeholder; scenario headings are in `implementation_dependency_register.md`); technical dependencies in `implementation_dependency_register.md` and `implementation_changes.md`; the single approval request is `final_approval_register.md`. Email types are in `trigger_content_matrix.md`.

Source labels: "Confirmed (Linh)" = seed list or DECIDED files; "Final Delegated Design Decision" = settled by Linh's Finalize instruction, its patches and the Phase A override (see decision_register.md). Precedence used throughout: 1 latest explicitly confirmed decision, 2 earlier confirmed decision not superseded, 3 Proposed, 4 implementation assumption (never overrides a confirmed rule). Approving this specification is not approval to send (OB-145).

## 1. Objectives (Confirmed: OB-001, OB-146, OB-147)
Customers receive the roadmap and start using what they bought. Adoption and milestone progression are the success indicators. Replies are not required. Follow-ups enable progress or reduce unknowns. No response is not rejection (OB-017). Every email adds new value. Digital-first enablement. Recipient accuracy is mandatory. Automated sending is the intended model after explicit go-live authorization, with no per-email approval (OB-002). The person monitoring onboarding@katalon.com handles replies (OB-003). Channels: Onboarding email, active Adopting in-app, Operating webinar (OB-014).

## 2. Layers
1. Communication rules: sections 3 to 6.
2. Standard email structure: section 7.
3. Content strategy: `trigger_content_matrix.md`.

## 3. Journeys and milestone delivery
- Families: account-level (New Account, Recent Migration Gen 3, Changed SKU, Re-Onboarding) and individual (New License Assignment, License Reassignment) (OB-016). Program comes from the subscription (OB-040).
- Adaptive Milestone Delivery (Confirmed, Final Delegated Design Decision, OB-050, OB-101): happy path is four milestone emails within four weeks; the email recognises actual progress and drops instructions for completed actions; milestones are sequential by default; a milestone is independent only when its dependencies are explicitly defined and satisfied. Step dependencies today are only the `requires` field of onboarding/programs/model.json; independent milestones are not defined (Open, OB-119).
- Unhappy path (Confirmed, Final Delegated Design Decision, OB-117): Initial Adoption Failure (Not Engaged: no relevant engagement) and Milestone Progression Failure (Stalled: usage exists, current milestone stuck). The follow-up content follows the actual situation.
- Milestone status follows the Done-when proof; THIS WEEK is the first unreached milestone (Confirmed OB-038). Windows: M1 and M2 all-time, M3 4 weeks with 2, M4 28 days (Confirmed OB-039). Appendix A lists every step.

### 3.1 Limits (Confirmed, Final Delegated Design Decision; the cap is a safety cap, not a target)
| Limit | Value | ID |
|---|---|---|
| Happy path | 4 milestone emails | OB-102 |
| Account discovery follow-ups | at most 3 consecutive; counter resets only on meaningful progress | OB-103, OB-107 |
| Total account journey | 6 proactive onboarding emails (milestone, guidance and follow-up emails), never reset; Close when the deadline or this limit is reached | OB-104, OB-108 |
| Individual journey | 1 initial plus at most 2 follow-ups | OB-105 |
| Per recipient | at least 7 days between proactive onboarding emails to the same recipient, across journeys | OB-106 |
| Requested help and case emails | excluded from proactive limits | OB-109 |
Arithmetic: a journey with all four milestone emails has room for two follow-ups or guidance emails (E1, E2, E3, E4 plus 2 = 6). A path with three follow-ups before progress (E1, FU1, FU2, FU3) leaves two more emails. The cap of 6 closes a longer path; progress after the limit does not allow email 7. The earlier cap of 8 is retired. Rejected earlier draft: six follow-ups plus four milestone emails (OB-111); history stays in decision_register.md section D.

### 3.2 Delivery rate and deadlines
- Progress-gated delivery (Confirmed, Final Delegated Design Decision, OB-050): a milestone email is sent only when progress allows it, and weekly is the MAXIMUM rate. The 20 October agreement (a weekly milestone email is always sent) was made with Linh's manager and is SUPERSEDED by this rule (OB-116, SR-02, X37); manager to be informed (Linh, OB-159). Nobody is contacted by this work. The agreement is not recorded in any repo file.
- Milestone delivery deadlines (when we send) and customer achievement deadlines (when the customer should reach the milestone) are different (Confirmed, Final Delegated Design Decision, OB-113).
- Achievement deadlines by purchased licences (1 to 5 licences four weeks, 6 to 25 five weeks, 26 or more six weeks; clock starts at the first onboarding action) are DEFINED BY THIS INSTRUCTION (Final Delegated Design Decision, OB-112), not pre-existing: the repo only had provisional board text (onboarding/board/board_template.html:245). They differ from "happy path in four weeks" for 6 or more licences (X38, resolved by this decision).
- At the deadline or the limit: close the proactive sequence, record remaining milestones, keep eligible monitoring; never auto-extend or restart (Confirmed, Final Delegated Design Decision, OB-114).

## 4. Meaningful progress (Confirmed, Final Delegated Design Decision, OB-117, OB-118)
| Status | Meaning | Outcome |
|---|---|---|
| Achieved | All completion criteria of the current milestone met | Deliver the next relevant milestone |
| Progressing | New evidence contributes to the current milestone | Guidance, or an independent milestone |
| Stalled | Usage exists, no new progress toward the current milestone | Milestone-specific follow-up |
| Not Engaged | No relevant engagement, using sufficient reliable evidence | Initial adoption follow-up |
| Insufficient Evidence | Data missing, delayed, incomplete or unreliable | Hold behaviour-based outreach, validate evidence |
- A qualifying product action is not automatically meaningful progress (OB-118). The criteria for "meaningful" per milestone are not defined in any file and stay Open (OB-119); Appendix A shows what is defined.
- Three separate outcome dimensions, never one status: Adoption Barrier, Customer Intent, Next Action (OB-124). Deferred or Declined is never assigned without evidence (OB-125). Silence after the limit is Adoption Intent Unknown (OB-056).
- Data freshness (Confirmed, Final Delegated Design Decision, OB-051, OB-120; Open OB-121): no fixed day offset. Use the latest reliable watermark per source and record assessment time, latest reliable data timestamp, completeness, observation window and evidence. Missing telemetry is never zero usage (Confirmed OB-041). Today's freshness windows are the section max ages in onboarding/docs/board_sections.md:7; telemetry latency has not been validated.

## 5. Recipients and visibility
- Confirmed: New Account all emails of the account; Re-Onboarding all emails of the account where never contacted; seat groups only the newly assigned user (OB-004 to OB-006); one consolidated email per account-level opportunity (OB-011); shared procurement and licensing mailboxes eligible (OB-008); confirmed customer leader included (OB-010); SFDC primary, Internal Portal supplement (OB-007); AM and fixed internal CC preserved (OB-061).
- Conflict X36 (resolved by delegated decision): the confirmed seed says all emails in the account (onboarding/definitions/recipients.md:13,15) and the plan code narrows it to licensed members plus Account Admins and Owners (onboarding/definitions/recipients.md:38, onboarding/scripts/recipient_rules.py:126; onboarding/lessons.md:70). Decision (Confirmed, Final Delegated Design Decision, OB-129): recipients are licensed members, Account Admin, Account Owner, the verified leader, the renewal contact, and a shared procurement or licensing mailbox; unlicensed members are listed, not sent; no invented leader. The plan code is changed only when the shadow engine implements it (SR-06).
- Validations (Confirmed, Final Delegated Design Decision, OB-133): account association, contact validity, role, entitlement where relevant, opt-out, visibility, cross-account exposure, duplicates, To/CC/BCC/Reply-To.
- Leader (Confirmed, Final Delegated Design Decision, OB-130): never invented; the Account Admin fallback is a recipient, not labelled leader (SR-09). Order stays as OB-022.
- Visibility policy (Confirmed, Final Delegated Design Decision, OB-131; ONE policy): members always BCC; To = onboarding@katalon.com; leader in CC with the name visible; AM and thanh.nguyen@katalon.com in CC; Reply-To = onboarding@katalon.com. Replaces onboarding/definitions/recipients.md:25 (names visible up to 10, first-name greeting) and the plan layout in onboarding/scripts/recipient_rules.py:17-19 (X42, SR-05). Greetings become "Hi <Company> Team".
- Internal and test accounts are sent (Confirmed (Linh) OB-012) only to an explicit allowlist of designated accounts that Linh confirms (Final Delegated Design Decision, OB-080); the list is never derived from is_test_account or the Katalon domain; in shadow mode candidates are only tagged and listed. The allowlist itself is owned by Linh (OB-158, DEP-23). The code still excludes the Katalon domain (onboarding/scripts/recipient_rules.py:66,69; X15, SR-07).
- Overlaps at recipient level (Proposed OB-132): see section 9.

## 6. Suppression, case priority, replies
### 6.1 Four distinct outcomes (Confirmed, Final Delegated Design Decision, OB-140)
Hold: temporarily ineligible, reassess. Suppress: prohibited by a rule. Close: the current outreach sequence is completed or exhausted. Send: all conditions satisfied. They are never interchangeable.

### 6.2 Rules and their status (OB-141)
| Rule | Outcome | Status | ID |
|---|---|---|---|
| Opted-out, bounced, noreply address | Suppress address | Confirmed | OB-021 |
| Commercial case types incl. Deal Desk, Legal Requirement | Drops renewal-owner CC (existing behaviour); wider hold Proposed | Confirmed list, Proposed effect | OB-028, OB-064 |
| Subscription expiry within 14 days | Suppress (existing code only drops CC at 2 weeks) | Proposed | OB-143 |
| Customer waiting on Katalon | Hold | Confirmed (Linh) priority, FDDD logic | OB-018, OB-134 |
| Unresolved human reply | Hold | Confirmed (Linh) table, FDDD pause model | OB-020, OB-137 |
| Recipient invalid or unverified | Hold or Suppress by cause | Confirmed (FDDD) | OB-133 |
| Frequency, journey limits, deadline | Hold (7 days) or Close | Confirmed (FDDD) | OB-102 to OB-114 |
| Lifecycle stage not eligible | Suppress | Confirmed | OB-026 |
| Insufficient Evidence | Hold | Confirmed (FDDD) | OB-052, OB-120 |
| No sending authorization | Hold | Confirmed | OB-044, OB-145 |
Adopting accounts do not enter Re-Onboarding (Confirmed OB-026). A separate journey for newly acquired capabilities is a new scenario and stays Open (OB-142).

### 6.3 Case priority
Confirmed: a customer waiting on Katalon is answered before unrelated proactive onboarding, whether or not the case relates to onboarding (OB-018, OB-149). Logic (Confirmed, Final Delegated Design Decision, OB-134):
| Case situation | Outcome |
|---|---|
| Customer waiting for Katalon | Hold |
| Katalon investigating | Hold |
| Customer waiting for a promised update | Hold |
| Katalon waiting for customer information | Reassess eligibility |
| Case resolved | Reassess |
| Responsibility unclear | Hold pending validation |
| Commercial case | Apply the commercial policy (OB-064, OB-099) |
A case email needs a valid trigger (new information or a required status update); an open case alone sends nothing (OB-135). Never invent progress, commitments or ETA (OB-037). Ages and statuses are the existing ones: may_block 5 to 180 days, stale_review above 180, Pending Internal skipped (Confirmed OB-036). Resume conditions are Proposed (OB-070, OB-100). The old rule "support never holds" (OB-045) is superseded (SR-01) but stays in force in code, including check_no_support_hold.py, until the shadow engine implements OB-134.

### 6.4 Replies (OB-020 Confirmed (Linh) table; OB-137, OB-138 Confirmed, Final Delegated Design Decision; OB-139 Open)
Human reply pauses account-level proactive automation; auto-reply is not a human response; bounce suppresses the address and revalidates recipients; opt-out suppresses immediately (scope Open, OB-139); referral pauses and validates the new recipient; product question goes to the mailbox operator; technical issue goes to support; after human handling, reassess all affected journeys before resuming; no reply with meaningful progress continues; no reply and no progress after the limit closes the sequence. Response target is one business day (Confirmed in recipients.md:56).

## 7. Standard email structure (Confirmed OB-049)
All milestone emails, follow-ups and individual emails reuse the approved structure: usage tiles, four-milestone bar, one hook number below the bar, personalised observation, customer value, recommended next actions, direct product links, instructional videos, Without AI / With AI only where both apply and are entitled, one contextual question or primary CTA, standard signature and support channel. Exactly ONE hook number below the milestone bar, not per milestone and not several counts (OB-049). History: an earlier message said "hook counts below the bar"; the model keys hook candidates per program and milestone and one is selected (onboarding/programs/model.json:1190). Follow-up examples are content skeletons, never plain-text follow-ups. A case email is a separate type with no unrelated onboarding guidance (OB-149).
Content rules (Confirmed OB-019): no opening thank-you, no lettered options, no intrusive questions about internal operations, only what the customer can see, no invented links, videos, metrics or capabilities, no proactive call or live demo unless requested or necessary, recorded demos first, Studio before a True Platform project for customers new to Katalon where the subscription has Studio (OB-019b), no unsupported AI workflow (onboarding/definitions/issues.md:75). Proposed: no repeated completed or irrelevant instructions (OB-150).
Length: no rigid word limit and a guard that scales with the number of steps is the intent (OB-151). The only guard that exists is flat: 350 words (onboarding/programs/model.json:1265, onboarding/scripts/check_email_previews.py:120-121). A scaling guard is not in any file, so it cannot be cited; it is Open (OB-086, X21).
Individual initial format (Confirmed, Final Delegated Design Decision, OB-128): Full Roadmap Overview plus Personalised Next Steps. All four milestones one line each, individual usage tiles, individual progress, evidence-backed hook (one number), detailed guidance only for the immediate next actions, links and videos. Do not repeat completed account prerequisites, do not assume the person completed a milestone because the account did, never substitute account metrics for individual metrics, state missing individual evidence explicitly. A seat in an Operating account never resets the account stage (Confirmed OB-127). Person-level data: eligible users, 28 days, explicit narrow ID list (Confirmed OB-015).

## 7a. Language and cultural localization (Linh, 4 Dec 2026)
Emails can be rendered in English (default), French, European Spanish, German, Dutch, Simplified Chinese and Traditional Chinese. Language is resolved by priority: explicit customer preference, established language of earlier communication, verified account or contact locale, then English; country is supporting evidence only and never selects a language. The selected locale and its evidence travel with the journey; a verified change updates only the stored locale and never restarts the journey, resets a counter or adds an email. Business content is resolved first from the English model, then the language layer applies, then the email renders; the layer changes no rule, number, link, entitlement or milestone state. The production path uses English until a qualified linguistic review approves a language pack. Full rules, mappings, cultural guidelines, glossary, validation and dependencies: `definitions/localization.md`.

Linguistic review round 1 (5 Dec 2026) is recorded in onboarding/definitions/localization.md sections 9 and 10: AI-assisted review done, qualified human review pending, every non-English language stays English for production sending.

## 8. One decision flow (17 steps, one deterministic decision per opportunity)
Steps 1 to 10 and 13 are deterministic code or rules, never an LLM (OB-075). Step 12 fills text slots from onboarding/programs/model.json by script; a generated observation sentence, if ever used, is limited to a slot and must pass step 13.

```mermaid
flowchart TD
  S1[1 Identify eligible journeys] --> S2[2 Lifecycle and suppression rules]
  S2 -->|Suppress| END
  S2 --> S3[3 Pending customer request and case responsibility]
  S3 -->|Hold| END
  S3 --> S4[4 Human reply handling status]
  S4 -->|Hold| END
  S4 --> S5[5 Validate recipients]
  S5 -->|Hold or Suppress| END
  S5 --> S6[6 Telemetry freshness and completeness]
  S6 -->|Insufficient Evidence: Hold| END
  S6 --> S7[7 Milestone progress and history]
  S7 --> S8[8 Eligible email types]
  S8 --> S9[9 Resolve overlaps and recipient conflicts]
  S9 --> S10[10 Select one primary objective]
  S10 --> S11[11 Apply approved structure]
  S11 --> S12[12 Generate content]
  S12 --> S13[13 Validate links, evidence, entitlement, privacy, frequency, limits]
  S13 -->|Fail: Hold| END
  S13 --> S14[14 Sending authorization gate]
  S14 --> S15{15 Send, Hold, Suppress or Close}
  S15 --> S16[16 Record decision and evidence]
  S16 --> S17[17 Monitor outcomes]
  END[Decision recorded] --> S16
```

| Step | Decision | Implemented by | Built |
|---|---|---|---|
| 1 | Eligible journeys | onboarding/scripts/recipient_rules.py:53 (in_scope); stage_scan.json from agent all-watch-account-changes; seat events from start-scan-new-seats | Partly; journey list not coded |
| 2 | Lifecycle and suppression | recipient_rules.py:59 (excluded_reason), :103 (HOLD_KEYS); onboarding/scripts/build_email_holds.py | Partly; expiry suppression and four outcomes not built |
| 3 | Pending request, case responsibility | onboarding/scripts/build_support_issues.py, support_issues.json (may_block) | Signal built; hold forbidden by check_no_support_hold.py |
| 4 | Human reply status | none (Gmail read-only) | Not built |
| 5 | Validate recipients | recipient_rules.plan_account, build_recipient_plan.py, check_recipients.py | Partly; cross-account and visibility checks not built |
| 6 | Freshness and completeness | section_freshness (board_assembly_report.json), `_meta.input_freshness` | Concept only; watermark record not built |
| 7 | Progress and history | stage_scan.json, step_check.json, onboarding/scripts/model_route.py; history needs a send log | Progress built; history not built |
| 8 | Eligible email types | model_route.route (milestone email), no_missing_step in model.json | Only the milestone email |
| 9 | Overlaps and recipient conflicts | none | Not built |
| 10 | One primary objective | model_route.route (next.first) | Built for milestone emails |
| 11 | Apply structure | board_template.html and assemble_board_data.py reading model.json | Built for the initial email |
| 12 | Generate content | assemble_board_data.py, model_export.py (script, from model.json) | Built for the initial email; follow-up text not written |
| 13 | Validate | check_invariants.py, check_email_previews.py, check_model.py, check_recipients.py, check_golden.py, run_checks.py | Links, evidence, AI built; privacy, frequency, limits not built |
| 14 | Sending authorization | none | Not built |
| 15 | Send, Hold, Suppress, Close | none | Not built |
| 16 | Record decision | diff_snapshots.py (stage changes only); data/actions.json absent | Not built (OB-076, OB-092) |
| 17 | Monitor outcomes | diff_snapshots.py, changes.json | Partly |

## 9. Overlap precedence (Proposed OB-132; one rule)
Order: case and reply handling first; then ONE consolidated account email whose primary objective follows New Account, Recent Migration, Changed SKU, Re-Onboarding; then individual seat emails. An individual email is sent only when the person has not received or will not receive the consolidated account email within 7 days and individual content is needed. Duplicate instructions across overlapping triggers are removed. If consolidation would lose relevance or expose individual information, Hold the lower-priority communication and record the reason.

## 10. Go-live (Confirmed, Final Delegated Design Decision, OB-144; Confirmed (Linh) OB-145)
Shadow mode first: generate decisions and emails, send nothing; validate recipients, triggers, content, rendering, suppression, dedup, reply handling, audit logs and the emergency stop. Initial volume about 20 emails a day, subject to mailbox capacity (OB-066, OB-085). The manual-sending restriction in CLAUDE.md stays until Linh says go-live in her own words. Compliance confirmation is a go-live gate owned by Linh and Thanh (OB-156); nobody can certify it here. Technical items that can be verified (OB-157, DEP-24): opt-out enforcement, bounce handling, unsubscribe header support, audit log, reply handling.

## Appendix A. Milestone criteria by program (from onboarding/programs/model.json; nothing invented)
Account-level prerequisites are the Set up steps. User-level actions are the required steps, counted by licensed users. Optional (guide-only) steps never enter an email. Completion criteria: the Done-when proof in stage_scan m1 to m4 (OB-038). "Requires" is the only dependency data. Independent actions and the meaning of meaningful progress are not defined for any step (Open, OB-119). Habit milestones (M3, True Manual M4) count weeks inside the window (OB-039).

### True Automation

Milestone names (onboarding/programs/model.json `milestones`): M1 Team in, first test created in Studio; M2 Results shared in True Platform; M3 Weekly results review; M4 Runs start from True Platform

| Step | Milestone | Action (model text) | Kind | Requires | Window | Evidence source |
|---|---|---|---|---|---|---|
| a | M1 | Create a True Platform project so tests and results have a place to live | Set up (account level, Admin) | none defined | all_time | dim_testops_project |
| b | M1 | Invite members and assign True Platform licences | Set up (account level, Admin) | none defined | all_time | dim_license_allocation, dim_license_source |
| c | M1 | Add licensed users to the project with a project role so they can open it | Set up (account level, Admin) | none defined | all_time | bridge_account_user |
| p1 | M1 | Review the account role and project role of each user | Guide only (not required) | none defined | all_time | none (program guide only) |
| p2 | M1 | Download and activate Katalon Studio | Guide only (not required) | none defined | all_time | none (program guide only) |
| e | M1 | Create a test case in Studio by recording a web test | Required | none defined | all_time | fct_execution |
| e2 | M1 | Create a test suite in Studio | Required | e | all_time | fct_execution |
| e3 | M1 | Run the test suite in Studio | Required | e2 | all_time | fct_execution |
| f | M2 | Turn on the Studio integration under Project > Settings > Katalon TestOps (older | Required | e3 | all_time | stg_testops__execution |
| g | M2 | Open Reports to see the results of your runs | Required | f | all_time | none yet (not measurable) |
| h | M3 | Ask Katalon AI about a failed result to find the cause faster | Required | none defined | m3 | fct_testops_ai_user_activity |
| i | M3 | Open Trends to see how results change over time | Required | none defined | m3 | fct_user_usage |
| j | M3 | Open Release health to check if a release is ready | Required | none defined | m3 | fct_user_usage |
| k | M3 | Open Live monitor to watch runs as they happen | Required | none defined | m3 | fct_user_usage |
| l | M4 | Upload the project as a ZIP or connect Git so True Platform can run it | Required | none defined | all_time | stg_testops__run_configuration, stg_testops__job |
| m | M4 | Set up a Local Agent with Runtime Engine | Required | none defined | all_time | stg_testops__job |
| mt | M4 | Run on TestCloud | Guide only (not required) | none defined | all_time | none (program guide only) |
| n | M4 | Create a test suite in True Platform | Required | none defined | m4 | stg_testops__run_configuration |
| o | M4 | Run a suite from True Platform with Run now | Required | none defined | m4 | fct_testops_execution |
| p | M4 | Schedule the suite so it runs on its own | Required | none defined | m4 | stg_testops__execution |

### True Manual

Milestone names (onboarding/programs/model.json `milestones`): M1 Team in, first test cases created; M2 Test cases published and ready to run; M3 First manual run with results; M4 Release and requirement review

| Step | Milestone | Action (model text) | Kind | Requires | Window | Evidence source |
|---|---|---|---|---|---|---|
| a | M1 | Create a True Platform project so tests and results have a place to live | Set up (account level, Admin) | none defined | all_time | dim_testops_project |
| b | M1 | Invite members and assign True Platform licences | Set up (account level, Admin) | none defined | all_time | dim_license_allocation, dim_license_source |
| c | M1 | Add licensed users to the project with a project role so they can open it | Set up (account level, Admin) | none defined | all_time | bridge_account_user |
| p1 | M1 | Turn on AI features | Guide only (not required) | none defined | all_time | none (program guide only) |
| q | M1 | Create manual test cases in True Platform | Required | none defined | all_time | dim_test_case |
| p2 | M2 | Edit a test case in the editor | Guide only (not required) | none defined | all_time | none (program guide only) |
| r | M2 | Review Draft manual test cases and publish them | Required | q | all_time | dim_test_case |
| s | M1 | Connect Jira and link a Jira project | Required | none defined | all_time | dim_testops_project |
| t | M3 | Start a manual run and record the results | Required | none defined | all_time | fct_execution |
| u | M4 | Open Reports to review manual run results | Required | t | m3 | fct_user_usage |
| p3 | M3 | Open Reports to find your manual run | Guide only (not required) | none defined | all_time | none (program guide only) |
| p4 | M4 | Open Trends to see how results change over time | Guide only (not required) | none defined | all_time | none (program guide only) |
| p5 | M4 | Open Release health to check if a release is ready | Guide only (not required) | none defined | all_time | none (program guide only) |
| p6 | M4 | Analyze requirement coverage | Guide only (not required) | none defined | all_time | none (program guide only) |

### Studio + KRE

Milestone names (onboarding/programs/model.json `milestones`): M1 First test created in Studio; M2 Suite runs in Studio and Runtime Engine; M3 Runs start from your CI pipeline; M4 More tests faster with StudioAssist

| Step | Milestone | Action (model text) | Kind | Requires | Window | Evidence source |
|---|---|---|---|---|---|---|
| k1 | M1 | Download and activate Katalon Studio | Guide only (not required) | none defined | all_time | none (program guide only) |
| k2 | M1 | Create a test case in Studio by recording a web test | Guide only (not required) | none defined | all_time | none (program guide only) |
| k3 | M2 | Create a test suite in Studio | Guide only (not required) | none defined | all_time | none (program guide only) |
| k4 | M2 | Run the test suite in Studio and read the report | Guide only (not required) | none defined | all_time | none (program guide only) |
| k5 | M2 | Run the test suite with Runtime Engine in console mode | Guide only (not required) | none defined | all_time | none (program guide only) |
| k6 | M3 | Add the Runtime Engine command to your CI pipeline | Guide only (not required) | none defined | all_time | none (program guide only) |
| k7 | M4 | Draft tests from a text file with StudioAssist | Guide only (not required) | none defined | all_time | none (program guide only) |
| k8 | M4 | Draft tests from a Jira ticket with StudioAssist | Guide only (not required) | none defined | all_time | none (program guide only) |

## Appendix B. Supersede after approval (do not retire now)
See `implementation_changes.md` section 3.
