#!/usr/bin/env python3
"""Customer Strategy Library v2 decision layer (spec 5 Dec 2026). SHADOW ONLY: reads existing evidence and the v2 library, decides, never sends, never writes the real ledger.
decide(f) is a pure function of a normalized facts dict, so the same code runs on real accounts (real_facts) and on synthetic acceptance scenarios (strategy_v2_scenarios.py).
Independent dimensions: lifecycle stage, current health, intervention objective, participation, capability, strategy decision, release eligibility. Decisions: Develop, Investigate, Verify, Monitor, Hold.
Unknown is never a pass: it blocks only the dependent candidate. Six guard patterns stop an opportunity that rests on a single weak signal; a recovery signal is kept apart from the capability assessment."""
import collections, copy, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda *p: json.load(open(os.path.join(ROOT, *p)))
LIB = J("programs", "strategy_library_v2.json"); VARS = LIB["variants"]
VAL = J("out", "latest", "strategy_validation.json"); VREG = J("out", "latest", "strategy_v2_validation.json")["register"]
STEP_REG = {(r["variant"], r["step"]): r for r in VREG}
SELECTION_GATES = ("product_applicability", "customer_relevance", "availability", "account_entitlement", "evidence_integrity")
RELEASE_GATES = ("user_entitlement_permission", "technical_readiness")
CORE_ENT = {"ACCOUNT_AI_SETTINGS", "AI_PLAN", "AI_REVIEW_EDIT", "RUN_WITH_AI", "TRIAGE_AGENTS", "AGENT_RULES", "MEMORY", "DISCARD_FEEDBACK", "PROJECT_CONTEXT", "CONTEXT_SOURCES"}
AI_CAPS = CORE_ENT; TC_CAPS = {"TC_BROWSER", "TUNNEL", "CLOUD_EXEC", "LIVE_TESTING", "PRIVATE_DEVICES", "CAPACITY"}
G = lambda s, why: {"state": s, "why": why}


def base(aid="X", program="tm", stage="Adopting"):
    """Normalized facts. None means unknown; nothing is inferred."""
    return {"account_id": aid, "name": None, "origin": "synthetic", "program": program, "stage": stage, "health": {"state": "unknown", "note": ""}, "recovery": {"signal": False, "basis": None, "unresolved": False},
            "restrictions": [], "fresh": True, "steps_done": [],
            "assets": {"manual_cases": None, "drafts": None, "published": None, "suites": None, "drafts_verified_in_repo": True},
            "execution": {"results_available": None, "external_only": None, "tp_started_12w": None, "manual_runs_tp": None, "sched_runs": None, "uploaded_12w": None, "ci_state": "unknown", "cadence": "unknown", "manual_effort": "unknown", "need_evidenced": False, "manual_intent": "unknown", "executions_12w": None},
            "review": {"reviewers_4w": None, "reviewers_12w": None, "trends_viewers_12w": None, "views_merged": True, "gap": "unknown"},
            "failure": {"pattern": None, "criteria": [], "resolved_observed": None},
            "ai": {"state": "unknown", "hist_use": False, "task_value": "unknown"},
            "release": {"scope": "unknown", "need": "unknown", "projects": None}, "requirements": {"links_used": None, "need": "unknown"},
            "integration": {"configured": False, "active": None}, "environment": {"need": "unknown", "testcloud": "unknown"}, "maintenance": {"need": "unknown"},
            "access": {"users": None, "role": None, "auth": None, "effective": None, "never_acted": None, "no_auth_no_action": None, "auth_no_action": None, "close": None, "lapsed": None, "acted_before": None, "single_user_work": None},
            "participation_hint": None, "residual_unreconciled": False}


