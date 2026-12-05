# Adoption & Operating Playbook
**Version 1.0 | 4 December 2026 | Business design draft — shadow implementation only**

## 1. Purpose and scope
Help customers realize value from purchased capabilities through evidence-led, progressive recommendations. Adopting aims to reach Operating; Operating aims to sustain and develop customer value. Scope: True Automation (16 catalog entries), True Manual (39), TestCloud (6). Exclude standalone Studio + KRE journeys from these two stages; retain Studio/KRE evidence for True Automation. Onboarding rules remain unchanged.

Authority: existing approved lifecycle, recipient, suppression, history and release controls prevail. This playbook proposes strategy logic, not new production authorization. Do not resolve conflicting stage definitions or invent an Operating Action List. Product catalog, business action catalog and strategy library must be independently versioned.

## 2. Customer understanding
Build account × purchased capability profiles, with user/project-level evidence where available. Record purchased capabilities and entitlement; people/roles/access/participation; product behavior; connected workflows; needs/value; strategic opportunities. Preserve source, observation window, watermark, scope and evidence IDs. Distinguish observed fact, confirmed need, supported inference, hypothesis and unknown. Missing telemetry is not proof of non-use. External workflows remain unknown unless verified.

Workflow maturity (proposed): W0 unknown; W1 established; W2 repeated; W3 integrated; W4 optimized with outcome evidence. Assign per workflow, not per account. Opportunities: participation, efficiency, capability depth, workflow connection. Decide Develop, Investigate or Monitor before selecting a strategy.

## 3. Strategy selection
Eligibility gates: package applicability, account/user entitlement, availability, technical prerequisites, customer restrictions, workflow relevance and sufficient evidence. Unknown → Verify; incompatible → Exclude. Never use a ranking score to bypass a gate. Compare candidates rather than first-match. Proposed experimental ranking (0–5 each): customer value 30%, evidence 25%, workflow relevance 20%, feasibility 15%, lifecycle contribution 10%. Within five points, investigate discriminating evidence; do not force a winner. These weights are not approved production rules. Allow No Recommendation.

## 4. Feature relationships and bundles
PRE = verified technical prerequisite; COM = complementary; PRO = logical value progression; ALT = alternative; CON = conditional extension. Do not confuse PRO with PRE. Split compound catalog entries into capability-level references without changing original catalog IDs. Each bundle has one customer objective, one primary action and up to two supporting capabilities; conditional extensions require their own evidence. The following are proposed bundles, not verified compatibility claims.

| ID | Bundle | Candidate capabilities |
|---|---|---|
| B01 | Reusable repository | Manual cases / enhanced list / fields and tags |
| B02 | Shared steps | Shared test cases / Agent Rules (AI gate) |
| B03 | Data coverage | Dataset execution / Run with AI (conditional) |
| B04 | Manual execution | Manual suites / manual runs |
| B05 | Recurring manual testing | Manual scheduling / manual suites |
| B06 | Automation execution | Automated suites / orchestration |
| B07 | Execution setup | Orchestration / bulk configure |
| B08 | Recurring automation | Scheduling / Live Monitor |
| B09 | Maintenance | Version comparison / update during execution |
| B10 | Centralized results | Upload reports / core dashboards |
| B11 | Detailed review | Deep Reports and sharing |
| B12 | Quality trends | Analytics / Trends / fields and tags |
| B13 | Manual visibility | TestPak progress / Live Monitor |
| B14 | Defect workflow | Jira or ADO integration / optional Jira fields |
| B15 | Coverage | Requirement links / traceability report |
| B16 | Release review | Release Readiness / Deep Reports |
| B17 | Cross-project quality | Multi-project Release Health / Release Readiness |
| B18 | AI design | AI planning / review or edit generated cases |
| B19 | AI feedback | Discard feedback / memory suggestions / personalization |
| B20 | AI governance | Account settings / project context / Agent Rules |
| B21 | AI context | Knowledge sources / live Jira context / conversation context |
| B22 | Environment coverage | Run with AI / TestCloud browser selection |
| B23 | Environment investigation | Deep Reports / Live Testing / browser picker |
| B24 | Private execution | Tunnel selection / Run with AI on TestCloud |

## 5. Progressive strategy library
S1–S4 are capability steps, not email numbers. Skip completed or irrelevant steps; advance only with evidence of readiness. Each row specifies action → intended value → observable behavior. Observable behavior is a proposed signal, not proof of customer outcome. TA = True Automation; TM = True Manual; TC = TestCloud.

### AS01 — Test Asset Organization
Applicability: TA/TM. Entry: Existing assets and organization/reuse opportunity. Target: Testers, Test Leads.

| Step | Feature / bundle | Rationale | Expected behavior |
|---|---|---|---|
| S1 | TA suites; TM cases + enhanced list | Organize assets | Assets organized |
| S2 | Fields & Tags | Find relevant tests | Metadata used |
| S3 | TA reusable suites; TM shared cases or datasets | Reduce repeated preparation | Assets reused |
| S4 | TA orchestration; TM suites + runs | Put assets to work | Execution uses assets |

Exit: relevant workflow objective evidenced, lifecycle exit, explicit deferral, or intervention limit. Measure customer outcome separately from usage.

### AS02 — Repeatable Test Execution
Applicability: TA/TM. Entry: Ready assets and recurring testing need. Target: Testers, automation engineers, leads.

| Step | Feature / bundle | Rationale | Expected behavior |
|---|---|---|---|
| S1 | B06 TA / B04 TM | Establish execution scope | Execution from scope |
| S2 | B07 TA / reusable manual suites TM | Simplify preparation | Configuration or scope reused |
| S3 | B08 TA / B05 TM | Coordinate recurring testing | Schedule and corresponding runs; manual runs require people |
| S4 | B11 + Live Monitor or TestPak | Review outcomes | Review after execution |

Exit: relevant workflow objective evidenced, lifecycle exit, explicit deferral, or intervention limit. Measure customer outcome separately from usage.

### AS03 — Test Maintenance Efficiency
Applicability: TM. Entry: Changes or repeated steps evidenced. Target: Test designers, leads.

| Step | Feature / bundle | Rationale | Expected behavior |
|---|---|---|---|
| S1 | Enhanced list + tags | Identify maintenance scope | Scope identified |
| S2 | Shared cases if eligible | Reduce repeated steps | Shared steps reused |
| S3 | Compare versions | Understand changes | Version review |
| S4 | Update during execution | Maintain relevant tests | Updated test used |

Exit: relevant workflow objective evidenced, lifecycle exit, explicit deferral, or intervention limit. Measure customer outcome separately from usage.

### AS04 — Quality Intelligence
Applicability: TA/TM. Entry: Results exist and review opportunity. Target: Testers, leads, QA managers.

| Step | Feature / bundle | Rationale | Expected behavior |
|---|---|---|---|
| S1 | B11 | Understand individual outcomes | Results reviewed |
| S2 | Live Monitor + Analytics | Monitor overall outcomes | Dashboard review |
| S3 | B12 | Understand changes by scope | Trend or filtered review |
| S4 | Shared results review | Embed insights in team workflow | Repeated review; separate collaboration evidence |

Exit: relevant workflow objective evidenced, lifecycle exit, explicit deferral, or intervention limit. Measure customer outcome separately from usage.

### AS05 — Failure Investigation & Resolution
Applicability: TA/TM/TC. Entry: Failures and investigation opportunity. Target: Testers, defect owners.

| Step | Feature / bundle | Rationale | Expected behavior |
|---|---|---|---|
| S1 | Deep Reports | Understand failure | Failed results reviewed |
| S2 | Trends/tags or B23 if environment-related | Narrow investigation | Pattern analysis or reproduction |
| S3 | B14 if integration relevant | Transfer findings | Linked defect |
| S4 | TA triage agents if authorized, otherwise reports | Improve investigation | Relevant triage activity |

