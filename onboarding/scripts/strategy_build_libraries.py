#!/usr/bin/env python3
"""Builds the three independently versioned libraries of the Adoption & Operating Playbook v1.0 (4 Dec 2026) as DATA files, so nothing about strategy is hard-coded in the engine:
  programs/capability_map.json   capability-level references -> canonical catalog keys (product|name). Compound catalog entries are split here without changing their canonical key.
  programs/bundle_library.json   B01-B24: one objective, one primary capability, up to two supporting, conditional extensions need their own evidence.
  programs/strategy_library.json AS01-AS10, steps S1-S4, entry, targets, exit, expected behavior.
  programs/strategy_config.json  experimental ranking weights, gates, modes, progression matrix, proposed Operating policy (all shadow-only, NOT approved).
Business content is copied from spec/adoption_operating_playbook_v1.md. Only the machine mapping (capability references) is added here, and every mapping is checked by strategy_validate.py.
Run: python3 scripts/strategy_build_libraries.py   (idempotent; writes only the four files above)"""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = lambda name, obj: open(os.path.join(ROOT, "programs", name), "w", encoding="utf-8").write(json.dumps(obj, indent=1, ensure_ascii=False) + "\n")
VER = "1.0.0"; DATE = "2026-12-04"
SRC = "spec/adoption_operating_playbook_v1.md"

