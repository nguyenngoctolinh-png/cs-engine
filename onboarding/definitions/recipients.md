# Recipients and auto-send: decisions (Linh, 3 Dec 2026)

Status: DECIDED BY LINH, NOT BUILT. Nothing sends today. The root `CLAUDE.md` hard rules ("Linh sends every email herself", "agents are read-only", Gmail read-only) still stand until Linh says go-live and changes them. Scanners stay read-only; sending, when built, is a separate component with its own narrow permission.

Marks: **Decision** = Linh said it. **Proposed** = reviewer recommendation, not yet confirmed by Linh.

## Purpose
Customers receive the milestone route and start following it. Linh does not need replies. Success is measured by action, not by reply: the "Done when" proof or a counted action within 7 days of the send.

## Who gets which email (Decision)
| Group | Recipients | Source |
|---|---|---|
| New accounts | Every email in the account | SFDC Contact by AccountId (`dim_account.sfdc_account_id`) |
| New seat, License reassigned | Only the newly added person | `data/seat_events.json` for the person, SFDC for the email |
| Re-Onboarding | Every email in the account, only if never emailed before; sent in the same wave as Onboarding | SFDC Contact |

- Procurement, licensing and other shared mailboxes (`it-order@`, `licensing@`, `subscription@`, `billing@`, `info@`, `admin@`) are NOT excluded. Greeting for a shared mailbox: "Hi <Company> Team".
- When an account has only shared mailboxes, look for named people: warehouse members first (`dim_user_account`, `bridge_account_user`), then the Internal Portal only if still none. Count those accounts before any bulk portal check.
- CONFLICT TO RESOLVE: `onboarding/CLAUDE.md` (Linh, 2 Dec 2026) says members that came only from the warehouse are "pending data-team confirmation", are excluded from every recipient list, and that all people-level warehouse pulls stop (Genie refused larger queries; never split or retry a blocked query). Until Linh lifts that rule, the warehouse step above stays blocked: use SFDC contacts, then the Internal Portal, and flag the rest. The same file also says shared mailboxes, partner domains, personal addresses and contractors are flagged for Linh; today's decision is to send to shared mailboxes.
- People added from the warehouse or portal who are not SFDC contacts: look the email up in SFDC (Contact, Lead) and the sending system's suppression list. Opted out or suppressed: skip. No record anywhere: allowed, with the evidence "no SFDC record, not suppressed". Keep the source of every recipient (`sfdc_contact`, `warehouse_member`, `portal`).

## Leader in CC (Decision, details Proposed)
- Include the account's leader (CTO, Head of QA or Engineering, QA Manager, IT Director) or the person responsible for renewal, because a team alone tends to ignore the email.
- One email per account for New accounts and Re-Onboarding. To = licensed members. CC = leader, the AM (SFDC owner) and thanh.nguyen@katalon.com.
- Proposed: up to 10 recipients and one company domain: names visible, greeting by first name for 1 to 4 people, otherwise "Hi <Company> Team". Over 10 recipients or several company domains: members in BCC, leader in To, greeting "Hi <Company> Team".
- Leader evidence: SFDC Contact title, Opportunity Contact Role, portal role; store title, source and date. No leader found: still send to members and list the account.
- Hold the renewal-owner CC, and keep the account for the AM, when there is an open commercial case, an active renewal thread, or a plan ending within 2 weeks.
- The email never mentions renewal, contract, seats or named people. Numbers stay at team level.

