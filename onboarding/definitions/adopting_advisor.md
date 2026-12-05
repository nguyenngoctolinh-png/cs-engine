# Adopting to Operating: Product Adoption Advisor (shadow, 4 Dec 2026)

Upgrades the existing Adopting recommendation. It adds no second catalog, scanner or dashboard.

## What is reused
- Features: `adopting/feature_catalog.json`, `features.md`, `signals.md`, `out/latest/feature_scan.json`, the Features tab.
- Usage and gap type: `out/latest/scan_adopting.json` (`ty` A = Member gap, B = Activity gap, F = both missing), the Adopting tab and its account drawer.
- Prerequisites: step ids in `out/latest/step_check.json` and `programs/step_actions.json`.
- Situations and roles: `data/board_blocks/sd.json`, `msinfo.json`.
- Journey limits: `programs/journey_transitions.json`. Routes: `programs/adopting_routes.json` (no limits copied).
- Agent: `adopting-scan-next-feature` (upgraded). Scanner: `all-scan-features` and `/weekly-feature-scan` (extended).

## What was missing and is added
- `adopting/feature_knowledge.json`: outcome, roles, entitlement, prerequisites, workflow situations, complements, adoption evidence, do-not-recommend conditions. 17 of 88 catalog rows are enriched, from existing Linh-approved sources. Every other row has no knowledge, so it is never recommended. Status: derived, pending Linh confirmation.
- `programs/operating_actions.json`: the qualifying Operating actions, versioned apart from the catalog. Source: the `action_name` column comment (7 values). No business weekly list exists in the repo, warehouse or Products Maturity sheet (that sheet is feature maturity).
- `scripts/adopting_advisor.py`, `check_adopting_advisor.py`; output `adopting_advice.json` and `adopting_advice_comparison.md`.

## Rules
- Eligibility is deterministic: ownership, availability, prerequisite steps, already in use, entitlement. The advisor explains and ranks; it never overrides.
- Ordering has no scores: eligible, no admin-page dependency, fits the situation, is the Situations goal, fits an unused role, lower level first, then name. A tie on every criterion is decided by name only and is not a relevance claim.
- Outcomes: Ready to recommend, Needs additional verification, Not suitable, No suitable recommendation. Both-missing accounts get no feature.
- Feature use is recommendation adoption. Operating progress is users at 15. A new feature does not count toward Operating, and a catalog or definition change sends nothing and resets nothing.
- Recommendation record ids depend on the account only, so catalog and knowledge updates keep continuity and counters.

## Conflicts and resolutions
| Conflict | Evidence | Resolution |
|---|---|---|
| First match decides | Row 1 was the first match for 92 of 109 accounts | First match kept as `next_feature` for comparison and as the people lever for Member gap; the advisor picks the feature |
| Studio + KRE exclusion vs Adopting scope | 43 raw Adopting accounts excluded; step_check lists 110 Adopting, scan_adopting 109 (1449573 is Studio + KRE) | Scope follows scan_adopting; no recommendation for excluded accounts |
| Provisional and insufficient evidence | 6 provisional picks, 6 with skipped unknown rows | Unknown prerequisite or entitlement means Needs additional verification, never Ready |
| AI two options (2 Dec) vs entitlement limit | AI only when AI is on for the organization; the admin page is the source | Existing two-option display is unchanged; an AI-dependent feature is never Ready and is held as the with-AI option |
| Internal video link | Catalog row "Bulk configure selected suites" carries a Drive link | Not in knowledge, so not recommended; Ready needs an approved YouTube id or a docs link |
| Primary and Secondary unconfirmed | Not confirmed by Product Management | Tier is not a ranking factor; level is the last tie-break only |
| Feature signals vs counted actions | catalog `signal` is feature use; Operating counts 7 actions | Tracked separately; the record states the counted flag |
| Gap type source | scan_adopting 91 A, 8 B, 10 F; step_check last week gives 97, 2, 11 | scan_adopting (4-week best week, the Operating on-track skill logic) is authoritative; step_check supplies prerequisites only |
| Stage definition in docs | `stages.md` and CLAUDE.md lines 11-12 describe an M3/M5/M7/M10 loop | Implementation and warehouse stage (WATU 10 to 50%, over 50%) win; docs to be corrected by Linh |
| Package label vs observed workflow | 14 True Manual accounts run automation | Observed runs decide the workflow; ownership conflict goes to Needs additional verification |

## Limits
1 initial email and 3 follow-ups, 7 days apart, fit `journey_transitions.json` (3 consecutive, 6 total, 7 days). The total of 6 is shared across journeys. No override.

