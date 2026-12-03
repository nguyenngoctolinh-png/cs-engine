# Final approval register

Phase A update, production sending disabled. DRAFT for go-live: nothing sends today.

Only what still needs Linh. Everything settled by the Finalize instruction, its patches and the Phase A override is Confirmed with the source label "Final Delegated Design Decision" in `decision_register.md` and is not repeated here. Approving anything here is not approval to send (OB-145).

## A. Needs Linh (or Linh and Thanh)
| # | Item | Owner | What is needed | IDs |
|---|---|---|---|---|
| 1 | Allowlist of designated internal and test accounts | Linh | The list (never derived from is_test_account or the Katalon domain); shadow mode only tags and lists candidates | OB-080, OB-158, DEP-23 |
| 2 | Compliance confirmation | Linh and Thanh | Written confirmation before go-live; nobody can certify it in this work; technical items are listed in DEP-24 | OB-156, OB-157 |
| 3 | Go-live | Linh | Her own words; CLAUDE.md sending restrictions stay until then | OB-145 |
| 4 | Missing links and videos | Linh | Release health, Live monitor and Reports links; the "Run the test suite in Studio" and "Create a test suite in True Platform" videos (not verified, not invented) | OB-152, DEP-01 to DEP-05 |
| 5 | Sending tool | Linh | Gmail API from the onboarding mailbox or Mandrill (still open); recommendation: Mandrill or a system with a suppression list and unsubscribe header | OB-090 |
| 6 | 20 October agreement | Linh | Inform the manager that the weekly milestone email agreement is superseded by progress-gated delivery (nobody is contacted by this work) | OB-159, OB-050 |

## B. Open questions that could not be settled (stay Open, never invented)
| Question | Why open | IDs |
|---|---|---|
| Meaningful-progress criteria, independent actions and dependencies per SKU and milestone | Defined in no file; only the `requires` field exists | OB-119 |
| Telemetry latency per source | Not validated; a technical investigation Claude Code can do alone | OB-121 |
| Adopting new-capability journey | New scenario, undefined | OB-142 |
| Length guard that scales with steps | Only a flat 350-word guard exists (onboarding/programs/model.json:1265, onboarding/scripts/check_email_previews.py:120-121); no scaling formula is defined | OB-086 |
| Studio + KRE email route and M3, M4 | Not defined | OB-096 |
| Opt-out scope (address or account) | File says only "immediately" | OB-139 |
| Send log form, go-live date and rule text, source of truth for cases, expiry and commercial details, hold maximum, channels in-app and webinar, daily cap, status vocabulary, user-level monitoring | Preferred options are in implementation_changes.md section 4 | OB-081, OB-082, OB-085, OB-088, OB-089, OB-091, OB-092, OB-093, OB-094, OB-095, OB-097, OB-098, OB-099, OB-100 |

Open IDs in total (28): OB-074, OB-081, OB-082, OB-085, OB-086, OB-088, OB-089, OB-090, OB-091, OB-092, OB-093, OB-094, OB-095, OB-096, OB-097, OB-098, OB-099, OB-100, OB-119, OB-121, OB-139, OB-142, OB-151, OB-152, OB-156, OB-157, OB-158, OB-159.

## C. Proposed rules not settled by the delegation (build in shadow mode; Linh reviews at the shadow review, no separate approval request)
OB-062, OB-063, OB-064, OB-065, OB-068, OB-069, OB-070, OB-072, OB-073, OB-075, OB-076, OB-077, OB-078, OB-079, OB-132, OB-143.

## D. Technical investigations Claude Code can do alone
Telemetry latency per source (OB-121); send log design draft (DEP-10); wording lint checks for thank-you openers and lettered options; recipient validation checks for OB-133; reply classifier design (DEP-12); verification of the DEP-24 items. No customer data is queried without the access already approved.
