#!/usr/bin/env python3
"""Customer Strategy Library v2 (spec Customer_Strategy_Library_v2.md, 5 Dec 2026). SHADOW ONLY.
Encodes the proposed workflow variants (spec section 4) as a versioned library, independent of the Feature Catalog, the Operating Action Catalog and the v1 strategy library, and validates every step against the catalog and the verified relationships.
Writes programs/strategy_library_v2.json and out/latest/strategy_v2_validation.json (+ docs/strategy_v2_validation_register.md). Nothing here authorizes a send."""
import hashlib, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda *p: json.load(open(os.path.join(ROOT, *p)))
VER, DATE = "2.0.0", "2026-12-05"

MODEL = {
    "dimensions": ["lifecycle_stage", "current_health", "intervention_objective", "participation_development", "capability_development", "strategy_decision", "release_eligibility"],
    "objectives": ["establish_develop", "recover", "advance", "sustain", "optimize", "deepen", "expand"],
    "decisions": {"Develop": "a verified candidate passed the selection gates; open verifications are listed; never send eligibility",
                  "Investigate": "a hypothesis or opportunity needs discriminating evidence from an authorized source",
                  "Verify": "a selection gate is Unknown: only the dependent candidate or step waits",
                  "Monitor": "no actionable opportunity and no unresolved recovery signal: no proactive message",
                  "Hold": "a restriction, case, reply or owner decision blocks outreach"},
    "participation_codes": {"P01": "License allocation", "P02": "Access enablement", "P03": "First value", "P04": "Re-engagement", "P05": "Usage development", "P06": "Team workflow"},
    "operating_modes": {"O01": "Sustain", "O02": "Optimize", "O03": "Deepen", "O04": "Expand", "O05": "Recover"},
    "gate_states": ["Pass", "Fail", "Unknown", "N/A"],
    "gates": ["product_applicability", "customer_relevance", "availability", "account_entitlement", "user_entitlement_permission", "technical_readiness", "evidence_integrity", "restrictions"],
    "relation_types": {"PRE": "verified technical prerequisite", "COM": "complementary", "PRO": "logical progression (never a prerequisite)", "ALT": "alternative", "CON": "conditional extension"},
    "evidence_levels": ["Unknown", "Previously Observed", "Recently Used", "Established", "Sustained"],
    "workflow_maturity": ["W0 unknown", "W1 established", "W2 repeated", "W3 integrated", "W4 optimized (needs measured improvement)"],
    "communication": {"adopting": "read at run time from programs/ops_guards.json (28 days, max four proactive, rolling seven days, max three consecutive follow-ups, no automatic reopen)",
                      "operating_proposed_not_approved": {"days": 42, "max_proactive": 4, "max_consecutive_followups": 2, "recipient_interval_days": 7, "cooldown_days": 30, "reassessment": "after cooldown"}},
    "ranking": "experimental weights are read from programs/strategy_config.json (not approved); a score never overrides a gate",
}

# step helper: p primary capability key (None = verification or behaviour step with no feature), s up to two supporting keys.
def st(i, obj, p, s=(), rel=None, role="core", cond=None, alt=None, done="", skip=""):
    return {"id": "V%d" % i, "objective": obj, "primary": p, "supporting": list(s), "relation_to_previous": rel, "role": role, "condition": cond, "alternative_group": alt, "completion": done, "skip_if": skip}

def V(vid, strat, name, scope, objective, entry, select, purchased, targets, steps, prereq, behavior, completion, hold, reassess, exit_, outcome, owner="Linh sends every message; account admin or participant acts"):
    return {"id": vid, "strategy": strat, "name": name, "scope": scope, "customer_objective": objective, "entry_evidence": entry, "selection_evidence": select, "purchased_capabilities": purchased,
            "target_participants": targets, "intervention_owner": owner, "steps": steps, "technical_prerequisites": prereq, "expected_behavior": behavior, "completion_evidence": completion,
            "skip_conditions": ["a step with Established completion evidence for the target participants is skipped", "a step that is irrelevant to the verified workflow is skipped"], "hold_conditions": hold, "reassessment_conditions": reassess, "exit_conditions": exit_, "intended_customer_outcome": outcome}