Exit: relevant workflow objective evidenced, lifecycle exit, explicit deferral, or intervention limit. Measure customer outcome separately from usage.

### AS06 — Coverage & Traceability
Applicability: TA/TM. Entry: Requirements and coverage need. Target: QA leads, BAs, designers.

| Step | Feature / bundle | Rationale | Expected behavior |
|---|---|---|---|
| S1 | Requirement links | Connect tests to requirements | Links created |
| S2 | Fields/tags + suites | Define scope | Tests organized |
| S3 | Traceability report | Review coverage evidence | Traceability reviewed |
| S4 | Test creation or eligible AI planning | Address verified gaps | New tests reviewed and linked |

Exit: relevant workflow objective evidenced, lifecycle exit, explicit deferral, or intervention limit. Measure customer outcome separately from usage.

### AS07 — Release Quality Management
Applicability: TA/TM. Entry: Verified release review need. Target: QA managers, release owners.

| Step | Feature / bundle | Rationale | Expected behavior |
|---|---|---|---|
| S1 | Deep Reports + core dashboards | Project visibility | Project results reviewed |
| S2 | Fields/tags + Trends | Define relevant scope | Scoped review |
| S3 | Release Readiness | Review release evidence | Release dashboard reviewed |
| S4 | TA B17 if shared release; TM sharing | Extend visibility | Relevant release scope reviewed |

Exit: relevant workflow objective evidenced, lifecycle exit, explicit deferral, or intervention limit. Measure customer outcome separately from usage.

### AS08 — AI-assisted Test Productivity
Applicability: TA/TM/TC. Entry: Relevant task and verified AI permission. Target: Test designers, testers.

| Step | Feature / bundle | Rationale | Expected behavior |
|---|---|---|---|
| S1 | AI planning or Run with AI | Start relevant task | Task performed |
| S2 | Review generated assets or results | Validate output | Review evidenced |
| S3 | Shared cases/datasets/browser selection as applicable | Extend proven workflow | Extension used |
| S4 | Agent Rules or results review | Integrate controlled usage | Repeated reviewed use |

Exit: relevant workflow objective evidenced, lifecycle exit, explicit deferral, or intervention limit. Measure customer outcome separately from usage.

### AS09 — AI Consistency & Governance
Applicability: TM. Entry: AI usage and context/standards need. Target: Admins, leads, AI users.

| Step | Feature / bundle | Rationale | Expected behavior |
|---|---|---|---|
| S1 | Account settings + project context | Verify governance | Permission/config verified |
| S2 | Agent Rules + knowledge sources | Provide instructions | Context configured |
| S3 | Discard feedback + memory suggestions | Review corrections | Feedback reviewed |
| S4 | Conversation context + personalization | Maintain consistency | Relevant context reused |

Exit: relevant workflow objective evidenced, lifecycle exit, explicit deferral, or intervention limit. Measure customer outcome separately from usage.

### AS10 — Execution Environment Expansion
Applicability: TA/TM/TC. Entry: Browser/device/private access/capacity need. Target: Testers, infrastructure admins.

| Step | Feature / bundle | Rationale | Expected behavior |
|---|---|---|---|
| S1 | TestCloud readiness; Tunnel if needed | Verify access | Environment ready |
| S2 | TA cloud execution / TM authorized Run with AI | Execute on target | Target execution |
| S3 | Browser selection / Live Testing / Private Devices | Expand relevant coverage | Environment-specific use |
| S4 | Capacity monitoring + reports | Review and optimize | Capacity or outcome reviewed |

Exit: relevant workflow objective evidenced, lifecycle exit, explicit deferral, or intervention limit. Measure customer outcome separately from usage.

## 6. Adopting interventions
Member Gap: member condition false, activity condition true. Prioritize access verification, assigned/activated users, dormant relevant users and near-qualified participants. Invite appropriate users into an existing valuable workflow; do not automatically upsell or introduce advanced features. Activity Gap: inverse; deepen relevant work, not arbitrary counted clicks. Both missing: out of current intervention scope. Unknown: hold. Preserve authoritative stage rules; do not invent thresholds.

## 7. Operating modes
| Mode | Trigger | Decision |
|---|---|---|
| Sustain | Stable workflow, no concrete opportunity | Monitor; no mandatory email |
| Optimize | Evidence of avoidable effort | Improve existing workflow |
| Deepen | Established capability with relevant depth opportunity | Extend current capability |
| Expand | Verified adjacent need | Use entitled capability; commercial opportunity separate |
| Recover | Meaningful decline or disruption | Investigate first; coordinate support; pause conflicting development |

Observe participation, continuity, depth, breadth, reliability and evolution. Newly Operating is a monitoring flag, not a stage. Warehouse color changes trigger investigation, not a diagnosis. Define decline thresholds and stability windows only after validation. Proposed Operating policy: weekly evaluation, trigger-based outreach, maximum 4 proactive emails per 42-day intervention, rolling 7-day recipient interval, FU1–FU2, 30-day development cooldown. NOT approved; shadow only until business owner confirms. Recovery/customer-requested support must respect suppression and support coordination. Existing Adopting policy: 4 proactive emails / 28 days from confirmed initial send, rolling 7-day recipient interval, no automatic reopen. Verify against authoritative configuration before implementing.

## 8. Progression and communication
| Evidence | Decision |
|---|---|
| Workflow completed | Advance to next relevant step |
| Several steps completed independently | Skip completed steps |
| Feature used but workflow incomplete / partial progress | Continue current step; targeted enablement |
| No progress with reliable evidence | FU1 barrier discovery; then FU2 value discovery; FU3 intent clarification if allowed |
| New behavior or alternative capability | Reassess; replace only with stronger evidence and rationale |
| New release | Assess relevance; no automatic email |
| Insufficient evidence | Hold and verify |
| Customer says later / no need | Defer or close; silence is unknown |
| Entitlement invalidated | Hold or replace with eligible alternative |
| Operating reached | Close Adopting; monitor stability |
| Strategy completed but gap remains | Reassess; no automatic new intervention |
| Operating decline | Investigate recovery |
| Cap/deadline reached | Close; monitor; no automatic reopen |

Strategy step is not email number. Examples: S1→S2→S3→S4; S1→FU1→S2→S3; S1→FU1→FU2→FU3; S1→S3 if S2 independently completed. All proactive messages share the same cap; replacements preserve counters, history and deadline. Respect account/individual overlap and recipient-level frequency. Follow-up objective: action barrier, customer outcome, capability intent respectively. Do not repeat the same action as three differently worded emails.

## 9. Email design
Use verified customer context, evidence tiles (up to three, correct windows), continuity with previous recommendation, concrete primary action, practical value, relevant workflow direction and reply CTA. Include verified product links; no internal KPI language, unsupported promises or invented customer needs. Keep existing approved content length and localization rules; English fallback where preference or qualified review missing. No unapproved AI guidance. Render drafts in existing board; do not send. Workflow direction card is a proposed replacement for onboarding milestone bar in progressive adoption emails only.

## 10. Monitoring and persistent decision record
Persist account/capability/journey IDs, lifecycle and gap/mode, strategy and step IDs, catalog/action/strategy versions, evidence IDs and baseline/watermark, confirmed/inferred/unknown needs, candidates and exclusions, entitlement and prerequisite evidence, target roles/recipient plan, action/outcome/expected behavior, previous recommendation and replacement reason, progress state, counters/deadline, guards, decision and reason. Record confirmed send separately from render; no fabricated history. Track delivery, action, capability, workflow, participation, continuity, lifecycle and customer outcome separately. Temporal association is not causality. Weekly catalog updates do not reset counters or count as behavior.