# ---- capabilities: id -> label, per-product catalog reference (canonical key = product|catalog name via index), split_of (compound entries), gates.
# ref notation: "TA-05" = position in adopting/feature_catalog.json list 'ta' (1-based); the validator resolves it to the canonical key and checks the name against the Playbook appendix.
CAPS = {
 "SUITES":        {"label": "Test suites", "ta": ["TA-04"], "tm": ["TM-29"]},
 "CASES":         {"label": "Manual test cases", "tm": ["TM-27"]},
 "LIST":          {"label": "Enhanced test case list", "tm": ["TM-09"]},
 "TAGS":          {"label": "Fields and tags", "ta": ["TA-08"], "tm": ["TM-31"]},
 "REUSE_SUITES":  {"label": "Reusable automated suites", "note": "No catalog entry. Playbook step AS01 S3 (TA) cannot be mapped."},
 "REUSE_MANUAL_SUITES": {"label": "Reusable manual suites", "note": "No catalog entry beyond Manual Test Suites (TM-29). Playbook step AS02 S2 (TM) cannot be mapped."},
 "SHARED_CASES":  {"label": "Shared test cases (call a test case)", "tm": ["TM-14"], "ai_gate": True, "note": "Catalog TM-14 documents only the AI-generated variant (Katalon AI starts generated cases with a Call Test Case step). Manual Call Test Case is in the docs link of TM-14 but is not its own entry."},
 "DATASETS":      {"label": "Dataset-driven manual runs", "tm": ["TM-13"]},
 "ORCH":          {"label": "Automated test run orchestration", "ta": ["TA-06"]},
 "BULK":          {"label": "Bulk configure suites in a run", "ta": ["TA-02"]},
 "SCHED":         {"label": "Scheduling runs", "ta": ["TA-07"], "tm": ["TM-33"]},
 "MANUAL_RUN":    {"label": "Manual test run", "tm": ["TM-28"]},
 "TESTPAK":       {"label": "TestPak execution progress", "tm": ["TM-23"]},
 "UPDATE_EXEC":   {"label": "Update a test case during execution", "tm": ["TM-24"]},
 "VERSION_COMPARE": {"label": "Compare test case versions", "tm": ["TM-25"]},
 "UPLOAD":        {"label": "Upload automated reports", "ta": ["TA-03"]},
 "LIVE_MONITOR":  {"label": "Live Monitor", "ta": ["TA-05"], "tm": ["TM-30"], "split_of": "Compound entry 'Core Dashboards (Live Monitor, Analytics & Trends)'"},
 "ANALYTICS_TRENDS": {"label": "Analytics and Trends", "ta": ["TA-05"], "tm": ["TM-30"], "split_of": "Compound entry 'Core Dashboards (Live Monitor, Analytics & Trends)'"},
 "CORE_DASH":     {"label": "Core dashboards", "ta": ["TA-05"], "tm": ["TM-30"]},
 "DEEP":          {"label": "Deep Reports and sharing", "ta": ["TA-11"], "tm": ["TM-35"]},
 "JIRA_ADO":      {"label": "Jira or Azure DevOps defect link", "ta": ["TA-10"], "tm": ["TM-34"], "integration_gate": True},
 "JIRA_FIELDS":   {"label": "Optional Jira defect fields", "tm": ["TM-12"], "integration_gate": True},
 "REQ_LINKS":     {"label": "Requirement links", "ta": ["TA-09"], "tm": ["TM-32"], "integration_gate": True},
 "TRACE":         {"label": "Requirement traceability report", "ta": ["TA-14"], "tm": ["TM-38"]},
 "RELEASE_READINESS": {"label": "Release Readiness dashboard", "ta": ["TA-16"], "tm": ["TM-39"], "split_of": "TA-16 is compound: 'Release Readiness dashboard & MCP entity management'"},
 "RELEASE_HEALTH_MULTI": {"label": "Multi-project Release Health", "ta": ["TA-01"]},
 "AI_PLAN":       {"label": "AI test planning and generation", "ta": ["TA-12"], "tm": ["TM-36"], "ai_gate": True},
 "AI_REVIEW_EDIT": {"label": "Review or edit AI-generated test cases", "tm": ["TM-22"], "ai_gate": True},
 "AGENT_RULES":   {"label": "Agent Rules", "tm": ["TM-02", "TM-04"], "ai_gate": True},
 "DISCARD_FEEDBACK": {"label": "Discard feedback to Katalon AI", "tm": ["TM-19"], "ai_gate": True},
 "MEMORY":        {"label": "Memory suggestions and personalization", "tm": ["TM-18", "TM-21", "TM-05"], "ai_gate": True},
 "ACCOUNT_AI_SETTINGS": {"label": "Account-level AI settings", "tm": ["TM-16"], "admin_only": True},
 "PROJECT_CONTEXT": {"label": "Project context settings", "tm": ["TM-26"], "ai_gate": True},
 "CONTEXT_SOURCES": {"label": "Knowledge sources and conversation context", "tm": ["TM-03"], "ai_gate": True, "note": "Playbook B21 and AS09 list 'knowledge sources' and 'conversation context' separately; the catalog has one entry (TM-03) for both."},
 "LIVE_JIRA":     {"label": "Katalon AI reads the live Jira issue", "tm": ["TM-01"], "ai_gate": True, "integration_gate": True},
 "RUN_WITH_AI":   {"label": "Run with AI", "tm": ["TM-37", "TM-06"], "tc": ["TC-02"], "ai_gate": True},
 "TC_BROWSER":    {"label": "TestCloud browser selection", "tc": ["TC-02"], "entitlement": "TestCloud type"},
 "TUNNEL":        {"label": "TestCloud Tunnel", "tc": ["TC-03"], "ai_gate": True, "entitlement": "TestCloud Tunnel"},
 "CLOUD_EXEC":    {"label": "TestCloud execution", "ta": ["TA-15"], "entitlement": "TestCloud type", "split_of": "TA-15 is compound: 'Test Execution Cloud at scale + Production Insights'"},
 "LIVE_TESTING":  {"label": "Live Testing", "tc": ["TC-01", "TC-05"], "entitlement": "Live Testing licence"},
 "PRIVATE_DEVICES": {"label": "Private Devices", "tc": ["TC-06"], "entitlement": "Private Device licence"},
 "CAPACITY":      {"label": "TestCloud capacity view", "tc": ["TC-04"], "entitlement": "TestCloud ownership"},
 "TRIAGE_AGENTS": {"label": "Failure triage and bug reporter agents", "ta": ["TA-13"], "ai_gate": True},
}