# ------------------------------------------------------------------ participation lane (P01-P06)
def participation(f):
    a = f["access"]; out = []
    if a["users"] is None: return {"code": None, "state": "unknown", "options": [], "why": "no user-level evidence for this account (retrieved for the 78 participation accounts only)"}
    lic_role = a["users"] - (a["users"] - a["role"] if a["role"] is not None else 0) if a["role"] is not None else None
    no_role = (a["users"] - a["role"]) if a["role"] is not None else None
    lic_role_no_action = (lic_role - a["effective"]) if (lic_role is not None and a["effective"] is not None) else None
    if no_role:
        out.append(("P02", "Verify", "%s of %s licensed users hold no project role: role, authentication and effective access are verified separately" % (no_role, a["users"])))
    if a.get("no_auth_no_action"):
        out.append(("P02", "Verify", "%s users hold licence and role, never authenticated and never acted: effective access stays Unknown (licence plus role is not access)" % a["no_auth_no_action"]))
    if (a["lapsed"] or 0) + (a["acted_before"] or 0) > 0:
        out.append(("P04", "Investigate", "%s users qualified earlier and lapsed, %s acted only before the window: a previously observed workflow lapsed; the workflow itself is not verified" % (a["lapsed"] or 0, a["acted_before"] or 0)))
    if (a.get("auth_no_action") or 0) > 0:
        out.append(("P03", "Develop", "%s users with a role authenticated in 12 weeks and never acted: guide a first useful task for relevant participants" % a["auth_no_action"]))
    if (a["close"] or 0) > 0:
        out.append(("P05", "Develop", "%s users act a little each week (1 to 14 counted actions): develop continuity inside the work they do" % a["close"]))
    if a["single_user_work"] and (a["users"] or 0) >= 2:
        out.append(("P06", "Develop", "one user holds all counted work among %s licensed: relevant work is concentrated" % a["users"]))
    if not out: return {"code": None, "state": "none", "options": [], "why": "no participation opportunity observed"}
    barrier = (a["effective"] or 0) == 0 and (a["acted_before"] or 0) == 0 and (a["lapsed"] or 0) == 0   # access is the intervention only when no user has ever shown effective access; otherwise P02 is a conditional enabler
    order = {"P04": 0 if (a["lapsed"] or 0) > 0 else 3, "P03": 1, "P05": 2, "P06": 3.5, "P02": 4}
    if barrier: order["P02"] = -1
    out.sort(key=lambda x: order[x[0]])
    top = out[0]
    opts = [{"code": c, "state": st_, "why": w, "role": "enabler" if (c == "P02" and not barrier) else "primary candidate"} for c, st_, w in out]
    return {"code": top[0], "state": top[1], "options": opts, "why": top[2], "p02_is_barrier": barrier}