## Not validated or blocked
Customer-stated needs, replies, cases and external integrations are not wired into this scan. Email wording for the two routes is not rendered. Entitlements (AI, TestCloud types) are only on the admin page. 71 catalog rows have no advisory knowledge.

## Update: recommendation intelligence and email journeys (Dec 2026)

- **Knowledge classes (all 88 catalog entries):** Recommendation knowledge complete; Needs entitlement verification; Needs additional product knowledge; Not applicable to the current Adopting program. Only the first two can be candidates. Report: out/latest/feature_coverage.md.
- **Member Gap: participation first.** Order: license_assignment (admin check), access, approaching_qualification, activation, dormant_usage, broaden_usage. A feature that needs an admin-page check is held and never appears in an email.
- **Activity Gap: deeper use first.** Deeper use of an already-used feature where that activity is the shortfall, before a new feature. Types: Workflow Optimization, Workflow Expansion, Deeper usage of an existing feature.
- **Understanding chain (8 stages):** observed behavior, current workflow, needs, candidates, customer value, validation, next best action, expected behavior. Facts, inferences, hypotheses and unknowns stay separate. An unobservable external integration is never claimed absent.
- **Email routes:** Member Gap and Activity Gap, each 1 initial + 3 follow-ups, at least 7 days apart. Both conditions are reassessed before each send. Counters survive recommendation, language and gap-type changes. Code: scripts/adopting_email.py; output: out/latest/adopting_journeys.json.
- **Weekly Operating Action List:** business source not located. Versioned update mechanism: scripts/operating_actions_update.py (check / apply). Business list, warehouse mappings and feature catalog stay three separate concepts. Missing source is a production dependency.
- **Rule conflict (M3/M5/M7/M10 vs WATU):** see definitions/stage_lens_conflict.md. The Operating definition is unchanged.
- **Production dependencies:** business Operating Action List source; admin-page entitlement checks; reply, case, Jira, Git and CI signal feed; qualified linguistic review of the six language packs; Product Manager tier confirmation; ladder reconciliation for the 109 accounts; check paused accounts (for example Cumberland) before any send.

## Update: acceptance review (4 Dec 2026)
- Four separate states: Analysis Ready (evidence measured), Recommendation Ready (intervention or feature recorded), Content Ready (emails build with no unsupported or mismatched wording), Send Eligible (explicit authorization and production gates; always No in shadow).
- Member Gap review reports an evidence-weighted primary beside the advisor primary: access leads only when users without a project role are material (at least the users still needed, or half of the inactive users). The advisor rule is unchanged until Linh decides.
- Entitlement dependencies are typed: A product-to-SKU knowledge, B account-level entitlement, C individual licence or permission. No new data access is implied.
- Generated by scripts/adopting_acceptance.py, checked by scripts/check_adopting_acceptance.py, shown in the Adopting tab and the Journey Preview Board.

## Update: corrective implementation and quality acceptance (4 Dec 2026)
Shadow. Nothing sent, published or enabled. The acceptance review was accepted as an accurate list of quality issues; recommendations and emails were corrected as below, then re-assessed on the same 109-account snapshot.
- **Participation is evidence-based, not access-first.** Every relevant intervention (licence assignment, access, approaching qualification, activation, dormant usage, broaden usage) is assessed on verified affected members, qualification gap, licence capacity, access evidence from both the warehouse and the portal profile, evidence strength, and whether it closes the gap alone. No numeric threshold. A missing project role does not prove a member needs one. The primary is selected, the others are kept as secondary findings. Access-first went from 38 to 0 accounts: the portal profile contradicts warehouse step c for all 38.
- **Deeper Use and Situations are equal sources of candidates.** Order: eligible, no admin check, relevant, more sources agree, then adoption effort. A tie is reported as a close call with the rival's criteria. 1290458 now selects Scheduling (close call with Release Readiness).
- **A manual feature is never offered to an automated workflow, and the reverse.** The old 'equivalent' bypass was removed.
- **Readiness of members.** For activation and dormant members only a Basic feature is a first task, unless members were active earlier and the team already works in that feature's activity family. Otherwise the feature is not offered and the email is participation only.
- **Feature authorization.** The advisor sets feature_authorized. The renderer reads only that. A held, deferred or unready feature never reaches an email. AI usage is observed usage, not entitlement: no AI-dependent feature without verified eligibility.
- **Follow-ups are per intervention.** FU1 removes the barrier with a resource not yet sent, FU2 shows the practical outcome, FU3 checks fit with priorities, with wording that never implies new licences when capacity is sufficient. An empty or incomplete email is a Hold with a reason.
- **Semantic validation** (scripts/adopting_validate.py) compares each rendered claim with the record and the source data: usage claims, test-type context, named features, resource promises, repeated links, entitlement and AI wording, licence wording, internal terms, inactivity statements, completeness, member readiness and follow-up continuity. Before: 9 finding types across 93 email sets. After: none. A passing check is not proof by itself: rendered journeys were also read.
- **Four readiness states with explicit criteria**, listed in the report. Content Ready is not Send Eligible. Send Eligible stays No while any mandatory guard is unverified.
- **1675257 Draft test cases** (906) are an investigation signal in data/draft_investigation_1675257.json, not a recommendation or a catalog entry. Status transitions are not measurable.
- Before-state files are kept in out/before/ for comparison.