# ---- bundles: id, name, objective, primary, supporting (max 2), conditional (own evidence needed), product line, source text
BUNDLES = [
 ("B01", "Reusable repository", "Keep manual test assets organized and findable", "CASES", ["LIST", "TAGS"], [], ["tm"], "Manual cases / enhanced list / fields and tags"),
 ("B02", "Shared steps", "Stop repeating the same setup steps", "SHARED_CASES", [], ["AGENT_RULES"], ["tm"], "Shared test cases / Agent Rules (AI gate)"),
 ("B03", "Data coverage", "Cover several data sets with one test case", "DATASETS", [], ["RUN_WITH_AI"], ["tm"], "Dataset execution / Run with AI (conditional)"),
 ("B04", "Manual execution", "Run a defined scope of manual tests", "SUITES", ["MANUAL_RUN"], [], ["tm"], "Manual suites / manual runs"),
 ("B05", "Recurring manual testing", "Plan manual testing on a calendar", "SCHED", ["SUITES"], [], ["tm"], "Manual scheduling / manual suites"),
 ("B06", "Automation execution", "Run a defined automated scope from True Platform", "SUITES", ["ORCH"], [], ["ta"], "Automated suites / orchestration"),
 ("B07", "Execution setup", "Prepare many suites with one setup", "ORCH", ["BULK"], [], ["ta"], "Orchestration / bulk configure"),
 ("B08", "Recurring automation", "Run automation on a schedule and watch it", "SCHED", ["LIVE_MONITOR"], [], ["ta"], "Scheduling / Live Monitor"),
 ("B09", "Maintenance", "Keep manual tests current while runs are in progress", "VERSION_COMPARE", ["UPDATE_EXEC"], [], ["tm"], "Version comparison / update during execution"),
 ("B10", "Centralized results", "See uploaded automated results in one place", "UPLOAD", ["CORE_DASH"], [], ["ta"], "Upload reports / core dashboards"),
 ("B11", "Detailed review", "Review individual results and share them", "DEEP", [], [], ["ta", "tm"], "Deep Reports and sharing"),
 ("B12", "Quality trends", "Understand how quality changes by scope", "ANALYTICS_TRENDS", ["TAGS"], [], ["ta", "tm"], "Analytics / Trends / fields and tags"),
 ("B13", "Manual visibility", "See manual progress while a run is open", "TESTPAK", ["LIVE_MONITOR"], [], ["tm"], "TestPak progress / Live Monitor"),
 ("B14", "Defect workflow", "Carry findings into the team's defect tracker", "JIRA_ADO", ["JIRA_FIELDS"], [], ["ta", "tm"], "Jira or ADO integration / optional Jira fields"),
 ("B15", "Coverage", "Show which requirements have tests", "REQ_LINKS", ["TRACE"], [], ["ta", "tm"], "Requirement links / traceability report"),
 ("B16", "Release review", "Review release evidence before a release", "RELEASE_READINESS", ["DEEP"], [], ["ta", "tm"], "Release Readiness / Deep Reports"),
 ("B17", "Cross-project quality", "Review one release across several projects", "RELEASE_HEALTH_MULTI", ["RELEASE_READINESS"], [], ["ta"], "Multi-project Release Health / Release Readiness"),
 ("B18", "AI design", "Draft test cases faster and review them", "AI_PLAN", ["AI_REVIEW_EDIT"], [], ["ta", "tm"], "AI planning / review or edit generated cases"),
 ("B19", "AI feedback", "Teach Katalon AI what the team rejects", "DISCARD_FEEDBACK", ["MEMORY"], [], ["tm"], "Discard feedback / memory suggestions / personalization"),
 ("B20", "AI governance", "Set the rules Katalon AI follows for the project", "ACCOUNT_AI_SETTINGS", ["PROJECT_CONTEXT", "AGENT_RULES"], [], ["tm"], "Account settings / project context / Agent Rules"),
 ("B21", "AI context", "Let Katalon AI answer from the project's own context", "CONTEXT_SOURCES", [], ["LIVE_JIRA"], ["tm"], "Knowledge sources / live Jira context / conversation context"),
 ("B22", "Environment coverage", "Run on the browsers the team needs", "RUN_WITH_AI", ["TC_BROWSER"], [], ["tm", "tc"], "Run with AI / TestCloud browser selection"),
 ("B23", "Environment investigation", "Reproduce a failure in a specific environment", "DEEP", ["LIVE_TESTING"], [], ["tc"], "Deep Reports / Live Testing / browser picker"),
 ("B24", "Private execution", "Test apps on a private network", "TUNNEL", ["RUN_WITH_AI"], [], ["tc"], "Tunnel selection / Run with AI on TestCloud"),
]
bundles = {}
for bid, name, obj, prim, sup, con, prods, src in BUNDLES:
    bundles[bid] = {"id": bid, "name": name, "customer_objective": obj, "primary": prim, "supporting": sup, "conditional": con, "products": prods, "playbook_text": src, "status": "proposed (Playbook section 4); relationships validated by scripts/strategy_validate.py"}

