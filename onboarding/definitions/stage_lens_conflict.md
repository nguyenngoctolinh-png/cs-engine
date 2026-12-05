# M3/M5/M7/M10 stage rule vs the WATU stage in the implementation (evidence-based analysis, 4 Dec 2026)

Status: analysis only. Nothing in the Operating definition, the calculation, CLAUDE.md or stages.md was changed. Linh owns the rules.

## 1. Exact existing rule text
- `CLAUDE.md` lines 11-12: "Adopting: the loop is complete. Driven by feature depth ... " and "Operating: the loop is sustained over 7, 30 and 90 days. Watch only; no nudges unless a signal turns negative."
- `definitions/stages.md` (file dated 30 Nov 2026): Adopting "Create (M3) + Execute (M5) + Review (M7) met and repeating"; Operating "M10 met" (full loop present in each of 7, 30 and 90 days); "Operating -> Adopting: the loop is missing in the last 30 days"; "TODO(Linh): confirm both thresholds."
- `stages.md` header: "Source: katalon-onboarding-framework skill (stage mapping, milestones M1-M10)."

## 2. Exact implementation logic
- Stage and status come from `gold_obj.fct_account_usage_by_timeview` (time_view week, True Platform ENTERPRISE). A user is a WATU in a Monday-Sunday week when `fct_user_usage.is_true_platform_active` is true (15 or more counted actions of the 7 `action_name` values).
- Adopting = WATU 10% to 50% of purchased True licences. Operating = more than 50% (one week is enough). `true_platform_account_stage` is sticky once reached (clock reset 2026-04-06); on-track in a week = stage OPERATING and status green (source: operating-ontrack-candidates skill, project Operating board).
- Used by: the Adopting scope (scan_adopting.json, 109 accounts), Member Gap / Activity Gap classification, the board stage column.

## 3. Original authoritative source and dates
- M1-M10 ladder: `katalon-onboarding-framework` skill. Its signal dictionary was validated 6-7 Jul 2026 and states the ladder is one of TWO lenses: "WATU - the how much gauge" and the ten-milestone ladder "the how far". It says "WATU is a separate lens", and defines reconciliation verdicts: Confirmed Operating, Hollow breadth (WATU above ladder), Cooling (ladder above WATU).
- WATU stage: warehouse model and Operating board (CRM-aligned official metric); sticky-stage clock reset 2026-04-06; Linh's Operating Push (Oct 2026) and the Adopting-to-Operating program (Dec 2026) use it.
- Effective date of the CLAUDE.md and stages.md wording: not recorded (no version history in the folder; stages.md file date 30 Nov 2026 is the earliest evidence).

## 4. Is it a different concept or a true contradiction?
Both, on different points.
| Point | Finding |
|---|---|
| What the stage measures | Different concepts. Ladder = capability reached (Create, Execute, Review, sustained). WATU stage = share of licensed users doing 15+ counted actions in a week. The framework skill itself says they are separate lenses. |
| The stage NAMES | True naming collision. Both lenses call their states Adopting and Operating, and the repo docs describe only the ladder meaning while every list, board and scope uses the WATU meaning. |
| Leaving Operating | True contradiction. stages.md moves Operating back to Adopting when the loop is missing in 30 days. The WATU stage never drops (sticky); the weekly status turns red instead. |
| Entering Operating | Different thresholds: loop sustained in 7, 30 and 90 days versus more than half of licences active in one week. |
| Action threshold wording | Source discrepancy: the framework skill says "more than 15" counted actions; the Operating skill and the warehouse flag use 15 or more. The warehouse flag is authoritative, so 15 or more is used. |

## 5. Affected populations
- The 109 Adopting accounts in scope, all 125 accounts at stage OPERATING and 152 raw ADOPTING accounts (43 Studio + Runtime Engine only, excluded) in `data/accounts.json`.
- The number of accounts where the two lenses disagree cannot be counted today: the pipeline computes the 4 program milestones, not the M1-M10 ladder. Not validated; a ladder run per account is needed.

## 6. Business impact if left unresolved
- A reader of CLAUDE.md can think an account is Operating only after 90 days of loop, while the board counts it as soon as more than half of its licences were active in one week. Targets (+10 to +20 Operating accounts per month) follow the WATU meaning.
- Campaign scope and gap types depend on the WATU lens. An account that is Adopting by WATU but missing part of the loop (for example no run started from True Platform) is handled by the prerequisite check in the advisor, which puts the missing step before any feature. The customer emails use neither stage name.
- Marketing or reporting that mixes the two meanings would over- or under-state progress.

## 7. Recommended resolution (evidence supported, not applied)
1. Keep both lenses; name them differently everywhere: "Usage stage" (WATU, warehouse, used for lists, targets and the Adopting campaign) and "Capability ladder" (M1-M10, used for the onboarding programs and the account report).
2. State in CLAUDE.md and stages.md which lens each sentence describes, and move the "Operating -> Adopting" rule under the ladder only; the usage stage is sticky with a weekly green or red status.
3. Keep the Operating definition and calculation exactly as implemented. Record 15 or more as the threshold, matching the warehouse flag.
4. Run the reconciliation verdict (Hollow breadth, Cooling, Confirmed Operating) for the 109 accounts to size the disagreement before any wording is final.
What the repo does now: unchanged. The advisor and the Adopting program follow the usage stage; the docs conflict is listed as open in `definitions/adopting_advisor.md`.