# ------------------------------------------------------------------ opportunity discovery with the six prevention guards
def entry(f, vid):
    """Entry evidence for one variant: met / not_met / unknown, why, and guard (the single-signal pattern that was refused)."""
    e, r, fl, ai, rel = f["execution"], f["review"], f["failure"], f["ai"], f["release"]; A = f["assets"]; pl = f["program"]
    v = VARS[vid]
    if pl not in v["scope"] and not ("tc" in v["scope"] and f["environment"]["testcloud"] == "verified"): return "not_met", "variant does not apply to this package", None
    if vid == "AS01-TM":
        if A["manual_cases"] in (None, 0): return "not_met", "no manual test cases observed", None
        if A["drafts"] and not A["published"]: return "met", "%s drafts and no published cases: review and publish what exists; creating more is not the need" % A["drafts"], None
        return "not_met", "existing manual cases alone do not show an organization need", "existing cases or drafts do not justify creating more cases"
    if vid == "AS02-TM":
        ready = (A["published"] or 0) > 0 or (A["suites"] or 0) > 0
        if not ready and A["published"] is None and (A["manual_cases"] or 0) > 0 and not e["manual_runs_tp"] and e["external_only"]:
            return "unknown", "manual cases exist and every run is outside True Platform: whether the team wants to run them in True Platform, and whether it is entitled, is not verified", "manual testing expansion needs verified intent, not existing manual cases alone"
        if not ready: return "not_met", "no ready manual assets (published cases or suites)", None
        if e["manual_runs_tp"]: return "not_met", "manual runs already started in True Platform", None
        if e["manual_intent"] != "verified": return "unknown", "ready manual assets exist; intent to run manual tests in True Platform is not verified", "manual testing expansion needs verified intent, not existing manual cases alone"
        return "met", "ready manual assets and verified intent to run them", None
    if vid == "AS02-TA":
        if e["ci_state"] == "efficient": return "not_met", "execution is already efficient outside True Platform: scheduling would add nothing", "scheduling is not recommended when the external workflow is efficient"
        if e["ci_state"] == "inefficient" or e["manual_effort"] == "evidenced": return "met", "manual starting or configuration effort is evidenced", None
        if e["sched_runs"] and e["sched_runs"] > 0: return "not_met", "runs already start on a schedule", None
        if e["sched_runs"] == 0 and (e["uploaded_12w"] or 0) > 0:
            return "unknown", "results are uploaded and nothing is scheduled: CI/CD, cadence and manual effort are not observable, so efficiency is a hypothesis", "zero schedules is not inefficiency"
        if e["sched_runs"] == 0: return "not_met", "no schedules and no uploads: zero schedules alone is not a need", "zero schedules is not inefficiency"
        return "not_met", "no evidenced repeatability or efficiency need", None
    if vid in ("AS04-SRR",):
        if not e["results_available"]: return "not_met", "no results available", None
        if r["reviewers_4w"] is None: return "unknown", "review participation is unknown", None
        if r["reviewers_4w"] > 0: return "not_met", "relevant results are already reviewed by participants", "available results alone are not a review gap"
        if (r["reviewers_12w"] or 0) > 0: return "met", "review was observed earlier and is absent in 4 weeks (lapsed review)", None
        return "unknown", "results are available and nobody has reviewed them: whether review is relevant to this team is a hypothesis", "available results alone are not a review need"
    if vid == "AS04-QTA":
        if not (r["reviewers_4w"] and r["reviewers_12w"]): return "not_met", "review is not established", None
        return "not_met", "review is established; a trend question is not evidenced (merged views prove family-level use only)", "reporting is not recommended from available results or merged views alone"
    if vid == "AS04-EV": return "not_met", "no execution monitoring need evidenced", None
    if vid == "AS05":
        if fl["criteria"] or fl["pattern"] in ("repeating, no pass after fail observed",):
            return "unknown", "failure pattern observed (%s): investigate before any recommendation; no universal threshold" % (", ".join(fl["criteria"]) or fl["pattern"]), "failure rate alone never selects a failure investigation recommendation"
        return "not_met", "no repeated-failure evidence", None
    if vid == "AS06":
        if f["requirements"]["links_used"]: return "met", "requirement links in use", None
        if f["integration"]["configured"] and not f["integration"]["active"]: return "not_met", "an integration is configured; use is not observable and configuration is not usage", "configured integration is not active usage"
        return "not_met", "no requirement workflow evidenced", None
    if vid == "AS07":
        if rel["need"] != "evidenced": return "not_met", "no release assessment need evidenced", None
        return "met", "release assessment need evidenced for a scoped release", None
    if vid in ("AS08-PLAN", "AS08-RUN"):
        if ai["task_value"] != "evidenced":
            return "not_met", "no task-specific AI value evidenced", ("historical AI use is not a current need or entitlement" if ai["hist_use"] else None)
        return "met", "a concrete task benefits from AI", None
    if vid == "AS09": return ("not_met", "no established AI workflow with a consistency need", None)
    if vid.startswith("AS10"):
        if f["environment"]["need"] == "evidenced": return "met", "a specific environment need is evidenced", None
        return "not_met", "no specific environment or capacity need evidenced", None
    if vid == "AS03-TM": return "not_met", "no maintenance need evidenced (limited evidence B10)", None
    if vid == "AS01-TA": return "not_met", "no organization opportunity evidenced", None
    return "not_met", "no entry evidence", None