# ---- relationships. type PRE (verified technical prerequisite), COM, PRO (value progression), ALT, CON. 'quote' must occur in 'file' to be verified (checked by the validator); otherwise the relation stays 'proposed'.
CAT = "adopting/feature_catalog.json"; KN = "adopting/feature_knowledge.json"
def R(a, b, t, quote, file=CAT, note=""): return {"from": a, "to": b, "type": t, "quote": quote, "file": file, "note": note}
RELS = [
 R("TA-04", "TA-06", "PRO", "Add Automated Test Run orchestration once a repo is ready to sync."),
 R("TA-06", "TA-07", "PRO", "Add scheduling next so runs trigger without manual initiation."),
 R("TA-07", "TA-10", "PRO", "Pair with Jira/ADO integration to auto-file defects from scheduled failures."),
 R("TA-05", "TA-11", "PRO", "Graduate to Deep Reports (Defect Trends, Coverage) for root-cause work."),
 R("TA-11", "TA-16", "PRO", "Move to the Release Readiness dashboard for release-gate decisions."),
 R("TA-09", "TA-14", "PRO", "Layer on the Requirement Traceability Report once linkages are populated."),
 R("TA-10", "TA-13", "PRO", "Add the Bug Reporter AI agent to draft tickets automatically from failures."),
 R("TA-03", "TA-09", "PRO", "Add linkages and custom fields once reporting needs deepen."),
 R("TM-27", "TM-29", "PRO", "Organize into Manual Test Suites once case count grows past a handful."),
 R("TM-29", "TM-31", "PRO", "Add Customizable Fields & Tags once suites need finer slicing."),
 R("TM-28", "TM-37", "PRO", "Try Run with AI once manual steps are written clearly enough for AI."),
 R("TM-30", "TM-35", "PRO", "Graduate to Deep Reports (Defect Trends, Coverage) for root-cause work."),
 R("TM-35", "TM-39", "PRO", "Move to the Release Readiness dashboard for release-gate decisions."),
 R("TM-32", "TM-38", "PRO", "Layer on the Requirement Traceability Report once linkages are populated."),
 R("TM-33", "TM-34", "PRO", "Pair with Jira/ADO integration to auto-file defects from scheduled failures."),
 R("TM-27", "TM-13", "PRE", "Link a CSV dataset to a manual test case.", CAT, "A dataset is linked to a manual test case, so the case must exist."),
 R("TM-28", "TM-24", "PRE", "A test case is fixed while a manual run is in progress.", CAT, "Update during execution needs an active TestPak run."),
 R("TM-28", "TM-23", "PRE", "Team runs manual TestPak executions.", CAT, "The live summary belongs to a manual execution."),
 R("TC-03", "TC-02", "PRE", "Pick a Tunnel or IP whitelisting from the Run with AI dialog", CAT, "The Tunnel is chosen inside Run with AI."),
 R("TM-06", "TC-02", "PRE", "depend on your TestCloud license", CAT, "Desktop and mobile Run with AI depends on the TestCloud licence."),
 R("TM-01", "TM-37", "COM", "Needs Katalon AI on and a Jira connection.", CAT, "Both need the organization AI setting; no technical dependency between them is documented."),
 R("TM-02", "TM-14", "COM", "Add an Agent Rule naming the shared login case.", CAT, "Agent Rule steers generated cases to call the shared case."),
 R("TM-02", "TM-26", "COM", "Project Settings > AI gathers Knowledge Base, Agent Rules, Project Memory, and MCP & Skills.", CAT, "Same settings page."),
 R("TM-18", "TM-21", "COM", "Accepting a suggestion has no counted event.", CAT, "Both are suggestion-review features; no dependency documented."),
 R("TM-19", "TM-18", "COM", "Edits and reasoned discards become suggestions Katalon AI can learn from after you accept them.", CAT, "Discard reasons feed memory suggestions."),
 R("TM-28", "TM-37", "ALT", "Executes manual test steps autonomously, asking a human only when it needs input.", CAT, "Manual run versus Run with AI for the same steps: alternative ways to execute, not both required."),
 R("TA-15", "TC-02", "CON", "Cloud-scale cross-browser/device execution", CAT, "Needs the matching TestCloud type; conditional extension of execution."),
 R("TA-13", "TA-10", "CON", "Roll out once basic Jira/ADO linking is already routine.", CAT, "Triage agents extend Jira/ADO linking and need AI on."),
]