## Update: final content and recommendation quality closure (4 Dec 2026)
Shadow. Nothing sent, published or enabled. No new agent, dashboard or engine; finalized Onboarding rules are untouched.
- **The Initial Email is actionable (Q5).** It carries recognition of existing adoption, the opportunity, ONE concrete action taken from the validated recommendation or participation record (advisor `participation.first_task`), the expected value, a verified resource and a CTA. A feature is not required: the action may be inviting teammates, adding access, opening the latest test run, a weekly Trends look, or one test case. A feature is used only when `feature_authorized` and its customer wording has an approved `action`. If no action is supportable the record is held (`Needs additional verification`), never filled with a held feature. Validator V15 enforces it.
- **Follow-ups keep distinct roles.** Initial = opportunity, value and action. FU1 = review that action, find barriers, enable (never the first email to explain what to do). FU2 = outcome of the original intervention and expectations. FU3 = fit with current priorities.
- **Project-role evidence (38 accounts).** Each record keeps both observations with source and read time, how each source defines a role, the verification step and the impact. Status: agree, contradicted, unverified. The portal text 'unknown' is not a role. Neither source is authoritative; access is only considered when both agree (0 today). An independently supported participation intervention stays eligible.
- **Caveats are classified**: non-invalidating, partial contribution (stated with the remaining gap; a recommendation need not close the whole gap), missing evidence that affects suitability (held), needs verification (held).
- **1290458.** Scheduling is retained on stronger relevance and verified prerequisites; Release Readiness is recorded in `considered_not_retained` because its own counted page is already used by 6 of 16 licensed users and release rhythm is not observable. No customer reply is needed to rank them.
- **Four readiness states stay apart.** Content Ready needs a validated recommendation, actionable guidance and a passed quality review, not only successful rendering. Send Eligible stays 0 while mandatory guards are unverified.
- Previous-round baselines are kept in out/before_closure/ for comparison.

## Final customer-facing content review (4 Dec 2026)
- **Initial Email order:** recognition, "Your team's recent activity" tiles, personalised opportunity, recommended next step, how this could help the team, a verified resource, a natural question. Wording lives in `programs/model.json` (`email.adopting`); logic in `scripts/adopting_email.py`.
- **Tiles:** only verified metrics that support the recommendation, at most three: uploaded results (Studio or Runtime Engine) and runs started in True Platform stay apart, each with its 12-week window; projects carry no window. No metric above zero means the project count only. Counted actions and thresholds never appear. Validator V16 checks every tile against `scan_adopting.json` and the project list.
- **Follow-ups belong to the recommended action.** Tasks (`email.adopting.tasks[...].fu`) and features (`email.adopting.features[...].fu`) carry FU1 (barriers to the action), FU2 (a practical example, not the Initial value statement) and FU3 (intent for the same opportunity). The participation kind adds a short context sentence in FU2. V14 and V17 check this; V18 blocks mechanical wording.
- **Scheduling and Release Readiness** are offered as additions or review aids: no assumption about external scheduling, release cadence or decision process.
- Baselines before this round: `out/before_final_review/`.


## Final acceptance and release readiness (4 Dec 2026)

Value is stated at three levels. The Initial Email states functionality (the recommended action) and workflow improvement (how it helps the team). FU2 states the customer outcome with a practical use case and never repeats the action. Member Gap wording names who can join, the action and why it helps, with no role and no individual usage (roles are unverified or contradicted for every account). Validator V19 blocks invented role words and admin wording. The four failures in check_adopting_emails.py (#5, #10, #11, #18) were test defects; the assertions are now stricter, not weaker, and the file runs inside run_checks. Release readiness keeps four statuses apart; production sending stays not ready until the guards in the report are verified.