COMMON_REASSESS = ["different workflow discovered", "entitlement or restriction change invalidates a dependent step", "new catalog version changes a relationship or availability"]
COMMON_EXIT = ["objective evidenced for the target participants", "Operating reached (Adopting closes)", "cap or deadline reached", "explicit deferral"]
VARIANTS = [
 V("AS01-TM", "AS01", "Test Asset Organization (manual)", ["tm"], "Keep manual test assets usable and easy to find", ["manual test cases exist", "authoring or readiness need evidenced"], ["existing assets", "readiness or reuse opportunity"],
   ["True Manual (True Platform)"], ["authors", "reviewers", "testers"],
   [st(1, "Review and publish relevant drafts", "CASES", ["LIST"], None, "core", done="relevant drafts reviewed and published", skip="no drafts, or drafts already published"),
    st(2, "Find tests with list, fields and tags", "LIST", ["TAGS"], "PRO", "core", done="list or tag use by target participants"),
    st(3, "Reuse shared cases or datasets", "SHARED_CASES", ["DATASETS"], "PRO", "conditional", cond="a reuse need is evidenced", done="shared case or dataset used"),
    st(4, "Group cases into suites", "SUITES", [], "PRO", "core", done="suite created from organized cases")],
   ["a True Manual project", "published cases to run (only Published cases count toward coverage)"], "organized assets", "usable organized assets; actual reuse where relevant",
   ["authors cannot be identified", "owner decision pending"], COMMON_REASSESS, COMMON_EXIT, "Assets the team trusts and can find"),
 V("AS01-TA", "AS01", "Test Asset Organization (automation)", ["ta"], "Keep automated assets organized for execution", ["automated assets uploaded or created"], ["organization opportunity evidenced"],
   ["True Automation (Studio + True Platform)"], ["automation engineers", "leads"],
   [st(1, "Group tests into suites", "SUITES", [], None, "core", done="suites exist in True Platform"),
    st(2, "Add fields and tags", "TAGS", [], "PRO", "core", done="tags or fields used"),
    st(3, "Reusable execution groups", "REUSE_SUITES", [], "PRO", "conditional", cond="reuse need evidenced; no catalog entry exists", done="not observable"),
    st(4, "Orchestrate runs if needed", "ORCH", [], "PRO", "conditional", cond="runs need coordination", done="run configuration created")],
   ["a repository synced to True Platform for orchestration"], "organized assets used in execution", "organized assets used in execution", ["no suites or repository evidence"], COMMON_REASSESS, COMMON_EXIT, "Organized automated assets used in execution"),
 V("AS02-TM", "AS02", "Repeatable Execution (manual)", ["tm"], "Run ready manual tests the same way each cycle", ["published cases or suites exist", "execution need evidenced"], ["ready assets", "execution need"],
   ["True Manual (True Platform)"], ["testers", "test lead"],
   [st(1, "Group ready cases into suites", "SUITES", [], None, "core", done="suite used for a run"),
    st(2, "Run the suite manually", "MANUAL_RUN", ["TESTPAK"], "PRO", "core", done="manual runs started in True Platform"),
    st(3, "Make the run recurring", "SCHED", [], "PRO", "conditional", cond="a recurring cycle is evidenced", done="repeated manual runs of the same scope"),
    st(4, "Follow progress and reports", "TESTPAK", ["DEEP"], "COM", "core", done="progress or report viewed by testers")],
   ["a manual run must be active before TestPak progress exists"], "relevant execution and repeatability", "relevant execution and repeatability", ["no ready assets"], COMMON_REASSESS, COMMON_EXIT, "Consistent manual execution with results in one place"),
 V("AS02-TA", "AS02", "Repeatable Execution (automation)", ["ta"], "Reduce effort to run the same automation each cycle", ["automated assets and executions exist", "repeatability or efficiency need evidenced"], ["evidenced need; zero schedules is not a need; efficient external CI is not a need"],
   ["True Automation (Studio + True Platform)"], ["automation engineers"],
   [st(1, "Coordinate suites with run orchestration", "ORCH", ["SUITES"], None, "core", done="run configuration in True Platform"),
    st(2, "Bulk configure or schedule if relevant", "BULK", ["SCHED"], "PRO", "conditional", cond="manual configuration or manual starts are the evidenced effort", alt="cfg", done="schedule or bulk configuration used"),
    st(3, "Watch executions in Live Monitor", "LIVE_MONITOR", [], "PRO", "core", done="Live Monitor viewed"),
    st(4, "Review reports", "DEEP", [], "PRO", "core", done="reports viewed after runs")],
   ["a repository synced to True Platform for scheduling", "somewhere to run (agent or cloud environment)"], "execution continuity; measured improvement only for optimization", "execution continuity and measured improvement for optimization",
   ["CI/CD cadence unknown", "manual effort unknown"], COMMON_REASSESS, COMMON_EXIT, "Less manual effort per cycle, measured separately"),
 V("AS03-TM", "AS03", "Test Maintenance Efficiency", ["tm"], "Reduce repeated work when tests change", ["actual maintenance need or repeated work evidenced (limited evidence: no updated_at)"], ["maintenance need"],
   ["True Manual (True Platform)"], ["authors", "test owners"],
   [st(1, "Find affected tests", "LIST", ["TAGS"], None, "core", done="list or tag use"),
    st(2, "Share repeated steps", "SHARED_CASES", [], "PRO", "conditional", cond="repeated steps evidenced", done="shared case used"),
    st(3, "Compare versions", "VERSION_COMPARE", [], "PRO", "core", done="version comparison opened"),
    st(4, "Update during execution", "UPDATE_EXEC", [], "PRE", "conditional", cond="an active manual run exists", done="updated case used in a run")],
   ["an active manual execution for step 4"], "relevant changes reviewed and used; effort improvement measured separately", "relevant changes reviewed and used", ["maintenance not observable (B10)"], COMMON_REASSESS, COMMON_EXIT, "Fewer repeated edits"),
 V("AS04-SRR", "AS04", "Shared Results Review", ["ta", "tm"], "Everyone who needs results can open and review them", ["results available", "relevant review participation gap"], ["results exist", "target participants do not review"],
   ["True Automation or True Manual"], ["testers", "leads"],
   [st(1, "Confirm access to relevant results", None, [], None, "core", done="target participants can open the project", skip="access verified"),
    st(2, "Open detailed reports", "DEEP", [], "PRO", "core", done="report views by target participants"),
    st(3, "Share a report", "DEEP", [], "PRO", "conditional", cond="others need the results", done="shared report (merged views cannot prove it)"),
    st(4, "Review on a rhythm", None, ["CORE_DASH"], "PRO", "core", done="review in repeated weeks")],
   ["target participants hold licence, role and effective access"], "target participants review relevant results", "target participants review relevant results", ["access unknown for target participants"], COMMON_REASSESS, COMMON_EXIT, "Shared view of quality"),
 V("AS04-QTA", "AS04", "Quality Trend Analysis", ["ta", "tm"], "See quality change over time", ["review already exists", "deeper analysis opportunity"], ["review established", "trend question evidenced"],
   ["True Automation or True Manual"], ["leads", "quality owners"],
   [st(1, "Open Analytics and Trends", "ANALYTICS_TRENDS", [], None, "core", done="Trends viewed (merged views: family level)"),
    st(2, "Slice by fields and tags", "TAGS", [], "PRO", "core", done="tag or field filter used"),
    st(3, "Open detailed reports", "DEEP", [], "PRO", "core", done="detailed report viewed"),
    st(4, "Hold a quality review routine", None, [], "PRO", "core", done="review in repeated weeks")],
   ["results over several weeks"], "meaningful trend analysis; decision impact separate", "meaningful trend analysis", ["no results history"], COMMON_REASSESS, COMMON_EXIT, "Earlier sight of quality change"),
 V("AS04-EV", "AS04", "Execution Visibility", ["ta", "tm"], "Know what is running and how it ends", ["need to monitor execution evidenced"], ["execution owners exist"],
   ["True Automation or True Manual"], ["execution owners"],
   [st(1, "Monitor with Live Monitor or TestPak", "LIVE_MONITOR", ["TESTPAK"], None, "core", alt="mon", done="monitor viewed during runs"),
    st(2, "Read results reports", "DEEP", [], "PRO", "core", done="reports viewed"),
    st(3, "Check trends", "ANALYTICS_TRENDS", [], "PRO", "core", done="Trends viewed")],
   ["runs happen in True Platform"], "monitoring and review observed", "monitoring and review observed", ["runs happen only outside True Platform"], COMMON_REASSESS, COMMON_EXIT, "Live sight of execution"),
 V("AS05", "AS05", "Failure Investigation and Resolution", ["ta", "tm", "tc"], "Understand and resolve repeated failures", ["failure pattern", "investigation improvement opportunity"], ["descriptive repeated failures, persistence, trend, interruptions, resolution evidence"],
   ["True Automation, True Manual or TestCloud"], ["testers", "engineers"],
   [st(1, "Open detailed reports for failed results", "DEEP", [], None, "core", done="failed results reviewed"),
    st(2, "Analyse the test pattern", "ANALYTICS_TRENDS", ["TAGS"], "PRO", "core", alt="inv", done="pattern analysis"),
    st(2, "Reproduce in the environment", "LIVE_TESTING", [], "ALT", "conditional", cond="failure is environment-related and Live Testing is owned", alt="inv", done="reproduction"),
    st(3, "Link a defect", "JIRA_ADO", [], "PRO", "conditional", cond="a defect tool is connected and relevant", done="linked defect (configuration is not usage)"),
    st(4, "Verify resolution or use authorized AI assistance", "TRIAGE_AGENTS", [], "CON", "conditional", cond="AI verified on", done="verified resolution; pass-after-fail alone is insufficient")],
   ["no universal failure threshold: investigate before recommending"], "investigation and verification evidence", "investigation and verification evidence", ["failure type unknown (B6)"], COMMON_REASSESS, COMMON_EXIT, "Failures understood and closed out"),
 V("AS06", "AS06", "Coverage and Traceability", ["ta", "tm"], "Show which requirements the tests cover", ["requirement workflow", "coverage need evidenced"], ["requirement links in use or a stated coverage need"],
   ["True Automation or True Manual"], ["BAs", "designers", "leads"],
   [st(1, "Link requirements to tests", "REQ_LINKS", [], None, "core", done="links created"),
    st(2, "Define scope with fields, tags and suites", "TAGS", ["SUITES"], "PRO", "core", done="scope defined"),
    st(3, "Review the traceability report", "TRACE", [], "PRO", "core", done="traceability report viewed"),
    st(4, "Address gaps", "CASES", ["AI_PLAN"], "PRO", "conditional", cond="gaps found; AI only if verified", done="gaps addressed")],
   ["linked requirements before the report has content"], "relevant coverage assessed and gaps addressed", "relevant coverage assessed and gaps addressed", ["requirement source unknown"], COMMON_REASSESS, COMMON_EXIT, "Known coverage"),
 V("AS07", "AS07", "Release Quality", ["ta", "tm"], "Judge release quality from results", ["release scope", "release assessment need"], ["scoped release evidence; project count is not shared release scope"],
   ["True Automation or True Manual"], ["release owners", "QA managers"],
   [st(1, "Review reports and analytics", "DEEP", ["CORE_DASH"], None, "core", done="reports and dashboards viewed"),
    st(2, "Define the release scope", "TAGS", [], "PRO", "core", done="scope defined"),
    st(3, "Open Release Readiness", "RELEASE_READINESS", [], "PRO", "core", done="Release Readiness viewed"),
    st(4, "Cross-project view or sharing", "RELEASE_HEALTH_MULTI", ["DEEP"], "PRO", "conditional", cond="a shared release across projects is verified (TA)", alt="ext", done="multi-project view or shared report")],
   ["a verified shared release scope for the multi-project step"], "scoped assessment evidence", "scoped assessment evidence", ["release scope unknown"], COMMON_REASSESS, COMMON_EXIT, "Release decisions backed by results"),
 V("AS08-PLAN", "AS08", "AI-assisted authoring (planning and review)", ["ta", "tm"], "Draft useful test cases faster and review them", ["task-specific value", "verified AI readiness"], ["AI setting verified on", "a concrete authoring task"],
   ["True Automation or True Manual with AI on"], ["test designers", "testers"],
   [st(1, "Verify AI readiness", "ACCOUNT_AI_SETTINGS", [], None, "core", done="AI setting verified on the admin page"),
    st(2, "Plan with AI, then review and publish", "AI_PLAN", ["AI_REVIEW_EDIT"], "PRE", "core", done="generated output reviewed and published"),
    st(3, "Reuse shared cases or datasets", "SHARED_CASES", ["DATASETS"], "COM", "conditional", cond="task needs reuse", done="reuse in generated output"),
    st(4, "Review consistency", "DEEP", [], "PRO", "conditional", cond="repeated AI use", done="repeated reviewed use")],
   ["AI enabled for the organization (admin page only: B2)"], "useful task and reviewed output, not any AI event", "useful task and reviewed output", ["AI readiness unknown"], COMMON_REASSESS, COMMON_EXIT, "Faster reviewed drafts"),
 V("AS08-RUN", "AS08", "AI-assisted execution (Run with AI)", ["ta", "tm", "tc"], "Run clear manual steps with an AI runner and review the result", ["task-specific value", "verified AI readiness"], ["AI setting verified on", "steps clear enough to run"],
   ["True Manual with AI on", "TestCloud type for desktop/mobile"], ["testers"],
   [st(1, "Verify AI readiness", "ACCOUNT_AI_SETTINGS", [], None, "core", done="AI setting verified on the admin page"),
    st(2, "Run with AI and review", "RUN_WITH_AI", ["DEEP"], "PRE", "core", done="run reviewed"),
    st(3, "Pick a browser option", "TC_BROWSER", [], "CON", "conditional", cond="TestCloud type owned", done="browser selected")],
   ["AI enabled", "TestCloud licence for desktop and mobile targets"], "useful task and reviewed output", "useful task and reviewed output", ["AI readiness unknown", "TestCloud type unverified"], COMMON_REASSESS, COMMON_EXIT, "Executed steps reviewed by a person"),
 V("AS09", "AS09", "AI Consistency and Governance", ["tm"], "Make AI output follow the team's standards", ["established AI workflow", "consistency or governance need"], ["AI workflow established", "standards need evidenced"],
   ["True Manual with AI on"], ["admins", "leads", "authors"],
   [st(1, "Check settings and project context", "ACCOUNT_AI_SETTINGS", ["PROJECT_CONTEXT"], None, "core", done="settings and context verified"),
    st(2, "Add rules and knowledge", "AGENT_RULES", ["CONTEXT_SOURCES"], "PRO", "core", done="rules configured"),
    st(3, "Use feedback and memory", "DISCARD_FEEDBACK", ["MEMORY"], "COM", "core", done="feedback workflow in use"),
    st(4, "Reuse context and personalization", "CONTEXT_SOURCES", ["MEMORY"], "PRO", "conditional", cond="repeated AI use", done="context reused")],
   ["AI enabled"], "verified configuration and feedback workflow, not assumed quality gain", "verified configuration and feedback workflow", ["AI unknown"], COMMON_REASSESS, COMMON_EXIT, "Consistent AI output"),
 V("AS10-BROWSER", "AS10", "Environment Expansion: browser coverage", ["ta", "tm", "tc"], "Cover the browsers the customers' users use", ["specific browser need evidenced"], ["target browser named"],
   ["TestCloud type that covers the browser"], ["automation or environment owners"],
   [st(1, "Verify entitlement and requirements", "TC_BROWSER", [], None, "core", done="type verified on the admin page"),
    st(2, "Configure the target browser", "TC_BROWSER", [], "PRE", "core", done="target browser configured"),
    st(3, "Execute on the target", "CLOUD_EXEC", [], "PRO", "core", done="target execution"),
    st(4, "Review reliability", "DEEP", [], "PRO", "core", done="measured improvement")],
   ["TestCloud entitlement on the admin page"], "target execution and measured improvement", "target execution and measured improvement", ["entitlement unknown"], COMMON_REASSESS, COMMON_EXIT, "Wider browser coverage"),
 V("AS10-PRIVATE", "AS10", "Environment Expansion: private environment", ["ta", "tm", "tc"], "Test an app that is not on the public internet", ["private network application evidenced"], ["need stated or verified"],
   ["TestCloud with Tunnel"], ["automation or environment owners"],
   [st(1, "Verify entitlement and requirements", "TUNNEL", [], None, "core", done="Tunnel eligibility verified"),
    st(2, "Choose a Tunnel", "TUNNEL", [], "PRE", "core", done="Tunnel selected"),
    st(3, "Execute against the private app", "RUN_WITH_AI", ["CLOUD_EXEC"], "PRO", "core", done="execution through the Tunnel"),
    st(4, "Review reliability", "DEEP", [], "PRO", "core", done="measured improvement")],
   ["Tunnel chosen inside Run with AI (verified relationship TC-03 to TC-02)"], "target execution and measured improvement", "target execution and measured improvement", ["entitlement unknown"], COMMON_REASSESS, COMMON_EXIT, "Private apps tested in the cloud"),
 V("AS10-INVESTIGATE", "AS10", "Environment Expansion: environment investigation", ["ta", "tm", "tc"], "Reproduce an environment-specific failure", ["environment-related failure evidenced"], ["failure is environment-related (B6: not observable today)"],
   ["TestCloud with Live Testing"], ["testers", "environment owners"],
   [st(1, "Verify entitlement and requirements", "LIVE_TESTING", [], None, "core", done="Live Testing verified"),
    st(2, "Reproduce on the target environment", "LIVE_TESTING", ["TC_BROWSER"], "PRO", "core", done="reproduction"),
    st(3, "Review reliability", "DEEP", [], "PRO", "core", done="measured improvement")],
   ["Live Testing owned"], "target execution and measured improvement", "target execution and measured improvement", ["entitlement unknown"], COMMON_REASSESS, COMMON_EXIT, "Environment cause confirmed"),
 V("AS10-CAPACITY", "AS10", "Environment Expansion: capacity optimization", ["ta", "tm", "tc"], "Use cloud sessions without waiting", ["capacity need evidenced"], ["queueing or capacity limit evidenced"],
   ["TestCloud ownership"], ["automation owners"],
   [st(1, "Verify entitlement", "CAPACITY", [], None, "core", done="ownership verified"),
    st(2, "Monitor capacity", "CAPACITY", [], "PRO", "core", done="capacity viewed"),
    st(3, "Review outcomes in reports", "DEEP", [], "PRO", "core", done="measured improvement")],
   ["TestCloud ownership on the admin page"], "capacity or outcome reviewed", "capacity or outcome reviewed", ["entitlement unknown"], COMMON_REASSESS, COMMON_EXIT, "Less waiting for sessions"),
]