# ---- strategies: steps -> machine references. 'caps' per product line, op 'any' (alternative evidence) or 'all'. 'tx' = Playbook text.
def S(tx, rationale, behavior, ta=None, tm=None, tc=None, op="any", bundle=None, cond=None):
    return {"playbook_feature": tx, "rationale": rationale, "expected_behavior": behavior, "caps": {k: v for k, v in (("ta", ta), ("tm", tm), ("tc", tc)) if v is not None}, "op": op, "bundle": bundle, "conditional": cond or []}
STRATS = {
 "AS01": {"name": "Test Asset Organization", "applies": ["ta", "tm"], "entry": "Existing assets and organization/reuse opportunity", "targets": ["Testers", "Test Leads"], "steps": {
   "S1": S("TA suites; TM cases + enhanced list", "Organize assets", "Assets organized", ta=["SUITES"], tm=["CASES", "LIST"], bundle={"tm": "B01"}),
   "S2": S("Fields & Tags", "Find relevant tests", "Metadata used", ta=["TAGS"], tm=["TAGS"]),
   "S3": S("TA reusable suites; TM shared cases or datasets", "Reduce repeated preparation", "Assets reused", ta=["REUSE_SUITES"], tm=["SHARED_CASES", "DATASETS"], bundle={"tm": "B02|B03"}),
   "S4": S("TA orchestration; TM suites + runs", "Put assets to work", "Execution uses assets", ta=["ORCH"], tm=["SUITES", "MANUAL_RUN"], op="all", bundle={"tm": "B04"})}},
 "AS02": {"name": "Repeatable Test Execution", "applies": ["ta", "tm"], "entry": "Ready assets and recurring testing need", "targets": ["Testers", "Automation engineers", "Leads"], "steps": {
   "S1": S("B06 TA / B04 TM", "Establish execution scope", "Execution from scope", ta=["SUITES", "ORCH"], tm=["SUITES", "MANUAL_RUN"], op="all", bundle={"ta": "B06", "tm": "B04"}),
   "S2": S("B07 TA / reusable manual suites TM", "Simplify preparation", "Configuration or scope reused", ta=["ORCH", "BULK"], tm=["REUSE_MANUAL_SUITES"], bundle={"ta": "B07"}),
   "S3": S("B08 TA / B05 TM", "Coordinate recurring testing", "Schedule and corresponding runs; manual runs require people", ta=["SCHED"], tm=["SCHED"], bundle={"ta": "B08", "tm": "B05"}),
   "S4": S("B11 + Live Monitor or TestPak", "Review outcomes", "Review after execution", ta=["DEEP", "LIVE_MONITOR"], tm=["DEEP", "TESTPAK"], op="all", bundle={"ta": "B11", "tm": "B11"})}},
 "AS03": {"name": "Test Maintenance Efficiency", "applies": ["tm"], "entry": "Changes or repeated steps evidenced", "targets": ["Test designers", "Leads"], "steps": {
   "S1": S("Enhanced list + tags", "Identify maintenance scope", "Scope identified", tm=["LIST", "TAGS"], op="all"),
   "S2": S("Shared cases if eligible", "Reduce repeated steps", "Shared steps reused", tm=["SHARED_CASES"], bundle={"tm": "B02"}),
   "S3": S("Compare versions", "Understand changes", "Version review", tm=["VERSION_COMPARE"], bundle={"tm": "B09"}),
   "S4": S("Update during execution", "Maintain relevant tests", "Updated test used", tm=["UPDATE_EXEC"], bundle={"tm": "B09"})}},
 "AS04": {"name": "Quality Intelligence", "applies": ["ta", "tm"], "entry": "Results exist and review opportunity", "targets": ["Testers", "Leads", "QA managers"], "steps": {
   "S1": S("B11", "Understand individual outcomes", "Results reviewed", ta=["DEEP"], tm=["DEEP"], bundle={"ta": "B11", "tm": "B11"}),
   "S2": S("Live Monitor + Analytics", "Monitor overall outcomes", "Dashboard review", ta=["LIVE_MONITOR", "ANALYTICS_TRENDS"], tm=["LIVE_MONITOR", "ANALYTICS_TRENDS"], op="any"),
   "S3": S("B12", "Understand changes by scope", "Trend or filtered review", ta=["ANALYTICS_TRENDS", "TAGS"], tm=["ANALYTICS_TRENDS", "TAGS"], op="all", bundle={"ta": "B12", "tm": "B12"}),
   "S4": S("Shared results review", "Embed insights in team workflow", "Repeated review; separate collaboration evidence", ta=["DEEP"], tm=["DEEP"], bundle={"ta": "B11", "tm": "B11"})}},
 "AS05": {"name": "Failure Investigation & Resolution", "applies": ["ta", "tm", "tc"], "entry": "Failures and investigation opportunity", "targets": ["Testers", "Defect owners"], "steps": {
   "S1": S("Deep Reports", "Understand failure", "Failed results reviewed", ta=["DEEP"], tm=["DEEP"], bundle={"ta": "B11", "tm": "B11"}),
   "S2": S("Trends/tags or B23 if environment-related", "Narrow investigation", "Pattern analysis or reproduction", ta=["ANALYTICS_TRENDS", "TAGS"], tm=["ANALYTICS_TRENDS", "TAGS"], tc=["LIVE_TESTING"], cond=["B23 only if the failure is environment-related"], bundle={"tc": "B23"}),
   "S3": S("B14 if integration relevant", "Transfer findings", "Linked defect", ta=["JIRA_ADO"], tm=["JIRA_ADO"], bundle={"ta": "B14", "tm": "B14"}),
   "S4": S("TA triage agents if authorized, otherwise reports", "Improve investigation", "Relevant triage activity", ta=["TRIAGE_AGENTS"], tm=["DEEP"], cond=["TA triage agents only if authorized"])}},
 "AS06": {"name": "Coverage & Traceability", "applies": ["ta", "tm"], "entry": "Requirements and coverage need", "targets": ["QA leads", "BAs", "Designers"], "steps": {
   "S1": S("Requirement links", "Connect tests to requirements", "Links created", ta=["REQ_LINKS"], tm=["REQ_LINKS"]),
   "S2": S("Fields/tags + suites", "Define scope", "Tests organized", ta=["TAGS", "SUITES"], tm=["TAGS", "SUITES"], op="all"),
   "S3": S("Traceability report", "Review coverage evidence", "Traceability reviewed", ta=["TRACE"], tm=["TRACE"], bundle={"ta": "B15", "tm": "B15"}),
   "S4": S("Test creation or eligible AI planning", "Address verified gaps", "New tests reviewed and linked", ta=["AI_PLAN"], tm=["CASES", "AI_PLAN"], cond=["AI planning only if AI is verified"])}},
 "AS07": {"name": "Release Quality Management", "applies": ["ta", "tm"], "entry": "Verified release review need", "targets": ["QA managers", "Release owners"], "steps": {
   "S1": S("Deep Reports + core dashboards", "Project visibility", "Project results reviewed", ta=["DEEP", "CORE_DASH"], tm=["DEEP", "CORE_DASH"], op="all"),
   "S2": S("Fields/tags + Trends", "Define relevant scope", "Scoped review", ta=["TAGS", "ANALYTICS_TRENDS"], tm=["TAGS", "ANALYTICS_TRENDS"], op="all"),
   "S3": S("Release Readiness", "Review release evidence", "Release dashboard reviewed", ta=["RELEASE_READINESS"], tm=["RELEASE_READINESS"], bundle={"ta": "B16", "tm": "B16"}),
   "S4": S("TA B17 if shared release; TM sharing", "Extend visibility", "Relevant release scope reviewed", ta=["RELEASE_HEALTH_MULTI"], tm=["DEEP"], cond=["B17 only if a shared release across projects is verified"], bundle={"ta": "B17"})}},
 "AS08": {"name": "AI-assisted Test Productivity", "applies": ["ta", "tm", "tc"], "entry": "Relevant task and verified AI permission", "targets": ["Test designers", "Testers"], "steps": {
   "S1": S("AI planning or Run with AI", "Start relevant task", "Task performed", ta=["AI_PLAN"], tm=["AI_PLAN", "RUN_WITH_AI"], tc=["RUN_WITH_AI"], bundle={"ta": "B18", "tm": "B18"}),
   "S2": S("Review generated assets or results", "Validate output", "Review evidenced", ta=["DEEP"], tm=["AI_REVIEW_EDIT", "DEEP"], bundle={"tm": "B18"}),
   "S3": S("Shared cases/datasets/browser selection as applicable", "Extend proven workflow", "Extension used", tm=["SHARED_CASES", "DATASETS"], tc=["TC_BROWSER"], bundle={"tm": "B02|B03", "tc": "B22"}),
   "S4": S("Agent Rules or results review", "Integrate controlled usage", "Repeated reviewed use", tm=["AGENT_RULES", "DEEP"], ta=["DEEP"])}},
 "AS09": {"name": "AI Consistency & Governance", "applies": ["tm"], "entry": "AI usage and context/standards need", "targets": ["Admins", "Leads", "AI users"], "steps": {
   "S1": S("Account settings + project context", "Verify governance", "Permission/config verified", tm=["ACCOUNT_AI_SETTINGS", "PROJECT_CONTEXT"], op="all", bundle={"tm": "B20"}),
   "S2": S("Agent Rules + knowledge sources", "Provide instructions", "Context configured", tm=["AGENT_RULES", "CONTEXT_SOURCES"], op="all", bundle={"tm": "B20|B21"}),
   "S3": S("Discard feedback + memory suggestions", "Review corrections", "Feedback reviewed", tm=["DISCARD_FEEDBACK", "MEMORY"], op="all", bundle={"tm": "B19"}),
   "S4": S("Conversation context + personalization", "Maintain consistency", "Relevant context reused", tm=["CONTEXT_SOURCES", "MEMORY"], op="all", bundle={"tm": "B19|B21"})}},
 "AS10": {"name": "Execution Environment Expansion", "applies": ["ta", "tm", "tc"], "entry": "Browser/device/private access/capacity need", "targets": ["Testers", "Infrastructure admins"], "steps": {
   "S1": S("TestCloud readiness; Tunnel if needed", "Verify access", "Environment ready", ta=["CLOUD_EXEC"], tm=["TC_BROWSER"], tc=["TC_BROWSER", "TUNNEL"], cond=["Tunnel only if the app is on a private network"]),
   "S2": S("TA cloud execution / TM authorized Run with AI", "Execute on target", "Target execution", ta=["CLOUD_EXEC"], tm=["RUN_WITH_AI"], tc=["RUN_WITH_AI"], bundle={"tm": "B22", "tc": "B22"}),
   "S3": S("Browser selection / Live Testing / Private Devices", "Expand relevant coverage", "Environment-specific use", tc=["TC_BROWSER", "LIVE_TESTING", "PRIVATE_DEVICES"], tm=["TC_BROWSER"], ta=["CLOUD_EXEC"]),
   "S4": S("Capacity monitoring + reports", "Review and optimize", "Capacity or outcome reviewed", tc=["CAPACITY", "DEEP"], ta=["DEEP"], tm=["DEEP"], op="all")}},
}
for sid, s in STRATS.items():
    s["id"] = sid; s["exit"] = "Relevant workflow objective evidenced, lifecycle exit, explicit deferral, or intervention limit. Measure customer outcome separately from usage."