def step_state(f, vid):
    """completed / not_started / unknown per step from f['steps_done'] (verified completion only). The entry step is the first core or eligible step that is not completed."""
    done = set(f["steps_done"]); return {s["id"]: ("completed" if (vid, s["id"]) in done else "not_started") for s in VARS[vid]["steps"]}


def entry_step(f, vid):
    sts = step_state(f, vid); skipped = []
    for s in VARS[vid]["steps"]:
        if sts[s["id"]] == "completed": skipped.append(s["id"]); continue
        # dependent verification step for access/AI readiness is the entry itself when the state is unknown
        if s["role"] == "conditional" and s["id"] != "V1": continue
        if vid == "AS01-TM" and s["id"] == "V1" and not f["assets"]["drafts"]: continue   # no drafts: nothing to review or publish
        if s["id"] == "V1" and s["primary"] == "ACCOUNT_AI_SETTINGS" and f["ai"]["state"] == "verified": skipped.append(s["id"]); continue
        if vid == "AS04-SRR" and s["id"] == "V1" and f["access"]["effective"]: skipped.append(s["id"]); continue
        return s["id"], skipped
    return None, skipped


def gates(f, vid, step_id, ent, why_e):
    v = VARS[vid]; s = next(x for x in v["steps"] if x["id"] == step_id); reg = STEP_REG[(vid, step_id)]; caps = [s["primary"]] + s["supporting"]; caps = [c for c in caps if c]; g = {}
    g["product_applicability"] = G("Pass", "applies to this package") if f["program"] in v["scope"] or "tc" in v["scope"] else G("Fail", "package not in scope")
    g["customer_relevance"] = G("Pass", why_e) if ent == "met" else G("Unknown", why_e)
    g["availability"] = (G("Pass", reg["status"]) if reg["status"].startswith("mapped") else G("N/A", "verification or behaviour step") if "verification or behaviour" in reg["status"] else G("Unknown", reg["status"]))
    ent_state, ent_why = "Pass", "documented in the core True Platform package"
    if any(c in AI_CAPS for c in caps): ent_state, ent_why = ({"verified": ("Pass", "AI setting verified on"), "denied": ("Fail", "AI setting verified off")}.get(f["ai"]["state"], ("Unknown", "AI setting is only on the admin page: unknown blocks AI steps only")))
    if any(c in TC_CAPS for c in caps): ent_state, ent_why = ({"verified": ("Pass", "TestCloud type verified"), "denied": ("Fail", "TestCloud type verified absent")}.get(f["environment"]["testcloud"], ("Unknown", "TestCloud type not verified on the admin page")))
    if "RELEASE_HEALTH_MULTI" in caps and f["release"]["scope"] != "verified": ent_state, ent_why = "Unknown", "multi-project release scope is not verified (project count is not a shared release)"
    g["account_entitlement"] = G(ent_state, ent_why)
    a = f["access"]
    g["user_entitlement_permission"] = G("Pass", "target participants show effective access") if (a["effective"] or 0) > 0 else G("Unknown", "licence plus role is not effective access; target participants are not established")
    tech = "Pass"; tw = "prerequisites not evidenced as missing"
    if "SCHED" in caps or "ORCH" in caps: tech, tw = "Unknown", "a repository in True Platform and somewhere to run are not verified"
    if "UPDATE_EXEC" in caps and not f["execution"]["manual_runs_tp"]: tech, tw = "Unknown", "an active manual run is the verified prerequisite"
    g["technical_readiness"] = G(tech, tw)
    integ = "Pass"; iw = "evidence fresh and reconciled"
    if not f["fresh"]: integ, iw = "Unknown", "evidence is older than the freshness limit"
    elif f["residual_unreconciled"]: integ, iw = "Unknown", "scan counts differ from user-level counts for this account (B8)"
    elif vid.startswith("AS04") and (f["execution"]["uploaded_12w"] or 0) > 0 and (f["execution"]["executions_12w"] or 0) > 0 and f["execution"]["tp_started_12w"] == 0:
        integ, iw = "Unknown", "results reach True Platform only by upload while executions are reported elsewhere: uploads and executions are different grains and are not reconciled (external execution is not an upload)"
    elif f["assets"].get("drafts") and not f["assets"]["drafts_verified_in_repo"]: integ, iw = "Unknown", "draft counts are reported in the v3 review but the raw retrieval is not stored: re-verify before release"
    g["evidence_integrity"] = G(integ, iw)
    g["restrictions"] = G("Fail", "; ".join(f["restrictions"])) if f["restrictions"] else G("Pass", "no case, reply, suppression or plan hold")
    return g