def build():
    cm = J("programs", "capability_map.json"); caps = cm["capabilities"]; val = J("out", "latest", "strategy_validation.json")
    feats = {f["id"]: f for f in val["features"]}; rels = {(r["from"], r["to"]): r for r in val["relationships"]}
    reg = []; counts = {"steps": 0, "mapped": 0, "unmapped": 0, "no_feature_step": 0, "blocked": 0}; findings = []
    def ids(cap, scope):
        c = caps.get(cap) or {}; out = []
        for p in scope:
            out += c.get(p, [])
        return out
    for v in VARIANTS:
        v["catalog_refs"] = {}
        prev_ids = None
        for s in v["steps"]:
            counts["steps"] += 1
            refs = {}
            for role, keys in (("primary", [s["primary"]] if s["primary"] else []), ("supporting", s["supporting"])):
                for k in keys:
                    refs.setdefault(k, ids(k, v["scope"]))
            s["catalog_refs"] = refs
            # structure rule: one objective, one primary, at most two supporting
            ok_struct = bool(s["objective"]) and len(s["supporting"]) <= 2
            pri = ids(s["primary"], v["scope"]) if s["primary"] else []
            status = []
            if not s["primary"]:
                counts["no_feature_step"] += 1; status.append("verification or behaviour step: no feature")
            elif not pri:
                counts["unmapped"] += 1; status.append("unmapped: no catalog entry for this scope; the step cannot be recommended")
                findings.append({"variant": v["id"], "step": s["id"], "severity": "medium", "issue": "capability %s has no catalog entry for scope %s" % (s["primary"], "/".join(v["scope"])), "handling": "hold the dependent step; ask the product team to confirm"})
            else:
                counts["mapped"] += 1
                bad = [i for i in pri if feats.get(i, {}).get("recommendation_status", "").startswith("blocked")]
                if bad:
                    counts["blocked"] += 1; status.append("blocked by knowledge or applicability: " + ", ".join(bad))
                    findings.append({"variant": v["id"], "step": s["id"], "severity": "medium", "issue": "catalog entry %s is blocked (%s)" % (", ".join(bad), feats[bad[0]]["recommendation_status"]), "handling": "hold the dependent step until the entry is completed"})
                else:
                    status.append("mapped to " + ", ".join(pri))
            # relationship validation
            rel = None
            if s["relation_to_previous"] and prev_ids and pri:
                found = [(a, b) for a in prev_ids for b in pri if (a, b) in rels]
                hit = [rels[x] for x in found]
                if hit:
                    rel = {"declared": s["relation_to_previous"], "documented": hit[0]["type"], "quote_verified": bool(hit[0]["verified"]), "quote": hit[0]["quote"], "pair": "%s to %s" % found[0]}
                    if s["relation_to_previous"] == "PRE" and hit[0]["type"] != "PRE":
                        findings.append({"variant": v["id"], "step": s["id"], "severity": "high", "issue": "declared PRE but the documented relation is %s" % hit[0]["type"], "handling": "treat as logical progression"})
                else:
                    rel = {"declared": s["relation_to_previous"], "documented": None, "quote_verified": False, "pair": None}
                    if s["relation_to_previous"] == "PRE":
                        findings.append({"variant": v["id"], "step": s["id"], "severity": "high", "issue": "PRE has no verified source: demoted to logical progression until verified", "handling": "never block a customer step on an unverified prerequisite"})
                        s["relation_to_previous"] = "PRO"
                        rel["declared"] = "PRE (demoted to PRO)"
            elif s["relation_to_previous"]:
                rel = {"declared": s["relation_to_previous"], "documented": None, "quote_verified": False, "pair": None}
            if pri: prev_ids = pri
            vpre = sorted({"%s (%s)" % (a, r["quote"][:60]) for (a, b), r in rels.items() if b in pri and r["type"] == "PRE" and r["verified"]})
            reg.append({"variant": v["id"], "step": s["id"], "objective": s["objective"], "primary": s["primary"], "primary_catalog_ids": pri, "supporting": s["supporting"], "role": s["role"], "structure_ok": ok_struct, "status": "; ".join(status), "relationship": rel,
                        "knowledge": [feats[i]["recommendation_status"] for i in pri if i in feats], "documentation": [d for i in pri for d in (feats.get(i, {}).get("documentation") or [])][:2], "entitlement": [feats[i]["knowledge_class"] for i in pri if i in feats][:2], "verified_technical_prerequisites": vpre})
    lib = {"_meta": {"title": "Customer Strategy Library v2 (workflow variants; steps are not email numbers)", "version": VER, "effective_date": DATE, "status": "proposed business design; shadow only; not approved for production",
                     "source": "Customer_Strategy_Library_v2.md section 4", "depends_on": {"capability_map": val["_meta"]["versions"]["capability_map"], "feature_catalog_sha256": val["_meta"]["versions"]["feature_catalog"]["sha256"], "operating_action_catalog": val["_meta"]["versions"]["operating_action_catalog"], "strategy_library_v1": val["_meta"]["versions"]["strategy_library"]},
                     "independence": "Feature Catalog, Operating Action Catalog, v1 Strategy Library and this library are versioned separately; this file never edits the others"},
           "model": MODEL, "variants": {v["id"]: v for v in VARIANTS}}
    lib["_meta"]["sha256"] = hashlib.sha256(json.dumps(lib["variants"], sort_keys=True).encode()).hexdigest()[:16]
    json.dump(lib, open(os.path.join(ROOT, "programs", "strategy_library_v2.json"), "w"), indent=1)
    rel_summary = {"declared": sum(1 for r in reg if r["relationship"]), "documented_verified": sum(1 for r in reg if r["relationship"] and r["relationship"]["quote_verified"]),
                   "logical_only": sum(1 for r in reg if r["relationship"] and not r["relationship"]["quote_verified"]), "pre_verified": sum(1 for r in reg if r["verified_technical_prerequisites"])}
    out = {"_meta": {"title": "Feature relationship and workflow variant validation register", "date": DATE, "library_version": VER, "library_sha256": lib["_meta"]["sha256"], "basis": "catalog entries, verified relationships and knowledge status in out/latest/strategy_validation.json; no product claim beyond them"},
           "summary": dict(counts, variants=len(VARIANTS), relationships=rel_summary, findings=len(findings), strategies=len({v["strategy"] for v in VARIANTS})), "register": reg, "findings": findings,
           "relationship_rule": "An arrow is logical progression unless a documented relation is found in the catalog; PRE needs a verified source or is demoted"}
    json.dump(out, open(os.path.join(ROOT, "out", "latest", "strategy_v2_validation.json"), "w"), indent=1)
    md = ["# Feature relationship and workflow variant validation register (v2, shadow)", "", "Library %s, %s variants, %d steps. Aggregates and catalog references only." % (VER, len(VARIANTS), counts["steps"]), "",
          "Steps mapped %(mapped)d, verification or behaviour steps %(no_feature_step)d, unmapped %(unmapped)d, blocked by knowledge %(blocked)d." % counts, "",
          "Relationships declared %(declared)d: documented and verified %(documented_verified)d, logical progression only %(logical_only)d, steps with a verified technical prerequisite %(pre_verified)d." % rel_summary, "", "| Variant | Step | Primary | Catalog IDs | Relation | Status |", "|---|---|---|---|---|---|"]
    for r in reg:
        rel = r["relationship"]; rt = "-" if not rel else "%s%s" % (rel["declared"], " (verified: %s)" % rel["pair"] if rel["quote_verified"] else " (logical)")
        md.append("| %s | %s | %s | %s | %s | %s |" % (r["variant"], r["step"], r["primary"] or "-", ", ".join(r["primary_catalog_ids"]) or "-", rt, r["status"]))
    md += ["", "## Findings", ""] + ["- %s %s: %s. Handling: %s." % (f["variant"], f["step"], f["issue"], f["handling"]) for f in findings]
    open(os.path.join(ROOT, "docs", "strategy_v2_validation_register.md"), "w").write("\n".join(md) + "\n")
    print("strategy library v2: %d variants, %d steps (%d mapped, %d unmapped, %d blocked), relationships %s, findings %d" % (len(VARIANTS), counts["steps"], counts["mapped"], counts["unmapped"], counts["blocked"], rel_summary, len(findings)))
    return 0


if __name__ == "__main__":
    sys.exit(build())