## 11. Historical case review (not send authorization)
Prior design discussion reported 109 Adopting (91 Member, 8 Activity, 10 out of scope) and 80 Operating. These counts are historical, not a fresh portfolio validation in this compilation. Momentum 1005214: AS04 participation-first using existing results; verify access and roles. Merchants Fleet 1290458: compare AS02 scheduling versus AS04; external scheduling/cadence unknown. Cityway 1720444: AS07 conditional on shared release scope; AS04 alternative. 1675257: investigate test readiness rather than force recommendation. Operating 1293947/1685894: color decline triggers investigation; 1398402: newly Operating stability monitoring. Revalidate all source facts and windows before rendering customer-facing content. No case is asserted send eligible.

## 12. Acceptance criteria
- AC01: S1 complete → next step.
- AC02: Multiple steps independently complete → skip.
- AC03: Partial progress → targeted continuation.
- AC04: No progress → distinct FU1/FU2/FU3 within cap.
- AC05: Progress after FU1 → resume strategy.
- AC06: Alternative capability → evidence-led reassessment.
- AC07: Irrelevant release → no outreach.
- AC08: Relevant release → versioned replacement.
- AC09: Entitlement change → hold.
- AC10: Operating reached → close Adopting.
- AC11: Strategy complete but gap remains → reassess without reopen.
- AC12: Operating decline → recovery investigation.
- AC13: Cap/deadline reached → close.
- AC14: Reply/case hold respected.
- AC15: Unknown evidence → hold.
- AC16: Replacement preserves history/counters.
- AC17: Stable Operating → monitor only.
- AC18: Operating completion → proposed cooldown in shadow.

All tests pending for this new design. Test synthetic transitions separately from real account evidence. Run full existing regression, mutation/boundary tests, restart/idempotency and rendered board checks. No weakening old tests. Report Pass/Fail/Not Validated with evidence.

## 13. Eight-agent execution contract
Reuse existing architecture; no duplicate engine. Trigger identifies eligible opportunities and wakes. Guard evaluates lifecycle, holds, replies and support. Recipient verifies roles, visibility, opt-outs and frequency context. Evidence reconstructs workflow and evaluates progress. Planner compares eligible strategies, persists decisions and chooses next action. Content renders approved slots only. Release rechecks guards, entitlement, authorization and records confirmed delivery; shadow only. Monitor tracks outcomes and wakes evaluation. Maintain fixed precedence and early stops from existing technical design; reconcile source conflicts explicitly. Do not use LLM output as authorization or verified fact.

## 14. Implementation handoff and unresolved dependencies
First audit existing code and map this playbook to existing modules, catalog IDs, advisor, ledger and board. Validate catalog relationships and feature-level signals; produce coverage matrix. Implement strategy selection and progression in shadow, preserving prior routes and safeguards. Evaluate all 99 in-scope Adopting accounts and Operating accounts where sufficient evidence exists; report Investigate/Monitor/No Recommendation rather than forcing a sequence. Show selected and rejected candidates, reasons, full email paths and readiness (analysis/recommendation/content/send). Reuse shared localization, history, recipient and release controls. No production send, publish, automation enablement, access expansion or git commit without explicit authorization.

Open dependencies: official versioned Operating Action List and stage-lens reconciliation; account/user entitlement and AI restrictions; source-specific freshness; reliable feature completion signals; external CI/Jira/Git evidence; support/reply/bounce and historical send coverage; Operating feature-level usage, decline thresholds and cadence approval; qualified localization review; verified links and technical compatibility. Ranking weights and bundle relationships are proposed. Business owner approves policy changes; Claude verifies feasibility and reports blockers, not substitutes business decisions.

## Appendix A. Source catalog and relationship intake
The following 61 entries are copied from the exact archive `cs-engine(1).zip`, `cs-engine/onboarding/adopting/feature_catalog.json`, last_scan 2026-12-02. Catalog signal/counting claims are source assertions, not independently verified business rules. Each entry preserves source usage context and next step; technical PRE/COM/PRO/ALT/CON mapping must be validated before production. Internal videos are not included as customer links.

### True Automation (16)

**TA-01 — Multi-project Release Health** (appendix reference, not canonical ID)

