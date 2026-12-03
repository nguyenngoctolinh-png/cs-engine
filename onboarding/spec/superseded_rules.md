# Superseded rules

Phase A update, production sending disabled. DRAFT for go-live: nothing sends today.

Rules retired by the Final Delegated Design Decision. Nothing is deleted and no old document, script or check is edited now: every old rule below stays in force in code and documents until the shadow engine implements its replacement. Exact edits are listed in `implementation_changes.md` section 3. Status in `decision_register.md` section F; conflicts in `conflict_register.md`.

| ID | Rule (old) | Old source file:line | Replaced by | Effective when |
|---|---|---|---|---|
| SR-01 | Support status never holds onboarding; no account is held for support | onboarding/CLAUDE.md:54; onboarding/definitions/issues.md:42; onboarding/lessons.md:32; onboarding/scripts/check_no_support_hold.py:3 | OB-134, OB-135 | when the shadow engine implements it |
| SR-02 | A weekly milestone email is always sent (the 20 October agreement; source not in repo; made with Linh's manager; manager to be informed by Linh) | source not in repo (Linh description, 3 Dec 2026) | OB-050 (progress-gated, weekly is the maximum rate) | when the shadow engine implements it |
| SR-03 | Week n equals milestone n as the delivery plan | onboarding/CLAUDE.md:121 | OB-050 (stays guide-only on the Programs tab) | when the shadow engine implements it |
| SR-04 | Follow-ups: individual at most 2, account at most 3, 7 days apart; maximum per account sequence open | onboarding/definitions/recipients.md:64; onboarding/definitions/recipients.md:65 | OB-103, OB-104, OB-105 | when the shadow engine implements it |
| SR-05 | Visible layout: up to 10 customer addresses, names visible, first-name greeting, BCC above 10 | onboarding/definitions/recipients.md:25; onboarding/definitions/recipients.md:35; onboarding/definitions/recipients.md:36; onboarding/scripts/recipient_rules.py:17 | OB-131 | when the shadow engine implements it |
| SR-06 | To and BCC = licensed members plus Account Admins and Owners only | onboarding/definitions/recipients.md:38; onboarding/scripts/recipient_rules.py:126 | OB-129 | when the shadow engine implements it |
| SR-07 | Katalon-internal addresses and test accounts always excluded | onboarding/definitions/recipients.md:42; onboarding/scripts/recipient_rules.py:12; onboarding/scripts/recipient_rules.py:66; onboarding/scripts/recipient_rules.py:69 | OB-080 (explicit allowlist only) | when the shadow engine implements it |
| SR-08 | Seat email carries the full program, then the account is tracked | onboarding/CLAUDE.md:108; .claude/agents/onboarding/start-scan-new-seats.md:14; onboarding/definitions/recipients.md:73 | OB-128 | when the shadow engine implements it |
| SR-09 | Account Admin fallback is stored and shown as leader | onboarding/definitions/recipients.md:32; onboarding/scripts/recipient_rules.py:42 | OB-130 | when the shadow engine implements it |
| SR-10 | Real reply or referral stops the account sequence | onboarding/definitions/recipients.md:56; onboarding/definitions/recipients.md:59 | OB-137, OB-138 (pause, handle, reassess) | when the shadow engine implements it |

Not superseded: "Linh sends every customer email" (CLAUDE.md:15) stays until Linh says go-live in her own words (OB-145).
