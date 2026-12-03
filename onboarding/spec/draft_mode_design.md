# Draft mode design: signal to reviewed draft (proposed, not approved, nothing built)

Owner: Linh. Status: design only. No email is sent and no mailbox is accessed by this design. Descriptions stay within 20 words.

## Result
Step 1 of the path to automation. The system detects the signal, decides, composes and saves a draft. Linh reviews and sends.

## Flow
1. Signal: existing scanners and the journey engine decide the next email for an account.
2. Gate: only decisions of type Send continue. Hold, Pause, Suppress and Close create nothing.
3. Compose: the existing email render builds the email from the approved model slots and layout.
4. Pre-draft checks: the existing email checks run on that email. Any failure means no draft and a reason in the log.
5. Draft: one draft is created in the onboarding mailbox, with CC thanh.nguyen@katalon.com. It is never sent.
6. Review: Linh edits, discards or sends the draft herself.
7. Record: a sent email is detected from the Sent folder and written to the draft log. The engine counters read this log instead of the simulation.

## Guards
- Send is not possible in this mode. The send tool stays disabled and unlisted for every agent.
- One open draft per account. A new draft is skipped while an unsent one exists.
- Draft count per run is capped (proposed 8 a day, matching the 5 to 8 emails a day guidance).
- All journey limits apply unchanged: 6 total, 3 consecutive, 7 days between emails, individual 1 plus 2.
- Customers waiting on an open issue, held accounts and opted-out recipients never get a draft.
- A kill switch file stops all drafting. Its presence is checked before every draft.
- Draft bodies and recipients are never copied into git, reports or the board.

## Draft log (local only, git-ignored)
Fields: account_id, kind (M1 to M4, FU1 to FU3, seat_plan), decision id, draft id, created, state (drafted, sent, discarded), sent date, edited flag.
No body, address or name. The same date and kind feed the Emails sent column on the Milestone tracker.
The edited flag only says whether Linh changed the draft. Learning from edits stays local and is reviewed with her.

## Build steps
- D1 Log and board: build the draft log format and connect it to the Emails sent column. Acceptance: Log not connected disappears only when the log exists.
- D2 Draft maker in dry run: produce the drafts as files in a local folder, no mailbox. Acceptance: boundary tests (email 6 drafted, email 7 not, recipient gap, deadline) pass.
- D3 Mailbox drafts: create drafts in the onboarding mailbox through a connector with draft permission only. Acceptance: a test draft appears, nothing is sent, kill switch stops it.
- D4 Sent detection: read the Sent folder, match by draft id, update the log. Acceptance: sent and discarded drafts are told apart.

## Dependencies
- Mailbox access for onboarding@ with draft permission only, approved by Katalon IT or security. No credential is stored in the repo.
- Today the Gmail rule is read-only. Creating drafts needs Linh to change that rule for drafts only.
- OB-119, OB-121, reply reading and case-state integration. Without them drafts could reach customers waiting for an answer.

## Decisions for Linh
1. Where she reviews: Gmail drafts, the local board, or both.
2. Subject convention that identifies M1 to M4 and FU1 to FU3 in the Sent folder.
3. The daily draft cap.
4. Who requests the mailbox access.