W("capability_map.json", {"_meta": {"title": "Capability map (versioned separately from adopting/feature_catalog.json)", "version": VER, "effective_date": DATE, "status": "proposed mapping; canonical IDs are the catalog keys (product|name). Appendix IDs TA-nn/TM-nn/TC-nn are positions in the catalog list, never replacements.", "source": SRC}, "capabilities": CAPS})
W("bundle_library.json", {"_meta": {"title": "Bundle library B01-B24 and feature relationships", "version": VER, "effective_date": DATE, "status": "proposed (Playbook section 4); not verified compatibility claims until strategy_validate.py marks a relation verified", "source": SRC, "relation_types": {"PRE": "verified technical prerequisite", "COM": "complementary", "PRO": "logical value progression (never a prerequisite)", "ALT": "alternative", "CON": "conditional extension"}}, "bundles": bundles, "relationships": RELS})
W("strategy_library.json", {"_meta": {"title": "Strategy library AS01-AS10 (S1-S4 are capability steps, not email numbers)", "version": VER, "effective_date": DATE, "status": "proposed business design; shadow only", "source": SRC}, "strategies": STRATS})
W("strategy_config.json", {
 "_meta": {"title": "Strategy engine configuration (shadow only)", "version": VER, "effective_date": DATE, "status": "ranking weights and Operating policy are EXPERIMENTAL / NOT approved (Playbook sections 3 and 7). Nothing here authorizes a send."},
 "ranking": {"weights": {"customer_value": 0.30, "evidence": 0.25, "workflow_relevance": 0.20, "feasibility": 0.15, "lifecycle_contribution": 0.10}, "scale": [0, 5], "near_tie_points": 5, "approved": False,
             "rule": "A score is computed only when every dimension has evidence. Otherwise the candidate is 'not scorable' and is never ranked above a scored one by default. Within five points the engine reports 'investigate discriminating evidence', not a winner. A score never overrides a gate."},
 "gates": ["package_applicability", "account_entitlement", "user_entitlement", "availability", "technical_prerequisites", "customer_restrictions", "workflow_relevance", "sufficient_evidence", "catalog_knowledge", "customer_facing_link"],
 "gate_outcomes": {"pass": "eligible", "unknown": "Verify (never recommended)", "fail": "Exclude"},
 "need_decisions": ["Develop", "Investigate", "Monitor"],
 "maturity": {"levels": ["W0", "W1", "W2", "W3", "W4"], "repeated_min_weeks": 2, "repeated_min_weeks_status": "proposed minimal reading of 'repeated' (evidence in two different weeks); configurable; not an approved threshold",
              "W3_requires": "verified external or connected-workflow evidence", "W4_requires": "outcome evidence"},
 "operating": {"modes": ["Sustain", "Optimize", "Deepen", "Expand", "Recover"],
               "policy_status": "PROPOSED, NOT APPROVED: weekly evaluation, trigger-based outreach, max 4 proactive emails per 42-day intervention, rolling 7-day recipient interval, FU1-FU2, 30-day development cooldown. Shadow only until the business owner confirms.",
               "intervention_days": 42, "max_proactive": 4, "followups": ["FU1", "FU2"], "development_cooldown_days": 30, "decline_thresholds": "NOT DEFINED: no meaningful-decline threshold or stability window is invented", "newly_operating": "monitoring flag, not a lifecycle stage"},
 "adopting_policy": {"source": "programs/ops_guards.json adopting", "note": "4 proactive emails / 28 days from the confirmed first send, rolling 7-day recipient interval, no automatic reopen. Read at run time, never copied."},
 "comm_types": ["Initial Recommendation", "Progressive Recommendation", "FU1 Barrier Discovery", "FU2 Value Discovery", "FU3 Intent Clarification", "Recovery Guidance"],
})
print("libraries written: %d capabilities, %d bundles, %d relationships, %d strategies, %d steps" % (len(CAPS), len(bundles), len(RELS), len(STRATS), sum(len(s["steps"]) for s in STRATS.values())))