## Decisions after the first plan review (Linh, 3 Dec 2026)
- Contacts: read-only Salesforce Contact read for the plan scope accounts only (email, title, HasOptedOutOfEmail, account role K1_Role__c); output only to untracked files. Added by Claude for Linh to confirm: FirstName (greeting), License_type__c (licence evidence), Contact_Role__c (buying role), UseBouncer_Email_Status_Contact__c (bounce evidence).
- Leader order: 1 senior title (CTO, VP, Head, Director, QA or Engineering Manager); 2 SFDC renewal owner (assumption, to confirm: Contact Role Decision Maker or Economic Buyer, because no renewal owner field exists on Account); 3 Account Admin, as a flagged fallback. `leader_source` is recorded per account. Never a shared mailbox.
- Commercial hold case types include Deal Desk and Legal Requirement (besides licence, renewal, billing, contract, quote, order, subscription).
- BCC layout with no leader (or leader held): To = onboarding@katalon.com, members in BCC, AM and thanh.nguyen@katalon.com in CC. To is never empty.
- The 10-recipient limit counts the customer addresses visible in To and CC only (not the AM, not thanh.nguyen).
- A leader on another company domain does not switch the layout to BCC. Those accounts are listed for Linh.
- Scope: Adopting accounts are out. Re-Onboarding = never emailed AND stage Not Started or Onboarding (never emailed is a send gate: unknown without a send log; unknown or Adopting stage is out). New accounts and seat people are in.
- To/BCC = licensed members PLUS Account Admins/Owners (an unlicensed admin stays in). The others stay in a list (not_licensed_or_unknown).
- Ramp plan (PROPOSED, not decided): 20 emails per day in week 1, shadow run in parallel, raise the cap by reply-handling capacity.

## Always excluded (non-negotiable)
SFDC `HasOptedOutOfEmail`, bounced addresses, Katalon-internal addresses, test accounts, noreply addresses. Applies to the leader too.

## Send gates (all must pass; unknown means do not send)
- Account passes `check_invariants.py` and the email preview checks (no "needs fix").
- Not emailed before for the first send (use the system's send log written before sending, with a lock; not only a Gmail search).
- Not emailed in the last 7 days. No open support issue (do not send a new step while the customer waits).
- Recipient evidence re-verified at send time (opt-out, bounce), not older than 1 day.
- Every recipient has evidence: source, role, licence, flags, date verified.

## Replies (Decision: Linh, 3 Dec 2026)
The person on duty at onboarding@katalon.com reads and answers customer replies. Replies are therefore read; the earlier line "Linh does not need replies" describes the measure of success (action), not who reads the mailbox.

| Message type | What happens |
|---|---|
| Real reply | Stop the automated sequence for that account. A human answers within 1 business day. |
| Auto-reply or out-of-office | Not a reply. If a return date is given, delay the next email until then; otherwise no change. |
| Bounce | Remove the address. |
| "Pass to someone else" | Stop the sequence. Add the new person only after a human confirms. |
| Opt-out request | Add to the opt-out list immediately. |
| Product question or bug | Stop the sequence and create a task for the person on duty. |

## Sequences
- Decided (spec OB-104, OB-105, OB-106; Linh, 3 Dec 2026): account journey at most 6 proactive emails and 3 consecutive follow-ups; individual journey 1 initial + at most 2 follow-ups; at least 7 days between proactive emails to the same recipient across journeys.

## People-level data for the New-person group (Decision: Linh, 3 Dec 2026)
The 2 Dec rule (no people-level warehouse pulls) is lifted only for New License Assignment and License Reassignment: people who got a seat or a reassigned seat in the last 28 days; fields email, seat start date and counted actions (watu) of those people only; narrow ID lists, batches of 100 at most; never all members of an account; used only to choose the next email, never as a per-person number in an email. Other groups keep the 2 Dec rule. See onboarding/CLAUDE.md.

## Open items for Linh
- Daily send cap and ramp. Evidence: days with 30+ sends got 1.2% replies against 11.5% on lighter days (Sep 15 to Oct 20 review). Re-Onboarding is 1,075 accounts; do not send all at once.
- The closing line "reply to this email and I will gladly help" does not fit if nobody reads replies. Proposed: point to the Support Assistant instead. Bounces, auto-replies and unsubscribes must still be processed by the system.
- New seat email content: the person's own first steps, not the account route. Linh defines it.
- Go-live: shadow run for 3 to 5 days first (Proposed), a daily summary of sent and blocked with reasons, and a stop switch that triggers on bounce, spam complaint or unsubscribe thresholds.
- Which tool sends (Gmail API from onboarding@katalon.com, Mandrill or other), and a check with Katalon's email or compliance owner about automated sending from that mailbox.
- Email content is not ready yet: golden 730300, Option A, Release health and Live monitor links, and the email length limit.