- Value/context: Assess releases across several projects in one Release Health dashboard. Several teams or projects share one release.
- Source next step: Open Release Health and add the other projects.
- Source signal: Release health page opened by 107 users since Nov 11. Cross-project dashboard events: 30 users.
- Source counted: Yes — Opening Release health counts (view_dashboard). fct_user_activity view_page /project/{id}/home/release-health: 107 users, 2,302 views since Nov 11.
- Documentation: [Explore the dashboard](https://docs.katalon.com/katalon-platform/analyze/about-the-release-quality-dashboard#explore-the-dashboard)

**TA-02 — Bulk configure selected suites in an automated run** (appendix reference, not canonical ID)

- Value/context: Select several suites or collections and set profiles, environments and run mode together. Runs have many suites with the same setup.
- Source next step: Bulk configure, then Run Now or Schedule.
- Source signal: No bulk-configure event found in the data.
- Source counted: No — The run it starts counts. The configure step does not.
- Documentation: [Create an automated test run: select several suites and Configure](https://docs.katalon.com/katalon-platform/execute/automated-executions/create-an-automated-test-run#create-an-automated-test-run)

**TA-03 — Upload automated test reports** (appendix reference, not canonical ID)

- Value/context: Ingests results from Katalon Studio or frameworks (Playwright, Pytest, Jest, Robot, etc.). Team already automates elsewhere and wants results in one place.
- Source next step: Add linkages and custom fields once reporting needs deepen.
- Source signal: Automated test results present with no linked requirements or custom fields.
- Source counted: No — Uploads are not a counted action. They only fill Reports.
- Documentation: [Report Uploader: upload with the CLI](https://docs.katalon.com/katalon-platform/integrations/ci-cd/report-uploader-integration#upload-test-reports-using-report-uploader-in-cli); [Studio: upload reports automatically](https://docs.katalon.com/katalon-platform/integrations/codeless-automation-tool/katalon-studio-integration#upload-test-report-automatically)

**TA-04 — Automated Test Suites** (appendix reference, not canonical ID)

- Value/context: Groups related automated test cases (Smoke, Regression) for shared execution and reporting. More than a few automated cases exist and need a defined execution scope.
- Source next step: Add Automated Test Run orchestration once a repo is ready to sync.
- Source signal: Automated-type test suites created; test cases attached to at least one.
- Source counted: Yes — Creating a suite in True Platform counts (create_test_suite).
- Documentation: [Create a test suite manually](https://docs.katalon.com/katalon-platform/create-tests/create-new-test-suite-and-add-test-cases#create-test-suite-manually)

**TA-05 — Core Dashboards for automation health (Live Monitor, Analytics & Trends)** (appendix reference, not canonical ID)

- Value/context: At-a-glance view of automated run health, pass rate, and coverage trend. Daily/weekly check-ins on automation status without digging into raw data.
- Source next step: Graduate to Deep Reports (Defect Trends, Coverage) for root-cause work.
- Source signal: Dashboard views logged (view_page / dashboard_interacted events).
- Source counted: Yes — Opening Dashboards, Trends or Live monitor counts (view_dashboard).
- Documentation: [Navigate Analytics & Trends](https://docs.katalon.com/katalon-platform/analyze/about-the-analytics-and-trends-dashboard#navigate-the-analytics--trends-dashboard)

**TA-06 — Automated Test Run orchestration** (appendix reference, not canonical ID)

- Value/context: Syncs Git-connected test artifacts and executes/orchestrates automated runs centrally. Automation already exists in source control and needs central tracking.
- Source next step: Add scheduling next so runs trigger without manual initiation.
- Source signal: Runs sourced from synced repositories vs. one-off ZIP uploads.
- Source counted: Yes — A run with a job on a Local Agent or TestCloud counts (execute_test_case).
- Documentation: [Create an automated test run](https://docs.katalon.com/katalon-platform/execute/automated-executions/create-an-automated-test-run#create-an-automated-test-run); [Create a command-line test run](https://docs.katalon.com/katalon-platform/execute/automated-executions/create-an-automated-test-run#create-a-command-line-test-run)

**TA-07 — Scheduling automated test runs** (appendix reference, not canonical ID)

- Value/context: Sets a recurring time (nightly, pre-release) for automated regression to execute unattended. Nightly regression, pre-release checks, or any recurring automation cadence.
- Source next step: Pair with Jira/ADO integration to auto-file defects from scheduled failures.
- Source signal: create-test-schedule / schedule-test-run actions present for automated runs.
- Source counted: Yes — The scheduled run counts once it produces results. Creating the schedule does not.
- Documentation: [Schedule and manage test runs](https://docs.katalon.com/katalon-platform/execute/automated-executions/create-an-automated-test-run#schedule-and-manage-test-runs); [Manage scheduled runs](https://docs.katalon.com/katalon-platform/execute/automated-executions/create-an-automated-test-run#manage-scheduled-runs)

**TA-08 — Customizable Fields & Tags on automated entities** (appendix reference, not canonical ID)

- Value/context: Adds metadata (priority, module, release, framework) to automated cases and runs. Team needs to slice automated results by project phase, feature area, or suite.
- Source next step: Use tagged data to build filtered dashboards for stakeholder reporting.
- Source signal: Custom-field/tag actions logged; automated entities tagged beyond defaults.
- Source counted: No — Custom field and tag events are not in the counted sources.
- Documentation: [Add a customizable field](https://docs.katalon.com/katalon-platform/administer/administration-and-licensing-alternate/manage-systems/configurations/customizable-fields#adding-a-custom-field); [Add a value to a field or Tag](https://docs.katalon.com/katalon-platform/project-settings/manage-system-fields-and-tags#add-a-value)

**TA-09 — Linkages: Requirements to Automated Test Cases** (appendix reference, not canonical ID)

- Value/context: Connects automated test cases to Jira/ADO requirements and defects for traceability. Need to prove which requirements are automated, or trace a defect to its automated test.
- Source next step: Layer on the Requirement Traceability Report once linkages are populated.
- Source signal: Linkage records present between automated test cases and requirements/defects.
- Source counted: No — Linkage events are not in the counted sources.
- Documentation: [Linkages on a test case](https://docs.katalon.com/katalon-platform/create-tests/manage-test-cases#linkages); [Add or remove linkages](https://docs.katalon.com/katalon-platform/create-tests/manage-test-cases#add-or-remove-linkages)

**TA-10 — Jira/ADO defect integration from automated failures** (appendix reference, not canonical ID)

- Value/context: Links a failed automated result directly to a Jira/Azure DevOps issue for tracking. An automated run fails and the team needs to file or track a bug against it.
- Source next step: Add the Bug Reporter AI agent to draft tickets automatically from failures.
- Source signal: Jira/defect-linking actions present on automated results.
- Source counted: No — Jira and defect events are not in the counted sources.
- Documentation: [Create a bug from a test result](https://docs.katalon.com/katalon-platform/execute/report-bugs-from-test-results#create-a-bug-from-a-test-result); [Configure Jira at project level](https://docs.katalon.com/katalon-platform/integrations/alm-and-test-management/jira-integration#configure-jira-integration-at-project-level); [Push results to Azure DevOps](https://docs.katalon.com/katalon-platform/integrations/alm-and-test-management/manage-azure-devops-integration#push-test-results-to-azure-devops)

**TA-11 — Deep Reports & sharing for automation** (appendix reference, not canonical ID)

- Value/context: Drills into automation-specific analysis (Defect Trends, Coverage) and shares outside the team. Investigating a flaky suite or informing stakeholders beyond the core team.
- Source next step: Move to the Release Readiness dashboard for release-gate decisions.
- Source signal: Report views beyond dashboards; share-execution-report actions logged.
- Source counted: Yes — Opening the Reports page counts (view_report).
- Documentation: [Read the Test Results Analysis report](https://docs.katalon.com/katalon-platform/analyze/reports/test-results-analysis-report#read-the-report); [Test Runs Analysis report features](https://docs.katalon.com/katalon-platform/analyze/reports/test-runs-analysis-report#report-features)

**TA-12 — Katalon AI Assistant: automation-ready Test Planning & Generation** (appendix reference, not canonical ID)

- Value/context: Turns an uploaded requirement into refined test cases scoped for automation. A new requirement needs fast automated coverage, or existing coverage has gaps.
- Source next step: Highest-leverage feature for teams still scripting every case by hand.
- Source signal: AI-generated test cases present; requirement-linked generation events logged.
- Source counted: Yes — Each message to Katalon AI counts. Saved test cases count as create_test_case.
- Documentation: [Plan and design tests with Katalon AI](https://docs.katalon.com/katalon-platform/use-katalon-ai-across-the-testing-life-cycle#plan-and-design-tests); [Refine requirements and generate tests](https://docs.katalon.com/katalon-platform/katalon-ai-assistant#refine-requirements-and-generate-test-cases)

**TA-13 — Failure Triage, Root Cause & Bug Reporter agents** (appendix reference, not canonical ID)

- Value/context: AI classifies an automated failure (bug/script issue/flaky) and can draft the ticket. Investigating automated failures at scale, where manual triage is a bottleneck.
- Source next step: Roll out once basic Jira/ADO linking is already routine.
- Source signal: Root Cause Analyzer / Bug Reporter agent invocations logged.
- Source counted: Yes — Each message to Katalon AI counts (interact_katalon_ai).
- Documentation: [AI Failure Grouping](https://docs.katalon.com/katalon-platform/analyze/reports-and-analytics-features#ai-failure-grouping); [Analyze automation error patterns](https://docs.katalon.com/katalon-platform/analytics/test-results-failures/analyze-automation-error-patterns#steps-to-analyze-automation-error-patterns); [Katalon AI: file a bug from a failure](https://docs.katalon.com/katalon-platform/katalon-ai-assistant#specialized-workflows)

**TA-14 — Requirement Traceability Report (automation evidence, compliance)** (appendix reference, not canonical ID)

- Value/context: End-to-end requirement-to-automated-test-to-execution-to-defect chain as audit evidence. Regulated environments (FDA 21 CFR Part 11, ISO 13485) need automation audit proof.
- Source next step: Flag specifically to regulated-industry accounts (healthcare, finance, medtech).
- Source signal: Report accessed; high requirement-to-automated-test linkage coverage.
- Source counted: No — Its page is not in the counted list: reports, dashboards, trends, live monitor, release health.
- Documentation: [Steps to analyze traceability](https://docs.katalon.com/katalon-platform/analytics/test-coverage/analyze-requirement-traceability#steps-to-analyze-requirement-traceability); [Traceability matrix view](https://docs.katalon.com/katalon-platform/analyze/reports/requirement-traceability-report#traceability-matrix-view)

**TA-15 — Test Execution Cloud at scale + Production Insights** (appendix reference, not canonical ID)

- Value/context: Cloud-scale cross-browser/device execution, plus telemetry that auto-generates missing regression tests. Coverage gaps vs. real user behavior are unknown, or infra scaling blocks progress.
- Source next step: Position for mature accounts already strong across Intermediate features.
- Source signal: Production Insights configured; tests auto-generated from real user journeys.
- Source counted: Yes — Runs on TestCloud count. Production Insights events do not.
- Documentation: [Test Execution - Cloud overview](https://docs.katalon.com/katalon-testcloud/testcloud-overview); [Enable parallel test case execution](https://docs.katalon.com/katalon-testcloud/parallel-test-case-execution#enable-parallel-test-case-execution)

**TA-16 — Release Readiness dashboard & MCP entity management** (appendix reference, not canonical ID)

- Value/context: Cross-project release-gate view for automated coverage, plus programmatic entity management via MCP. Multiple teams/projects need a shared go/no-go signal, or workflows need automation.
- Source next step: Reserve for your most sophisticated, platform-mature accounts.
- Source signal: Release Readiness dashboard views; MCP server entity actions logged.
- Source counted: Yes — Opening Release health counts (view_dashboard). MCP actions do not.
- Documentation: [Explore the dashboard](https://docs.katalon.com/katalon-platform/analyze/about-the-release-quality-dashboard#explore-the-dashboard); [MCP server: example use cases](https://docs.katalon.com/katalon-platform/testops-mcp-server#example-use-cases)

### True Manual (39)

**TM-01 — Katalon AI reads the live Jira issue for synced records** (appendix reference, not canonical ID)

- Value/context: Katalon AI reads the current Jira issue for synced requirements, and falls back to the Katalon True copy. A requirement synced from Jira may have changed since the last sync.
- Source next step: Ask Katalon AI for the current status of one Jira-synced requirement.
- Source signal: Needs Katalon AI on and a Jira connection. No event found for live Jira reads. 213 users messaged Katalon AI since Nov 19.
- Source counted: Yes — The chat message counts as interact_katalon_ai: 213 users since Nov 19 (fct_trueplatform_user_active_action). No event isolates live Jira reads.
- Documentation: [Use a connected app in a chat](https://docs.katalon.com/katalon-platform/connect-external-apps-to-katalon-ai-assistant#use-a-connected-app-in-a-chat); [Use Jira-mapped requirement fields](https://docs.katalon.com/katalon-platform/katalon-ai-assistant#use-jira-mapped-requirement-fields)

**TM-02 — Custom Instructions are replaced by Agent Rules** (appendix reference, not canonical ID)

- Value/context: Custom Instructions retire account by account; suggested rules move to Agent Rules for admin review. Your team used Custom Instructions and the dialog disappears from your account.
- Source next step: A project admin reviews each suggested rule and accepts or dismisses it.
- Source signal: Needs Katalon AI on. Agent Rules page opened by 13 users since Nov 19; Custom Instructions page by 1 user.
- Source counted: No — Settings pages are not counted. Messages sent in the chat count separately.
- Documentation: [Custom instructions moved to Agent Rules](https://docs.katalon.com/katalon-platform/ai-settings#custom-instructions-moved-to-agent-rules); [Review suggested rules](https://docs.katalon.com/katalon-platform/ai-settings#review-suggested-rules)

**TM-03 — Choose context and knowledge sources per conversation** (appendix reference, not canonical ID)

- Value/context: Turn Knowledge Base and Project memory on or off for a single Katalon AI conversation. A chat should use only some of the project context.
- Source next step: Switch Project memory off in one chat and compare answers.
- Source signal: Needs Katalon AI on for the account. Sources toggled by 4 users since Nov 11.
- Source counted: No — Toggle event kai_conversation_source_toggled is not one of the seven counted actions. Messages sent in the chat count separately.
- Documentation: [Turn a source off for one conversation](https://docs.katalon.com/katalon-platform/ai-settings#turn-a-source-off-for-one-conversation); [Choose context and knowledge sources for a conversation](https://docs.katalon.com/katalon-platform/katalon-ai-assistant#choose-context-and-knowledge-sources-for-a-conversation)

**TM-04 — Automatic tags for Agent Rules** (appendix reference, not canonical ID)

- Value/context: Katalon AI gives a tag to any rule added or imported without a valid one. Team adds or imports many Agent Rules.
- Source next step: Import one rule and check the tag it receives.
- Source signal: Needs Katalon AI on for the account. Agent Rules page opened by 21 users since Nov 11.
- Source counted: No — Settings pages are not counted.
- Documentation: [Automatic tags](https://docs.katalon.com/katalon-platform/ai-settings#automatic-tags)

**TM-05 — Dismiss all suggested rules or memories** (appendix reference, not canonical ID)

- Value/context: Clears every suggested rule or memory waiting for review in one click. Many suggestions wait and none are useful.
- Source next step: Review the suggestions, then dismiss the ones you do not need.
- Source signal: Needs Katalon AI on for the account. No event found in the data yet.
- Source counted: No — Settings pages are not counted.
- Documentation: [Review suggested rules](https://docs.katalon.com/katalon-platform/ai-settings#review-suggested-rules); [Review suggested memories](https://docs.katalon.com/katalon-platform/ai-settings#review-suggested-memories)

**TM-06 — Run with AI on desktop browsers and mobile native apps** (appendix reference, not canonical ID)

- Value/context: Run with AI covers desktop browsers and native mobile apps, with parallel test cases capped at your TestCloud license limit. Team wants AI runs beyond one test case at a time.
- Source next step: Start Run with AI on up to five test cases.
- Source signal: Needs AI on; desktop and mobile depend on your TestCloud license. No desktop or mobile run event found yet.
- Source counted: Yes — Run with AI messages count as interact_katalon_ai: 208 users, Nov 12-22, all chats, fct_trueplatform_user_active_action.
- Documentation: [Parallel test cases](https://docs.katalon.com/katalon-platform/execute/manual-executions/create-a-manual-test-run#parallel-test-cases); [Run with AI](https://docs.katalon.com/katalon-platform/execute/manual-executions/create-a-manual-test-run#run-with-ai)

**TM-07 — Ask Katalon AI product questions** (appendix reference, not canonical ID)

- Value/context: Katalon AI answers product questions from the public documentation inside the chat. A tester is stuck on how a feature works.
- Source next step: Ask one how-to question in the Katalon AI chat.
- Source signal: Needs Katalon AI on. Katalon AI chat used by 194 users since Nov 11, all chats.
- Source counted: Yes — Counted through Katalon AI messages (interact_katalon_ai): 208 users, 11,595 usetime on Nov 12 to 22, all chats, fct_trueplatform_user_active_action.

**TM-08 — Client certificates in Run with AI on Windows Chrome 145** (appendix reference, not canonical ID)

- Value/context: Run with AI uses a client certificate named in a test case tag, for enabled accounts. App under test asks for a client certificate.
- Source next step: Ask Katalon support to enable it, then tag one test case.
- Source signal: Needs the account enabled, and works only in Chrome 145 on Windows. No event found in the data yet.
- Source counted: Yes — Counted through Katalon AI messages (interact_katalon_ai): 208 users, 11,595 usetime on Nov 12 to 22, all chats, fct_trueplatform_user_active_action.

**TM-09 — Enhanced Test Cases list view** (appendix reference, not canonical ID)

- Value/context: One tree shows folders and test cases across repositories, with search and details beside it. Team browses or searches many test cases.
- Source next step: Open Tests > Test Cases and search one folder.
- Source signal: Test Cases page opened by 587 users since Nov 11.
- Source counted: Yes — Page views are not counted, but editing counts as edit_test_case (au_tc_edited, 74 users on the list since Nov 11).
- Documentation: [Find and update test cases in the list](https://docs.katalon.com/katalon-platform/create-tests/manage-test-cases#find-and-update-test-cases-in-the-list)

**TM-10 — Map Azure DevOps fields to requirements** (appendix reference, not canonical ID)

- Value/context: Choose which Azure DevOps work item fields sync and how they appear on requirements. Requirements need fields that sync by default does not show.
- Source next step: Ask the Account Admin to review the field mapping.
- Source signal: Integration settings pages opened by 9 users since Nov 11. No field-mapping event found.
- Source counted: No — Integration settings are not a counted action.
- Documentation: [Additional requirement fields](https://docs.katalon.com/katalon-platform/integrations/alm-and-test-management/azure-devops-integration#additional-requirement-fields); [Requirements](https://docs.katalon.com/katalon-platform/integrations/alm-and-test-management/azure-devops-integration#requirements)

**TM-11 — Keep requirement links on Azure DevOps test case import** (appendix reference, not canonical ID)

- Value/context: Imported Azure DevOps test cases keep their links to requirements that already exist. Team imports test cases from Azure DevOps.
- Source next step: Import one test case and check its Linkages tab.
- Source signal: Linkages page opened by 7 users since Nov 11. No import event found.
- Source counted: No — Import and linkage events are not in the counted sources.
- Documentation: [Import test cases from Azure DevOps](https://docs.katalon.com/katalon-platform/create-tests/create-new-test-cases#import-test-cases-from-azure-devops)

**TM-12 — Optional Jira defect fields** (appendix reference, not canonical ID)

- Value/context: Configure extra Jira fields in the integration settings so Report Defect can fill them. Jira projects require fields beyond the default ones.
- Source next step: Ask the Account Admin to add the required Jira fields.
- Source signal: Link-defect button clicked by 10 users since Nov 11. No optional-field event found.
- Source counted: No — Jira and defect events are not in the counted sources.
- Documentation: [Optional Jira custom fields](https://docs.katalon.com/katalon-platform/integrations/alm-and-test-management/jira-integration#optional-jira-custom-fields)

**TM-13 — Run manual test cases once per dataset row** (appendix reference, not canonical ID)

- Value/context: Link a CSV dataset to a manual test case. Run with AI runs one session per row. Same flow needs many data sets and the team copies test cases.
- Source next step: Run with AI on the linked test case.
- Source signal: Dataset pages opened by 73 users since Oct 15.
- Source counted: Yes — Counted through Run with AI messages. Dataset page views are not counted.
- Documentation: [Link a dataset to a test case](https://docs.katalon.com/katalon-platform/create-tests/run-manual-test-cases-with-datasets#link-a-dataset-to-a-test-case); [Run a data-bound test case with AI](https://docs.katalon.com/katalon-platform/create-tests/run-manual-test-cases-with-datasets#run-a-data-bound-test-case-with-ai)

**TM-14 — Generated test cases call a shared test case** (appendix reference, not canonical ID)

- Value/context: Katalon AI starts generated cases with a Call Test Case step, such as one shared login case. Many test cases repeat the same login or setup flow.
- Source next step: Add an Agent Rule naming the shared login case.
- Source signal: Generation messages counted from Katalon AI chat users.
- Source counted: Yes — Counted through Katalon AI chat messages.
- Documentation: [Call a manual test case](https://docs.katalon.com/katalon-platform/create-tests/call-a-manual-test-case-from-another-test-case#call-a-manual-test-case); [View call relationships](https://docs.katalon.com/katalon-platform/create-tests/call-a-manual-test-case-from-another-test-case#view-call-relationships)

**TM-15 — Create and update test cases with every field through MCP** (appendix reference, not canonical ID)

- Value/context: Katalon AI sets tags, feature areas, custom types, requirements and call steps when creating test cases. Test cases must follow project organization without manual cleanup.
- Source next step: Ask Katalon AI to tag and organize existing test cases.
- Source signal: Katalon AI users: 673 since Oct 1.
- Source counted: Yes — Only when asked in Katalon AI chat. Calls from a connected agent are not counted.
- Documentation: [MCP server: supported tools](https://docs.katalon.com/katalon-platform/testops-mcp-server#supported-tools)

**TM-16 — Account-level AI feature settings** (appendix reference, not canonical ID)

- Value/context: Admins switch AI features on or off for the whole account and see a change history. Admin must control which AI features the team may use.
- Source next step: Confirm with the Account Admin which AI features stay on.
- Source signal: Admin-only page, rolling out by account.
- Source counted: No — Admin settings are not a counted action.
- Documentation: [Choose which AI features are available](https://docs.katalon.com/katalon-platform/administer/administration-and-licensing-alternate/manage-systems/configurations/configure-ai-services#choose-which-ai-features-are-available)

**TM-17 — Push test cases to Azure DevOps** (appendix reference, not canonical ID)

- Value/context: Export True Platform test cases to Azure DevOps as native test cases, fresh or by linkage. Team plans and tracks work in Azure DevOps.
- Source next step: Connect Azure DevOps, then push one repository.
- Source signal: No push event found in the data yet.
- Source counted: No — No push event feeds a counted action.
- Documentation: [Push test cases to Azure DevOps](https://docs.katalon.com/katalon-platform/integrations/alm-and-test-management/manage-azure-devops-integration#push-test-cases-to-azure-devops)

**TM-18 — Memory suggestions from your edits and discards (early access)** (appendix reference, not canonical ID)

- Value/context: Edits and reasoned discards become suggestions Katalon AI can learn from after you accept them. Reviewers keep correcting the same AI-generated patterns.
- Source next step: Review pending suggestions in Personalization.
- Source signal: Memory pages opened by 36 users since Oct 1.
- Source counted: No — Accepting a suggestion has no counted event.
- Documentation: [AI settings: Project Memory](https://docs.katalon.com/katalon-platform/ai-settings#project-memory)

**TM-19 — Tell Katalon AI why you discard a generated test case** (appendix reference, not canonical ID)

- Value/context: A Why discard? menu records your reason so Katalon AI learns what your team rejects. Team reviews AI-generated drafts and discards some.
- Source next step: Pick a reason on each discard.
- Source signal: Review events: 2,888 users since Oct 1.
- Source counted: No — Discard is not a counted action.
- Documentation: [Generate test cases and test steps with AI (review and discard are steps 5 and 6)](https://docs.katalon.com/katalon-platform/create-tests/generate-test-cases-with-ai)

**TM-20 — Charts and dashboards in Katalon AI chat (early access)** (appendix reference, not canonical ID)

- Value/context: Katalon AI answers data questions with chart pages inside the chat, saved under Artifacts. Leads want a quick health view without building dashboards.
- Source next step: Ask for a weekly health dashboard.
- Source signal: Katalon AI users: 673 since Oct 1.
- Source counted: Yes — Counted through Katalon AI chat messages.
- Documentation: [Katalon AI: analyze project health](https://docs.katalon.com/katalon-platform/katalon-ai-assistant#analyze-project-health-and-readiness)

**TM-21 — Personalize what Katalon AI learns from conversations** (appendix reference, not canonical ID)

- Value/context: After a chat goes idle, Katalon AI suggests a personal memory or project rule from your corrections. Users repeat the same guidance in every chat.
- Source next step: Review suggestions under Needs your review.
- Source signal: Project memory pages opened by 4 users since Oct 1.
- Source counted: No — Accepting a suggestion has no counted event.
- Documentation: [AI settings: how they work](https://docs.katalon.com/katalon-platform/ai-settings#how-the-settings-work)

**TM-22 — Edit AI-generated test cases during review** (appendix reference, not canonical ID)

- Value/context: Edit title, priority and steps of drafts in the side panel before saving them. Team generates test cases with Katalon AI and reviews drafts.
- Source next step: Use Full review, then save the drafts.
- Source signal: Review events: 2,888 users since Oct 1.
- Source counted: Unknown — Edit event au_tc_edited counts as edit_test_case. Genie cannot tell draft side-panel edits apart.
- Documentation: [Generate test cases and test steps with AI (edit drafts in step 5)](https://docs.katalon.com/katalon-platform/create-tests/generate-test-cases-with-ai)

**TM-23 — Track TestPak execution progress** (appendix reference, not canonical ID)

- Value/context: A live summary shows Passed, Blocked, Failed and Skipped counts for a manual execution. Team runs manual TestPak executions.
- Source next step: Open the live summary during a manual run.
- Source signal: TestPak pages opened by 135 users since Oct 1.
- Source counted: No — Manual runs have no job ID. Page views are not counted.
- Documentation: [TestPak: execute test cases](https://docs.katalon.com/katalon-platform/execute/generate-automated-tests-from-manual-executions#execute-test-cases); [Run manually in TestPak](https://docs.katalon.com/katalon-platform/execute/manual-executions/create-a-manual-test-run#run-manually)

**TM-24 — Update a test case during a manual execution** (appendix reference, not canonical ID)

- Value/context: Move an active TestPak run to the latest test case version and keep results for unchanged steps. A test case is fixed while a manual run is in progress.
- Source next step: Update the case instead of restarting the run.
- Source signal: Version pages opened by 26 users since Oct 1.
- Source counted: No — No counted event for this action.
- Documentation: [Update a test case in a running TestPak run](https://docs.katalon.com/katalon-platform/create-tests/manage-test-case-versions#update-a-test-case-in-a-running-testpak-execution)

**TM-25 — Compare test case versions** (appendix reference, not canonical ID)

- Value/context: See two versions side by side, with a short change summary on each version card. Reviewers need to see what changed before running or restoring.
- Source next step: Compare versions before restoring one.
- Source signal: Compare events: 10 users since Oct 8.
- Source counted: No — Compare events are not mapped to a counted action.
- Documentation: [Compare two versions](https://docs.katalon.com/katalon-platform/create-tests/manage-test-case-versions#compare-two-versions)

**TM-26 — Project context settings for Katalon AI** (appendix reference, not canonical ID)

- Value/context: Project Settings > AI gathers Knowledge Base, Agent Rules, Project Memory, and MCP & Skills. Team wants AI answers that follow project standards.
- Source next step: Ask the project admin to add Agent Rules.
- Source signal: AI settings pages viewed by 35 users since Oct 1.
- Source counted: No — Settings pages are not counted.
- Documentation: [AI settings: Knowledge Base](https://docs.katalon.com/katalon-platform/ai-settings#knowledge-base); [AI settings: Agent Rules](https://docs.katalon.com/katalon-platform/ai-settings#agent-rules)

**TM-27 — Create & manage manual test cases** (appendix reference, not canonical ID)

- Value/context: Authors manual test cases with steps, expected results, and test data in one workspace. Team runs manual scripts and needs a shared repository instead of spreadsheets.
- Source next step: Organize into Manual Test Suites once case count grows past a handful.
- Source signal: Manual test cases present (dim_test_case type = MANUAL).
- Source counted: Yes — Creating a test case in True Platform counts (create_test_case); editing counts too.
- Documentation: [Create a test case manually](https://docs.katalon.com/katalon-platform/create-tests/create-new-test-cases#create-test-case-manually); [Import test cases from CSV](https://docs.katalon.com/katalon-platform/create-tests/create-new-test-cases#import-test-cases)

**TM-28 — Manual Test Run execution** (appendix reference, not canonical ID)

- Value/context: Executes a manual test run in a focused workspace, capturing step-level pass/fail evidence. Validating behavior by hand, or for scenarios not yet automated.
- Source next step: Try Run with AI once manual steps are written clearly enough for AI.
- Source signal: fct_execution rows with test_case_type = MANUAL present.
- Source counted: No — Manual runs have no job. 65,048 manual executions since September, none counted.
- Documentation: [Execute a manual test run](https://docs.katalon.com/katalon-platform/execute/manual-executions/create-a-manual-test-run#execute-a-manual-test-run)

**TM-29 — Manual Test Suites** (appendix reference, not canonical ID)

- Value/context: Groups related manual test cases (Smoke, Regression, UAT) for one shared execution pass. More than a handful of manual cases exist and need a defined execution scope.
- Source next step: Add Customizable Fields & Tags once suites need finer slicing.
- Source signal: Manual-type test suites created; test cases attached to at least one.
- Source counted: Yes — Creating a suite in True Platform counts (create_test_suite).
- Documentation: [Create a manual test suite](https://docs.katalon.com/katalon-platform/create-tests/create-new-test-suite-and-add-test-cases#create-test-suite-manually)

**TM-30 — Core Dashboards for manual status (Live Monitor, Analytics & Trends)** (appendix reference, not canonical ID)

- Value/context: At-a-glance view of manual run progress, pass/fail split, and tester activity. Daily/weekly check-ins on manual testing status without digging into raw data.
- Source next step: Graduate to Deep Reports (Defect Trends, Coverage) for root-cause work.
- Source signal: Dashboard views logged (view_page / dashboard_interacted events).
- Source counted: Yes — Opening Dashboards, Trends or Live monitor counts (view_dashboard).
- Documentation: [Analytics & Trends components](https://docs.katalon.com/katalon-platform/analyze/about-the-analytics-and-trends-dashboard#analytics--trends-components)

**TM-31 — Customizable Fields & Tags on manual test cases** (appendix reference, not canonical ID)

- Value/context: Adds metadata (priority, module, release, tester) to manual cases and runs for filtering. Team needs to slice manual coverage by feature area, release, or owner.
- Source next step: Use tagged data to build filtered dashboards for stakeholder/UAT reporting.
- Source signal: Custom-field/tag actions logged; manual entities tagged beyond defaults.
- Source counted: No — Custom field and tag events are not in the counted sources.
- Documentation: [Customizable field types](https://docs.katalon.com/katalon-platform/administer/administration-and-licensing-alternate/manage-systems/configurations/customizable-fields#field-types-and-descriptions); [Apply values to test cases](https://docs.katalon.com/katalon-platform/project-settings/manage-system-fields-and-tags#apply-values-to-test-cases)

**TM-32 — Linkages: Requirements to Manual Test Cases** (appendix reference, not canonical ID)

- Value/context: Connects manual test cases to Jira/ADO requirements and defects for traceability. Need to prove which requirements are covered by manual scripts, or trace a bug back.
- Source next step: Layer on the Requirement Traceability Report once linkages are populated.
- Source signal: Linkage records present between manual test cases and requirements/defects.
- Source counted: No — Linkage events are not in the counted sources.
- Documentation: [Linkages on a test case](https://docs.katalon.com/katalon-platform/create-tests/manage-test-cases#linkages); [Import linkages from CSV](https://docs.katalon.com/katalon-platform/create-tests/manage-test-cases#import-linkages)

**TM-33 — Scheduling manual test runs** (appendix reference, not canonical ID)

- Value/context: Sets a future or recurring time for a manual test run to become due for execution. Recurring UAT cycles, pre-release manual sign-off, or release-calendar cadence.
- Source next step: Pair with Jira/ADO integration to auto-file defects from scheduled failures.
- Source signal: create-test-schedule / schedule-test-run actions present for manual runs.
- Source counted: No — Manual runs have no job, and the schedule dialog is not counted.
- Documentation: [Create a manual test run](https://docs.katalon.com/katalon-platform/execute/manual-executions/create-a-manual-test-run#create-a-manual-test-run)

**TM-34 — Jira/ADO defect integration from manual runs** (appendix reference, not canonical ID)

- Value/context: Links a failed manual test step directly to a Jira/Azure DevOps issue for tracking. A manual tester finds a bug and needs to file or track it without leaving the run.
- Source next step: Add the Bug Reporter AI agent to draft tickets automatically from failures.
- Source signal: Jira/defect-linking actions present on manual results.
- Source counted: No — Jira and defect events are not in the counted sources.
- Documentation: [Create a bug from a test result](https://docs.katalon.com/katalon-platform/execute/report-bugs-from-test-results#create-a-bug-from-a-test-result); [Configure Jira at project level](https://docs.katalon.com/katalon-platform/integrations/alm-and-test-management/jira-integration#configure-jira-integration-at-project-level); [Push results to Azure DevOps](https://docs.katalon.com/katalon-platform/integrations/alm-and-test-management/manage-azure-devops-integration#push-test-results-to-azure-devops)

**TM-35 — Deep Reports & sharing for manual coverage** (appendix reference, not canonical ID)

- Value/context: Drills into manual-specific analysis (Coverage, Defect Trends) and shares outside the team. Investigating a manual-testing gap or informing stakeholders/UAT sign-off.
- Source next step: Move to the Release Readiness dashboard for release-gate decisions.
- Source signal: Report views beyond dashboards; share-execution-report actions logged.
- Source counted: Yes — Opening the Reports page counts (view_report).
- Documentation: [Narrow the test results](https://docs.katalon.com/katalon-platform/analyze/reports/test-results-analysis-report#narrow-the-results); [Test Runs Analysis report features](https://docs.katalon.com/katalon-platform/analyze/reports/test-runs-analysis-report#report-features)

**TM-36 — Katalon AI Assistant: manual Test Planning & Generation** (appendix reference, not canonical ID)

- Value/context: Turns an uploaded requirement into refined, ambiguity-free manual test cases. A new requirement needs fast manual coverage, or existing coverage has gaps.
- Source next step: Highest-leverage feature for teams still authoring every manual case by hand.
- Source signal: AI-generated manual test cases present; requirement-linked generation events logged.
- Source counted: Yes — Katalon AI messages count. Saved test cases count as create_test_case.
- Documentation: [Generate test cases and test steps with AI](https://docs.katalon.com/katalon-platform/create-tests/generate-test-cases-with-ai); [Generate test cases with Katalon AI](https://docs.katalon.com/katalon-platform/use-katalon-ai-across-the-testing-life-cycle#generate-test-cases)

**TM-37 — Run with AI: Autonomous Test Runner** (appendix reference, not canonical ID)

- Value/context: Executes manual test steps autonomously, asking a human only when it needs input. Manual backlog is large, or the team wants to cut manual execution time.
- Source next step: Prioritize for accounts with high manual-test volume but low run frequency.
- Source signal: ai_manual_test_run_managed / autonomous execution events present.
- Source counted: Yes — Only the messages to Katalon AI count. The manual run itself does not.
- Documentation: [Run with AI](https://docs.katalon.com/katalon-platform/execute/manual-executions/create-a-manual-test-run#run-with-ai); [Run with AI via Katalon Tunnel](https://docs.katalon.com/katalon-testcloud/local-testing-with-testcloud/local-testing-with-testcloud-in-testops#run-tests-with-ai-via-katalon-tunnel)

**TM-38 — Requirement Traceability Report (manual evidence, compliance)** (appendix reference, not canonical ID)

- Value/context: End-to-end requirement-to-manual-test-to-execution-to-defect chain, usable as audit evidence. Regulated environments (FDA 21 CFR Part 11, ISO 13485) need manual-testing audit proof.
- Source next step: Flag specifically to regulated-industry accounts (healthcare, finance, medtech).
- Source signal: Report accessed; high requirement-to-manual-test linkage coverage.
- Source counted: No — Its page is not in the counted list: reports, dashboards, trends, live monitor, release health.
- Documentation: [Share or export the matrix for audits](https://docs.katalon.com/katalon-platform/analytics/test-coverage/analyze-requirement-traceability#step-3-shareexport-traceability-matrix-for-audits); [Traceability matrix view](https://docs.katalon.com/katalon-platform/analyze/reports/requirement-traceability-report#traceability-matrix-view)

**TM-39 — Release Readiness dashboard (manual sign-off view)** (appendix reference, not canonical ID)

- Value/context: Cross-project release-gate view combining manual sign-off status with automated results. Multiple teams/projects need a shared go/no-go signal before release.
- Source next step: Reserve for your most sophisticated, platform-mature accounts.
- Source signal: Release Readiness dashboard views; manual suites tracked toward the gate.
- Source counted: Yes — Opening Release health counts (view_dashboard).
- Documentation: [Read the readiness result](https://docs.katalon.com/katalon-platform/analyze/about-the-release-quality-dashboard#read-the-readiness-result)

### TestCloud (6)

**TC-01 — New Live Testing interface by default** (appendix reference, not canonical ID)

- Value/context: Start live sessions without opting in to the new interface. Team checks bugs by hand on real browsers or devices.
- Source next step: Confirm the account owns Live Testing first.
- Source signal: Needs the Live Testing license. Live session pages opened by at least 7 users since Nov 11.
- Source counted: No — Live Testing sessions are manual and not counted. No counted action in fct_trueplatform_user_active_action comes from /tc/live pages.
- Documentation: [Perform live testing on desktop](https://docs.katalon.com/katalon-testcloud/live-testing/live-desktop-testing#perform-live-testing-on-desktop)

**TC-02 — Run with AI on a TestCloud browser** (appendix reference, not canonical ID)

- Value/context: Choose OS, browser and version for Run with AI from a test list or test case. Team wants to run a test on a specific browser in one dialog.
- Source next step: Start Run with AI from a test case.
- Source signal: Run with AI conversations: 304 users since Oct 1.
- Source counted: Yes — Counted through Run with AI messages.
- Documentation: [Run with AI: choose the environment](https://docs.katalon.com/katalon-platform/execute/manual-executions/create-a-manual-test-run#run-with-ai)

**TC-03 — Choose a Tunnel when starting Run with AI** (appendix reference, not canonical ID)

- Value/context: Pick a Tunnel or IP whitelisting from the Run with AI dialog for apps on a private network. App under test sits on a private network.
- Source next step: Pick a Tunnel when starting Run with AI.
- Source signal: Run with AI conversations: 304 users since Oct 1.
- Source counted: Yes — Counted through Run with AI messages.
- Documentation: [Run with AI via Katalon Tunnel](https://docs.katalon.com/katalon-testcloud/local-testing-with-testcloud/local-testing-with-testcloud-in-testops#run-tests-with-ai-via-katalon-tunnel)

**TC-04 — Monitor TestCloud capacity and agent availability** (appendix reference, not canonical ID)

- Value/context: Run capacity strip shows running and queued sessions by license type and available agents. Runs queue and the team needs to see capacity.
- Source next step: Open the strip when runs queue.
- Source signal: Strip opened by 215 users since Oct 1.
- Source counted: No — Executions page and popover are not counted.
- Documentation: [What the capacity view shows](https://docs.katalon.com/katalon-testcloud/monitor-testcloud-license-usage#what-the-view-shows)

**TC-05 — Live Testing desktop browser picker** (appendix reference, not canonical ID)

- Value/context: New picker lists mainstream and alternative browsers, older versions and legacy OS releases. Team checks bugs on older or alternative browsers.
- Source next step: Confirm the account owns Live Testing first.
- Source signal: Needs the Live Testing license.
- Source counted: No — Live Testing sessions are manual and not counted.
- Documentation: [Perform live testing on desktop](https://docs.katalon.com/katalon-testcloud/live-testing/live-desktop-testing#perform-live-testing-on-desktop)

**TC-06 — Private Devices filter in Live Testing** (appendix reference, not canonical ID)

- Value/context: Accounts with a private device pool can show only their private devices. Account owns a private device pool.
- Source next step: Confirm the account owns Private Device first.
- Source signal: Needs a Private Device license.
- Source counted: No — Live Testing sessions are manual and not counted.
- Documentation: [Perform live testing on mobile browser](https://docs.katalon.com/katalon-testcloud/live-testing/live-testing-on-mobile-browser#perform-live-testing-on-mobile-browser); [Use TestCloud private mobile devices](https://docs.katalon.com/katalon-testcloud/private-mobile-devices/use-testcloud-private-mobile-devices)