def classify_candidate(g):
    """excluded: a gate failed. investigate: the opportunity itself is a hypothesis (customer relevance Unknown). verify: relevance is evidenced and another selection gate is Unknown. eligible: every selection gate passed."""
    if g["product_applicability"]["state"] == "Fail" or g["account_entitlement"]["state"] == "Fail": return "excluded"
    if g["customer_relevance"]["state"] == "Unknown": return "investigate"
    if all(g[x]["state"] in ("Pass", "N/A") for x in SELECTION_GATES): return "eligible"
    return "verify"


def decide(f):
    """Pure decision. Returns the unified record. No score, no send."""
    rec = {"account_id": f["account_id"], "name": f.get("name"), "origin": f["origin"], "program": f["program"], "lifecycle_stage": f["stage"], "health": f["health"], "recovery_signal": dict(f["recovery"])}
    part = participation(f); rec["participation"] = part
    cands = []; guards = []; opps = []
    for vid, v in VARS.items():
        ent, why, guard = entry(f, vid)
        if guard: guards.append({"variant": vid, "pattern": guard, "outcome": "opportunity refused: " + why})
        if ent == "not_met": continue
        stp, skipped = entry_step(f, vid)
        if stp is None: cands.append({"variant": vid, "status": "complete", "entry_step": None, "skipped": skipped, "gates": {}, "reasons": ["every core step has completion evidence"]}); continue
        g = gates(f, vid, stp, ent, why); st = classify_candidate(g)
        open_ = [k for k in RELEASE_GATES if g[k]["state"] not in ("Pass", "N/A")] + [k for k in ("evidence_integrity",) if g[k]["state"] == "Unknown"]
        cands.append({"variant": vid, "name": v["name"], "strategy": v["strategy"], "status": st, "entry": ent, "entry_step": stp, "skipped": skipped, "gates": g, "open_verifications": open_,
                      "reasons": [why] + [("%s Unknown: %s" % (k, g[k]["why"])) for k in SELECTION_GATES if g[k]["state"] == "Unknown"]})
        opps.append({"variant": vid, "entry": ent, "why": why})
    rec["opportunities"] = opps; rec["guards_applied"] = guards; rec["candidates"] = cands
    eligible = [c for c in cands if c["status"] == "eligible"]; verify = [c for c in cands if c["status"] == "verify"]; hyp = [c for c in cands if c["status"] == "investigate"]
    hold = bool(f["restrictions"])
    # objective: one primary; recovery first when an unresolved signal exists, else participation, else capability
    rs = f["recovery"]["signal"] and f["recovery"]["unresolved"]
    lapse_sel = bool(eligible) and "lapsed review" in eligible[0]["reasons"][0]
    if f["stage"] == "Operating":
        obj = "recover" if (rs or lapse_sel) else ("deepen" if any(c["variant"] == "AS04-QTA" and c["status"] in ("eligible", "investigate") for c in cands) else "optimize" if any(c["variant"] == "AS02-TA" for c in cands) else "expand" if any(c["variant"] == "AS02-TM" for c in cands) else "sustain")
    else:
        obj = "recover" if (rs or lapse_sel or part.get("code") == "P04") else ("advance" if f["health"]["state"] == "meets_threshold" else "establish_develop")
    # decision
    reason = None
    if hold:
        dec, reason = "Hold", "restriction: " + "; ".join(f["restrictions"])
    elif eligible:
        dec = "Develop"; c = eligible[0]; reason = "%s passed every selection gate%s" % (c["variant"], ("; open verifications before release: " + ", ".join(c["open_verifications"])) if c["open_verifications"] else "")
    elif verify:
        dec = "Verify"; reason = "; ".join("%s: %s" % (c["variant"], c["reasons"][-1]) for c in verify[:2])
    elif part["state"] == "Verify":
        dec = "Verify"; reason = "participation: " + part["why"]
    elif part["state"] == "Investigate" or rs:
        dec = "Investigate"; reason = ("recovery signal unresolved: " + (f["recovery"]["basis"] or "")) if rs else part["why"]
    elif part["state"] == "Develop":
        dec = "Develop"; reason = "participation: " + part["why"]
        enab = [o for o in part["options"] if o["role"] == "enabler"]
        if enab: reason += "; conditional on the access enabler: " + enab[0]["why"]
    elif hyp:
        dec = "Investigate"; reason = "hypothesis without discriminating evidence: " + "; ".join("%s: %s" % (c["variant"], c["reasons"][0]) for c in hyp[:2])[:300]
    else:
        dec = "Monitor"; reason = "no actionable opportunity and no unresolved recovery signal: no proactive message"
    if rs and dec in ("Monitor", "Develop") and not eligible:
        dec = "Investigate"; reason = "recovery signal unresolved and kept apart from the capability assessment: " + (f["recovery"]["basis"] or "")
    # a recovery signal is never dropped by a Monitor on capability
    if rs and dec == "Monitor": dec = "Investigate"
    rec["decision"] = dec; rec["decision_reason"] = reason; rec["objective"] = obj
    sel = None
    if dec == "Develop" and eligible:
        c = eligible[0]; v = VARS[c["variant"]]; s = next(x for x in v["steps"] if x["id"] == c["entry_step"])
        sel = {"variant": c["variant"], "entry_step": c["entry_step"], "step_objective": s["objective"], "primary": s["primary"], "supporting": s["supporting"], "skipped": c["skipped"], "conditional": bool(c["open_verifications"]), "open_verifications": c["open_verifications"]}
    rec["selected"] = sel
    rec["participation_selected"] = {"code": part["code"], "state": part["state"], "conditional_on": [o["why"] for o in part["options"] if o["role"] == "enabler"]} if (part["code"] and part["state"] in ("Develop", "Investigate", "Verify") and (not sel or dec == "Develop")) else None
    rec["backlog"] = [{"variant": c["variant"], "status": c["status"], "why": c["reasons"][0]} for c in cands if (not sel or c["variant"] != sel["variant"]) and c["status"] in ("eligible", "verify", "investigate")]
    rec["release_eligibility"] = {"eligible": False, "reasons": ["shadow mode: no production authorization record", "Release Agent guards evaluate only at release time"] + (["restriction: " + "; ".join(f["restrictions"])] if hold else []), "conditional_develop_is_not_send_eligibility": bool(sel and sel["conditional"])}
    rec["limits"] = {"adopting": "28 days from the confirmed first send, max four proactive, rolling seven days, max three consecutive follow-ups, no automatic reopen (read from ops_guards)",
                     "operating": "proposed, not approved: 42 days, max four proactive, max two consecutive follow-ups, rolling seven days, 30-day cooldown"}[f["stage"].lower() if f["stage"].lower() in ("adopting", "operating") else "adopting"]
    return rec
