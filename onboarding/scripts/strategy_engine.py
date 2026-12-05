#!/usr/bin/env python3
"""Customer Understanding and Strategy Engine (Adoption & Operating Playbook v1.0, Linh 4 Dec 2026). SHADOW ONLY: it reads existing outputs, decides, and persists records; it never sends.
Reuses: adopting_advisor (prerequisite evaluation, participation assessment, flags), the shared ledger (ops_ledger), the guards and flow (ops_guards, ops_flow, ops_engine) and the catalog/knowledge files.
Everything below is deterministic and replayable: pure functions of the same inputs. No LLM is used here (only the Content slots may use one at runtime, and they do not in shadow).
Layers: profile() -> need() -> candidates() -> select() -> decide(); progression() in strategy_flow.py handles the journey over time."""
import hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adopting_advisor as A
ROOT = A.ROOT; J = A.J
_C = {}
def ctx():
    if _C: return _C
    cat, knw = J("adopting", "feature_catalog.json"), J("adopting", "feature_knowledge.json")["features"]
    val = J("out", "latest", "strategy_validation.json")
    scan = J("out", "latest", "scan_adopting.json"); adv = J("out", "latest", "adopting_advice.json")
    _C.update(cat=cat, kn=knw, val=val, feat={f["key"]: f for f in val["features"]}, caps=J("programs", "capability_map.json")["capabilities"], bl=J("programs", "bundle_library.json"), strat=J("programs", "strategy_library.json")["strategies"],
              cfg=J("programs", "strategy_config.json"), scan=scan["accounts"], scan_meta=scan["_meta"], adv={r["account_id"]: r for r in adv["records"]}, sc=J("out", "latest", "step_check.json"), wk=J("out", "latest", "scan_weeks.json"),
              op=J("out", "latest", "scan_operating.json"), acc=J("data", "accounts.json"), oa=J("programs", "operating_actions.json"), versions=val["_meta"]["versions"])
    _C["catkey"] = {p + "|" + r["name"]: r for p in ("ta", "tm", "st", "tc") for r in cat[p]}
    _C["used_by"] = {k: True for e in _C["scan"].values() for k, v in (e.get("feat_sig") or {}).items() if v == "used"}
    _C["rid"] = {f["key"]: f["id"] for f in val["features"]}
    import glob
    rp = {}
    for pth in sorted(glob.glob(os.path.join(ROOT, "data", "recipients", "recipient_plan*_20*.json"))):
        rp.update((json.load(open(pth)).get("accounts") or {}))
    _C["rp"] = rp; _C["si"] = J("out", "latest", "support_issues.json").get("accounts") or {}
    return _C

CLASS = ["Observed Fact", "Confirmed Need", "Supported Inference", "Hypothesis", "Unknown"]
def _eid(aid, n): return "E:%s:%02d" % (aid, n)
def program_of(aid):
    a = ctx()["acc"].get(aid) or {}; p = a.get("program")
    return {"true_automation": "ta", "true_manual": "tm", "studio_kre": "st"}.get(p)

# ---------------------------------------------------------------- Customer Understanding Profile
def profile(aid):
    """Account x purchased capability profile. Every material observation has source, scope, window, watermark and an evidence id, and one of five classes. Nothing is inferred from co-occurrence."""
    C = ctx(); acc = C["acc"].get(aid) or {}; e = C["scan"].get(aid); sc = C["sc"].get(aid) or {}; wk = (C["wk"]["accounts"].get(aid) or []); meta = C["scan_meta"]
    wm = meta["date"]; obs = []; n = [0]
    def O(claim, klass, source, scope, window, value=None):
        n[0] += 1; obs.append({"id": _eid(aid, n[0]), "claim": claim, "class": klass, "source": source, "scope": scope, "window": window, "watermark": wm, "value": value}); return obs[-1]["id"]
    pl = program_of(aid); stage = acc.get("stage")
    O("Program %s from the subscription (never from usage)" % {"ta": "True Automation", "tm": "True Manual", "st": "Studio + Runtime Engine"}.get(pl, "unknown"), "Observed Fact" if pl else "Unknown", "data/accounts.json program rule (definitions/program.md)", "account", "2026-12-03", pl)
    O("Lifecycle stage in the warehouse: %s" % stage, "Observed Fact" if stage else "Unknown", "gold_obj.fct_account_usage_by_timeview (via accounts.json)", "account", "week 20261123", stage)
    owns = acc.get("owns") or {}
    for k, lab in (("studio", "Katalon Studio"), ("runtime_engine", "Runtime Engine")):
        o = (owns.get(k) or {}).get("owned"); O("%s ownership in dim_license_source: %s" % (lab, o), "Observed Fact" if o in (True, False) else "Unknown", "gold_obj.dim_license_source", "account", "2026-12-03", o)
    tc = (owns.get("testcloud") or {}).get("owned"); O("TestCloud ownership in the warehouse: %s (the warehouse can miss add-ons; the admin page decides)" % tc, "Observed Fact" if tc is True else "Unknown", "gold_obj.dim_license_source", "account", "2026-12-03", tc)
    O("AI setting of the organization is not recorded in any authorized source", "Unknown", "admin page only", "account", "n/a")
    us = sc.get("users") or {}; lic, pur = sc.get("licensed"), sc.get("purchased")
    O("Licences purchased %s, assigned %s" % (pur, lic), "Observed Fact" if pur is not None else "Unknown", "step_check (dim_license_source, dim_license_allocation)", "account", "2026-12-03", {"purchased": pur, "licensed": lic})
    if e:
        usr = e.get("us") or [None] * 5
        O("Licensed users %s; best weekly WATU in 4 weeks %s; at the weekly mark %s; close %s; with no counted action %s" % tuple(usr), "Observed Fact", "scan_adopting us", "users", "weeks 20261102-20261123", usr)
        rm = e.get("rm") or {}
        O("Runs in the last 12 weeks: manual %s, automated %s, uploaded %s" % (rm.get("m"), rm.get("a"), rm.get("up")), "Observed Fact", "scan_adopting rm (stg_testops__execution, fct_execution)", "account", "weeks 20260907-20261123", rm)
        O("Counted actions (users) by activity [ai, suite, create, edit, run, report, dash]: %s" % (e.get("a"),), "Observed Fact", "scan_adopting a (fct_trueplatform_user_active_action)", "users", "20261102-20261129", e.get("a"))
    elif wk:
        last = wk[-1]; O("Latest week: WATU %s, health %s, colour %s, stage %s, purchased %s" % (last[1], last[2], last[4], last[5], last[7]), "Observed Fact", "scan_weeks (fct_account_usage_by_timeview)", "account", "week %s" % last[0], last)
        O("Executions in the last 28 days: %s; last run %s" % (acc.get("runs_28d"), acc.get("last_run_date")), "Observed Fact", "accounts.json (fct_execution)", "account", "28 days to 2026-12-03", acc.get("runs_28d"))
    # workflow evidence
    wf = workflows(aid, e, sc, acc, obs, O)
    O("No customer-stated need is available: replies and cases are not wired into this scan", "Unknown", "none", "account", "n/a")
    unknown = ["Connected workflows (Jira, ADO, Git, CI) outside True Platform are not observable; absence is never concluded", "Release rhythm and requirement process are not observable",
               "AI permission lives only on the admin page", "Feature-level completion is unknown for any feature without a signal pulled (see per-step evidence)"]
    rm = (e or {}).get("rm") or {}; a_ = (e or {}).get("a") or []
    rep_users = (a_[5] if len(a_) > 5 else 0) or 0; dash_users = (a_[6] if len(a_) > 6 else 0) or 0
    kinds = [k for k, v in (("manual", rm.get("m")), ("automated", rm.get("a")), ("uploaded", rm.get("up"))) if v]
    W = ctx().get("wording") or ctx().setdefault("wording", J("programs", "customer_wording.json")["features"])
    shared = {"Analytics & Trends": W.get("tm|Core Dashboards for manual status (Live Monitor, Analytics & Trends)"), "Test Results Analysis report": W.get("tm|Deep Reports & sharing for manual coverage")}
    caps = {n: {"availability": "documented (Katalon docs %s)" % ((w.get("validation") or {}).get("last_updated")), "execution_type_neutral": True, "entitlement": "documented without plan restriction; account admin page not read", "ready": bool(w.get("ready")), "docs": (w.get("validation") or {}).get("docs")} for n, w in shared.items()}
    use = ("%s users viewed reports and %s viewed dashboards in the account (scan_adopting)" % (rep_users, dash_users)) if (rep_users or dash_users) else "no report or dashboard use observed"
    sr = {"state": "documented" if all(c["ready"] for c in caps.values()) else "unknown", "evidence": "each shared capability validated independently against the Katalon docs; entitlement is not inferred from usage", "capabilities": caps, "historical_use_observed": use, "use_is_entitlement_evidence": False}
    O("Shared reporting (Analytics & Trends, Test Results Analysis): %s; historical use is a separate observation: %s" % (sr["state"], use), "Observed Fact" if sr["state"] == "documented" else "Unknown", "Katalon docs 2026-12-05 (programs/customer_wording.json) + scan_adopting a[5..6]", "account", "docs Nov 2026; use 20261102-20261129", sr["state"])
    product_line = {"purchased_product": {"program": pl, "sku": (acc.get("sku") or (C["sc"].get(aid) or {}).get("sku")), "source": "subscription via accounts.json"}, "observed": {"result_types": kinds, "manual_runs": rm.get("m"), "automated_runs": rm.get("a"), "uploaded_results": rm.get("up"), "source": "scan_adopting rm"},
                    "entitlement": {"account_level": "unknown: admin page not read", "user_level": "unknown: checked per recipient by the Recipient Agent"}, "shared_reporting": sr,
                    "rule": "The purchased product is never reclassified from observed result types; unknown entitlement stays unknown"}
    return {"account_id": aid, "program": pl, "stage": stage, "product_line": product_line, "observations": obs, "workflows": wf, "unknown": unknown, "confirmed_needs": [], "watermark": wm,
            "people": {"licensed": lic, "purchased": pur, "users": (e or {}).get("us"), "participation": (C["adv"].get(aid) or {}).get("participation")}}

WF = {"execution": "Test execution", "authoring": "Test authoring", "review": "Results review", "ai": "AI-assisted work", "coverage": "Coverage and traceability", "release": "Release review", "failure": "Failure investigation", "environment": "Execution environments"}
def workflows(aid, e, sc, acc, obs, O):
    """Per-workflow maturity W0-W4. W1 established = evidence of the work; W2 repeated = evidence in two or more different weeks (proposed minimal reading, configurable); W3 integrated needs verified connected-workflow evidence and W4 needs outcome evidence: neither is observable, so they are never assigned."""
    C = ctx(); minw = C["cfg"]["maturity"]["repeated_min_weeks"]; fs = (e or {}).get("feat_sig") or {}
    a = (e or {}).get("a") or [0] * 7; rm = (e or {}).get("rm") or {}; t = (e or {}).get("t") or []
    weeks_active = sum(1 for x in t if x and x > 0)
    def used(cap, pl=None):
        return any(fs.get(k) == "used" for k in capkeys(cap, pl))
    def known_unused(cap, pl=None):
        ks = capkeys(cap, pl); return bool(ks) and all(fs.get(k) == "not used" for k in ks)
    ev = {}
    ev["execution"] = ("W1" if (rm.get("a", 0) + rm.get("m", 0) + rm.get("up", 0)) > 0 else ("W0" if e else "W0"), "runs in 12 weeks: manual %s automated %s uploaded %s" % (rm.get("m"), rm.get("a"), rm.get("up"))) if e else ("W0", "no run data for this account in the scan")
    ev["authoring"] = ("W1" if (a[1] + a[2] + a[3]) > 0 else "W0", "users with create or edit actions: %s" % (a[1] + a[2] + a[3])) if e else ("W0", "no scan data")
    ev["review"] = ("W1" if (a[5] + a[6]) > 0 else "W0", "users viewing reports or dashboards: %s" % (a[5] + a[6])) if e else ("W0", "no scan data")
    ev["ai"] = ("W1" if a[0] > 0 else "W0", "users messaging Katalon AI: %s" % a[0]) if e else ("W0", "no scan data")
    ev["coverage"] = ("W1" if (used("REQ_LINKS") or used("TRACE")) else "W0", "catalog signal for requirement links or traceability")
    ev["release"] = ("W1" if (used("RELEASE_READINESS") or used("RELEASE_HEALTH_MULTI")) else "W0", "catalog signal for release health or readiness")
    ev["failure"] = ("W1" if (used("JIRA_ADO") or used("TRIAGE_AGENTS")) else "W0", "catalog signal for defect link or triage agents")
    ev["environment"] = ("W1" if (rm.get("tc", 0) > 0 or used("TC_BROWSER") or used("LIVE_TESTING")) else "W0", "TestCloud runs %s" % rm.get("tc"))
    # Authorized evidence already pulled for every account in step_check (Adopting and Operating): observed work, never need. Step meaning is in step_check _meta.
    sst = (sc or {}).get("steps") or {}
    STEP_EV = {"execution": (("e", "Studio or Runtime Engine runs"), ("f", "results uploaded to True Platform"), ("o", "runs started in True Platform"), ("p", "scheduled runs"), ("t", "manual runs in True Platform")),
               "authoring": (("q", "test cases created in True Platform"), ("n", "test suites created in 28 days")), "review": (("i", "Trends views"), ("j", "Release health views"), ("k", "Live monitor views")),
               "ai": (("h", "Katalon AI test analysis"),), "environment": (("m", "Local Agent or TestCloud agent activity"), ("o", "runs on cloud environments")), "release": (("j", "Release health views"),),
               "failure": (("h", "Katalon AI test analysis"),)}
    for k, pairs in STEP_EV.items():
        hit = [(i, lab) for i, lab in pairs if (sst.get(i) or {}).get("status") == "done"]
        if hit and ev[k][0] == "W0": ev[k] = ("W1", "step_check: %s (observed in the step window)" % ", ".join("%s %s" % (i, lab) for i, lab in hit))
        elif hit: ev[k] = (ev[k][0], ev[k][1] + "; step_check also shows %s" % ", ".join(lab for _, lab in hit))
    out = {}
    for k, (lvl, why) in ev.items():
        # repeated: only the weekly series of counted actions is available, and it is not workflow-specific, so W2 is assigned only to execution/authoring/review when the account shows counted actions in >= minw weeks AND the workflow itself is W1
        if lvl == "W1" and k in ("execution", "authoring", "review") and weeks_active >= minw: lvl = "W2"; why += "; counted actions in %d of 12 weeks (series is account-wide, not workflow-specific: proposed reading)" % weeks_active
        known = lvl != "W0" or (k in ("coverage", "release", "failure") and False)
        cls = "Observed Fact" if lvl != "W0" else "Unknown"
        eid = O("Workflow '%s': %s" % (WF[k], lvl if lvl != "W0" else "W0 unknown (no evidence either way)"), cls, "scan_adopting / catalog signal", "account", "12 weeks", why)
        out[k] = {"maturity": lvl, "evidence": why, "evidence_id": eid, "class": cls}
    return out

def capkeys(cap, pl=None):
    C = ctx(); c = C["caps"][cap]; res = []
    for p in ([pl] if pl else ("ta", "tm", "tc")):
        for rid in c.get(p, []):
            k = next((k for k, v in C["rid"].items() if v == rid), None)
            if k: res.append(k)
    return res

# ---------------------------------------------------------------- step evidence
def cap_state(aid, cap, pl):
    """used / not_used / unknown / not_applicable / unmapped for one capability on one product line. Used = the catalog signal says used OR the step_check use-step is done. Not used only when a signal was pulled and is empty."""
    C = ctx(); keys = capkeys(cap, pl)
    if not keys: return "unmapped", []
    e = C["scan"].get(aid) or {}; fs = e.get("feat_sig") or {}; sc = (C["sc"].get(aid) or {}).get("steps") or {}; res = []; ev = []
    for k in keys:
        s = fs.get(k); us = (C["kn"].get(k) or {}).get("use_step"); st = A.step(C["sc"].get(aid), us) if (us and C["sc"].get(aid)) else None
        if s == "used" or st == "done": res.append("used"); ev.append("%s: %s" % (C["rid"][k], "catalog signal used" if s == "used" else "step %s done" % us))
        elif s == "not owned": res.append("not_applicable"); ev.append("%s: not part of the package" % C["rid"][k])
        elif s == "not used" or st == "missing": res.append("not_used"); ev.append("%s: signal pulled, empty" % C["rid"][k])
        else: res.append("unknown"); ev.append("%s: no completion signal" % C["rid"][k])
    if "used" in res: return "used", ev
    if all(r == "not_applicable" for r in res): return "not_applicable", ev
    if all(r in ("not_used", "not_applicable") for r in res): return "not_used", ev
    return "unknown", ev

def step_state(aid, strat, step, pl):
    """completed / partial / not_started / unknown / blocked for one strategy step. op any: one used capability completes it. op all: every capability must be used."""
    C = ctx(); stp = C["strat"][strat]["steps"][step]; caps = stp["caps"].get(pl)
    if caps is None: return "not_defined", ["the Playbook defines no %s route for this step" % pl.upper()]
    sts = []; ev = []
    for c in caps:
        s, e = cap_state(aid, c, pl); sts.append(s); ev += e
        if s == "unmapped": ev.append("capability '%s' has no catalog entry" % C["caps"][c]["label"])
    live = [s for s in sts if s not in ("not_applicable",)]
    if not live: return "blocked", ev + ["no capability of this step belongs to the account's package"]
    if stp["op"] == "any":
        if "used" in live: return "completed", ev
        if all(s == "unmapped" for s in live): return "blocked", ev
        if any(s == "unknown" for s in live): return "unknown", ev
        return "not_started", ev
    if all(s == "used" for s in live): return "completed", ev
    if "unmapped" in live: return "blocked", ev
    if "used" in live: return "partial", ev
    if any(s == "unknown" for s in live): return "unknown", ev
    return "not_started", ev

# ---------------------------------------------------------------- gates
def restrictions(aid):
    """Communication guards already computed elsewhere and read here, never relaxed: email holds, recipient-plan hold reasons, open support issue gate, support-issue blocks. Any hit means hold and verify before a recommendation is ready."""
    C = ctx(); out = []
    if aid in (J("data", "email_holds.json").get("holds") or {}): out.append("email hold")
    rp = C.get("rp", {}).get(aid) or {}
    out += ["recipient plan hold: %s" % h for h in (rp.get("hold_reasons") or [])]
    if (rp.get("gates") or {}).get("open_support_issue"): out.append("open support issue (recipient plan gate)")
    si = C.get("si", {}).get(aid) or {}
    if si and (si.get("may_block_auto") or si.get("may_block_before_cap") or si.get("may_block_issue")): out.append("support issue may block outreach: %s" % (si.get("topic") or "see support_issues.json"))
    return out

def facts_of(aid, e):
    f = A.flags(e) if e else {"results_in_tp": False}
    if not e:
        acc = ctx()["acc"].get(aid) or {}; f = dict(f, results_in_tp=bool((acc.get("runs_28d") or 0) > 0))
    return f
def gate_check(aid, pl, strat, step, caps_keys):
    """Deterministic eligibility gates for the capabilities of the entry step. Returns {gate: pass|unknown|fail} plus reasons. Unknown means Verify; fail means Exclude; neither is overridden by a score."""
    C = ctx(); e = C["scan"].get(aid) or {}; f = facts_of(aid, e); sc = C["sc"].get(aid); g = {}; why = {}; acc = C["acc"].get(aid) or {}
    g["package_applicability"] = "pass" if caps_keys and all(k.startswith(pl + "|") or k.startswith("tc|") for k in caps_keys) else "fail"
    ev = [A.evaluate(k, C["kn"].get(k) or {}, C["catkey"], e, f, sc or {}, C["used_by"]) for k in caps_keys]
    ent = [x for k in caps_keys for x in ((C["kn"].get(k) or {}).get("entitlement") or [])]
    tcown = ((acc.get("owns") or {}).get("testcloud") or {}).get("owned")
    ent_state = "pass"; ent_why = []
    for x in ent:
        if "TestCloud" in x or "Live Testing" in x or "Private Device" in x:
            if tcown is True and "Live Testing" not in x and "Private Device" not in x: continue
            ent_state = "unknown"; ent_why.append(x)
        else: ent_state = "unknown"; ent_why.append(x)
    g["account_entitlement"] = ent_state; why["account_entitlement"] = ent_why
    roles = sorted({r for k in caps_keys for r in ((C["kn"].get(k) or {}).get("roles") or [])})
    g["user_entitlement"] = "pass" if roles and "Account Admin" not in roles else ("unknown" if "Account Admin" in roles else "unknown"); why["user_entitlement"] = ["target role(s): %s; licence of each recipient is checked by the Recipient Agent" % (", ".join(roles) or "unknown")]
    bad_avail = [x for x in ev if any("availability unverified" in r or "not owned" in r for r in x["reasons"])]
    notown = [x for x in ev if any("not owned" in r for r in x["reasons"])]; unver = [x for x in ev if any("availability unverified" in r for r in x["reasons"])]
    g["availability"] = "fail" if notown else ("unknown" if unver else "pass"); why["availability"] = ["not part of the account's package"] if notown else (["no release date and no verified use in any account: availability unverified"] if unver else [])
    unmet = [r for x in ev for r in x["reasons"] if not r.startswith("availability") and "not owned" not in r and "already" not in r]; unk = [r for x in ev for r in x["unknown"] if not r.startswith("entitlement")]
    g["technical_prerequisites"] = "unknown" if (unmet or unk) else "pass"; why["technical_prerequisites"] = sorted(set(unmet)) + ["prerequisite not met or unknown: resolve first, never recommended meanwhile"] * bool(unmet) + unk
    cls = [(C["kn"].get(k) or {}).get("class") for k in caps_keys]
    g["catalog_knowledge"] = "fail" if any(c == "Not applicable to the current Adopting program" for c in cls) else ("unknown" if any(c == "Needs additional product knowledge" for c in cls) else "pass"); why["catalog_knowledge"] = sorted({c for c in cls if c and c != "Recommendation knowledge complete" and c != "Needs entitlement verification"})
    rs = restrictions(aid); g["customer_restrictions"] = "unknown" if rs else "pass"; why["customer_restrictions"] = rs
    link_ok = any(((C["feat"].get(k) or {}).get("documentation")) for k in caps_keys)
    g["customer_facing_link"] = "pass" if link_ok else "unknown"; why["customer_facing_link"] = [] if link_ok else ["no verified documentation link for the entry feature"]
    W = ctx().get("wording") or ctx().setdefault("wording", J("programs", "customer_wording.json")["features"])
    held = [W[k]["hold_reason"] for k in caps_keys if k in W and not W[k].get("ready")]
    g["customer_wording"] = "unknown" if held else "pass"; why["customer_wording"] = sorted(set(held))
    return g, why, ev, roles

def manual_results(aid):
    """True when the account shows manual work in True Platform: manual runs in the scan window or step t (manual runs) done. Uploaded automated results alone are not manual results."""
    C = ctx(); rm = ((C["scan"].get(aid) or {}).get("rm")) or {}; st = ((C["sc"].get(aid) or {}).get("steps") or {}).get("t") or {}
    return (rm.get("m") or 0) > 0 or st.get("status") == "done"

def entry_condition(aid, sid, pl, prof):
    """Workflow relevance per strategy: pass only with an observed anchor workflow; unknown when the condition cannot be observed; never inferred."""
    W = prof["workflows"]; m = lambda k: W[k]["maturity"] != "W0"
    anchors = {"AS01": ("authoring", "existing test assets"), "AS02": ("execution", "runs exist, so scope and recurrence are relevant"), "AS03": (None, "changes or repeated steps are not observable"),
               "AS04": ("review_gap", "results exist"), "AS05": (None, "failure and investigation opportunity: the failure threshold is TODO and no pass/fail column exists"), "AS06": (None, "requirement and coverage need is not observable"),
               "AS07": (None, "a verified release review need is not observable"), "AS08": (None, "relevant task and verified AI permission: AI setting is unknown"), "AS09": (None, "AI usage and standards need: AI setting is unknown"), "AS10": (None, "browser, device or capacity need is not observable")}
    k, why = anchors[sid]
    pf = prof.get("product_line") or {}
    if sid in ("AS02", "AS04") and pl == "tm" and m("execution") and not manual_results(aid):
        # Product-line decision (Linh, 4 Dec 2026): the purchased product stays True Manual; automated uploaded results are an observed result type, never a reclassification. Manual-specific reporting is not recommended.
        # Shared reporting (Analytics & Trends, Test Results/Runs Analysis: one page for manual and automated results in the Katalon docs, verified 4 Dec 2026) is considered only when the account's own users used it (observed entitlement); otherwise entitlement stays unknown.
        sr = pf.get("shared_reporting") or {}
        if sid == "AS04" and sr.get("state") == "documented": return "pass", "True Manual account with automated uploaded results: execution-type-neutral shared reporting (Analytics & Trends, Test Results Analysis) is documented without plan restriction; manual-specific functionality is not recommended; product line stays True Manual (%s)" % W["execution"]["evidence"]
        return "unknown", "True Manual account with automated uploaded results: shared reporting is %s; scheduling and manual-specific reporting are not recommended. Product line stays True Manual (%s)" % (sr.get("state", "unknown"), W["execution"]["evidence"])
    if sid == "AS04": return ("pass", "results exist in True Platform: " + W["execution"]["evidence"]) if m("execution") else ("fail", "no results in True Platform yet")
    if sid == "AS01": return ("pass", "existing assets: " + W["authoring"]["evidence"]) if m("authoring") else ("unknown", "no authoring evidence: assets cannot be confirmed")
    if sid == "AS02": return ("pass", "execution is established: " + W["execution"]["evidence"]) if m("execution") else ("unknown", "no run evidence")
    if sid == "AS10": return ("pass", "TestCloud runs observed") if W["environment"]["maturity"] != "W0" else ("unknown", why)
    if sid == "AS06" and m("coverage"): return "pass", "requirement links in use"
    if sid == "AS07" and m("release"): return "pass", "release review in use"
    if sid == "AS05" and m("failure"): return "pass", "defect workflow in use"
    if sid in ("AS08", "AS09") and m("ai") and False: return "pass", "AI in use"
    return "unknown", why

# ---------------------------------------------------------------- candidates
def candidates(aid, prof, gap_type):
    """One candidate per applicable strategy: its entry step (first step that is not completed), the gates, the per-product capability references and the reason it is eligible, to be verified, or excluded."""
    C = ctx(); pl = prof["program"]; out = []
    for sid, s in C["strat"].items():
        applies = [p for p in s["applies"] if p == pl or p == "tc"]
        cand = {"strategy": sid, "name": s["name"], "status": None, "reasons": [], "steps": {}, "entry_step": None, "product_line": pl}
        if pl not in s["applies"]:
            cand.update(status="excluded", reasons=["the Playbook does not apply %s to %s accounts" % (sid, {"ta": "True Automation", "tm": "True Manual"}.get(pl, pl))]); out.append(cand); continue
        states = {}
        for st in s["steps"]:
            states[st], ev = step_state(aid, sid, st, pl); cand["steps"][st] = {"state": states[st], "evidence": ev}
        cond, cwhy = entry_condition(aid, sid, pl, prof); cand["entry_condition"] = {"state": cond, "why": cwhy}
        entry = None; blocked_by = None
        for st in s["steps"]:
            if states[st] in ("completed", "not_defined"): continue
            entry = st; break
        cand["entry_step"] = entry
        if entry is None: cand.update(status="complete", reasons=["every step of the strategy has completion evidence"]); out.append(cand); continue
        es = states[entry]
        step = s["steps"][entry]; keys = [k for c in step["caps"].get(pl, []) for k in capkeys(c, pl)]
        cand["capability_refs"] = [C["rid"][k] for k in keys]
        g, why, ev, roles = gate_check(aid, pl, sid, entry, keys) if keys else ({"package_applicability": "unknown"}, {"package_applicability": ["no catalog entry for the entry step in this package: cannot be evidenced"]}, [], [])
        cand["gates"] = g; cand["gate_reasons"] = why; cand["roles"] = roles
        fails = [k for k, v in g.items() if v == "fail"]; unk = [k for k, v in g.items() if v == "unknown"]
        if fails: cand.update(status="excluded", reasons=["gate failed: %s (%s)" % (x, "; ".join(why.get(x) or []) or "no detail") for x in fails])
        elif cond == "fail": cand.update(status="excluded", reasons=["entry condition not met: " + cwhy])
        else:
            rs = []
            if es == "unknown": rs.append("completion of %s is unknown: no signal was pulled for it" % entry)
            if es == "blocked": rs.append("step %s cannot be evidenced: %s" % (entry, "; ".join(cand["steps"][entry]["evidence"])[:200]))
            if cond == "unknown": rs.append("entry condition unknown: " + cwhy)
            rs += ["gate unknown: %s (%s)" % (x, "; ".join(why.get(x) or [])[:160]) for x in unk]
            if rs: cand.update(status="verify", reasons=rs)
            else: cand.update(status="eligible", reasons=["all gates pass; entry step %s is %s" % (entry, es)])
        bid = (step.get("bundle") or {}).get(pl)
        cand["bundle"] = bid; cand["expected_behavior"] = step["expected_behavior"]; cand["rationale"] = step["rationale"]
        out.append(cand)
    return out

# ---------------------------------------------------------------- ranking (experimental, shadow)
def score(aid, cand, prof, gap_type):
    """Experimental weighted score, 0-100, only when every dimension has evidence. Never overrides a gate. Weights come from programs/strategy_config.json (approved: false)."""
    C = ctx(); w = C["cfg"]["ranking"]["weights"]; g = cand["gates"]; W = prof["workflows"]
    anchor = {"AS01": "authoring", "AS02": "execution", "AS04": "review", "AS10": "environment"}.get(cand["strategy"])
    prev_done = any(v["state"] == "completed" for v in cand["steps"].values())
    ev_pts = (2 if prev_done else 0) + (1 if g.get("technical_prerequisites") == "pass" else 0) + (1 if g.get("package_applicability") == "pass" else 0) + (1 if cand["entry_condition"]["state"] == "pass" else 0)
    wr = 4 if prev_done else (3 if anchor and W.get(anchor, {}).get("maturity") in ("W1", "W2") else (1 if cand["entry_condition"]["state"] == "pass" else 0))
    feas = round(5 * sum(1 for v in g.values() if v == "pass") / max(1, len(g)), 1)
    keys = [k for r in cand.get("capability_refs", []) for k, v in C["rid"].items() if v == r]
    improves = {(C["kn"].get(k) or {}).get("improves") for k in keys}
    e = C["scan"].get(aid) or {}; f = facts_of(aid, e)
    infer = any(i and ((i == "reviews" and f.get("results_in_tp") and not f.get("reviews")) or (i == "uploads" and not f.get("results_in_tp")) or (i == "authoring" and not f.get("authoring"))) for i in improves)
    cv = 3 if infer else None
    counted = any(((C["catkey"].get(k) or {}).get("counted_for_operating")) == "Yes" for k in keys)
    lc = (4 if counted else 2) if keys else None
    dims = {"customer_value": cv, "evidence": min(5, ev_pts), "workflow_relevance": wr, "feasibility": feas, "lifecycle_contribution": lc}
    if any(v is None for v in dims.values()): return {"scorable": False, "dimensions": dims, "total": None, "why": "customer value has no supported inference or confirmed need: not scorable"}
    return {"scorable": True, "dimensions": dims, "total": round(sum(dims[k] * w[k] for k in w) * 20, 1), "why": "weights experimental (approved: false)"}

def select(aid, cands, prof, gap_type):
    """Selection among candidates that passed every gate. One eligible: selected. Several: compare scores only when all are scorable; within the near-tie band or when not scorable the outcome is Investigate, never a forced winner."""
    C = ctx(); el = [c for c in cands if c["status"] == "eligible"]; near = C["cfg"]["ranking"]["near_tie_points"]
    for c in el: c["score"] = score(aid, c, prof, gap_type)
    if not el:
        ver = [c for c in cands if c["status"] == "verify"]
        return {"outcome": "Verify" if ver else "No Recommendation", "selected": None, "why": "no candidate passed every gate" + ("; %d need evidence first" % len(ver) if ver else "")}
    if len(el) == 1: return {"outcome": "Recommend", "selected": el[0]["strategy"], "why": "the only candidate that passed every gate"}
    sc = [c for c in el if c["score"]["scorable"]]
    if len(sc) == len(el):
        sc.sort(key=lambda c: (-c["score"]["total"], c["strategy"]))
        if sc[0]["score"]["total"] - sc[1]["score"]["total"] > near: return {"outcome": "Recommend", "selected": sc[0]["strategy"], "why": "highest experimental score, ahead by more than %s points" % near}
        return {"outcome": "Investigate", "selected": None, "why": "scores within %s points: investigate discriminating evidence between %s" % (near, ", ".join(c["strategy"] for c in sc[:2])), "tied": [c["strategy"] for c in sc[:2]]}
    if len(sc) == 1: return {"outcome": "Recommend", "selected": sc[0]["strategy"], "why": "only candidate with a supported customer-value inference; %d other eligible candidates are not scorable" % (len(el) - 1)}
    return {"outcome": "Investigate", "selected": None, "why": "%d eligible candidates and no discriminating evidence (no scorable customer-value inference)" % len(el), "tied": [c["strategy"] for c in el]}

# ---------------------------------------------------------------- need and decision
def need_adopting(aid, prof, gap):
    """Develop / Investigate / Monitor before any strategy is chosen (Playbook section 2)."""
    C = ctx(); adv = C["adv"].get(aid) or {}
    if gap in (None, "UNKNOWN"): return "Investigate", "lifecycle or gap evidence is unknown: hold and verify"
    if gap == "BOTH_MISSING": return "Monitor", "both Operating conditions are missing: outside the current intervention scope"
    if not adv.get("in_scope"): return "Monitor", "outside the authorized Adopting scope"
    W = prof["workflows"]; est = [k for k, v in W.items() if v["maturity"] != "W0"]
    if gap == "MEMBER_GAP":
        pp = adv.get("participation") or {}; ass = pp.get("assessment") or []
        if not est: return "Investigate", "Member Gap without an established workflow: no verified participation opportunity into an existing workflow"
        if not ass: return "Investigate", "Member Gap with an established workflow but no assessed participation intervention"
        return "Develop", "Member Gap: participation into the existing workflow (%s) is supported by assessed evidence" % ", ".join(WF[k] for k in est)
    if gap == "ACTIVITY_GAP":
        if not est: return "Investigate", "Activity Gap without an established workflow to deepen"
        return "Develop", "Activity Gap: deepen the existing workflow (%s)" % ", ".join(WF[k] for k in est)
    return "Investigate", "unclassified"

# ---------------------------------------------------------------- Participation Development (separate from Capability Development)
PT_KINDS = ("license_assignment", "access", "activation", "dormant_usage", "approaching_qualification", "broaden_usage")
def participation_track(aid, prof, gap):
    """Participation Development lane. Reuses the previous advisor's assessed participation logic. It never restores an unsupported recommendation and never bypasses the restriction, recipient or entitlement guards.
    Ready only when: Member Gap, an assessed opportunity with confirmed/corroborated evidence, an authorized first task, no communication restriction, and a recipient that can act (admin for admin-only actions). Otherwise Verify (guard or evidence missing) or None."""
    C = ctx(); adv = C["adv"].get(aid) or {}; pp = adv.get("participation") or {}
    out = {"applicable": gap == "MEMBER_GAP", "state": "not_applicable", "opportunity": None, "assessed": [], "why": None, "recipient_basis": None}
    if gap != "MEMBER_GAP":
        out["why"] = "participation is developed only for a Member Gap"; return out
    ass = pp.get("assessment") or []
    if not ass:
        out.update(state="none", why="no participation opportunity was assessed"); return out
    rst = restrictions(aid); rp = C.get("rp", {}).get(aid) or {}
    admin = any((e or {}).get("admin") for e in (rp.get("evidence") or []) if isinstance(e, dict))
    has_to = bool(rp) and rp.get("layout") not in (None, "no_recipients") and bool(rp.get("to") or rp.get("layout"))
    ft = pp.get("first_task")
    order = [a for a in ass if a["kind"] == pp.get("primary")] + [a for a in ass if a["kind"] != pp.get("primary")]
    verdicts = []
    for a in order:
        why = []
        if a["kind"] == "license_assignment": why.append("seat assignment is unknown until the admin page confirms it")
        if a.get("evidence_strength") not in ("confirmed", "corroborated"): why.append("evidence is %s, not confirmed" % a.get("evidence_strength"))
        if not ft: why.append("no authorized first task")
        if rst: why.append("communication restriction: %s" % "; ".join(rst)[:90])
        if not has_to: why.append("no recipient that can act")
        if a.get("admin_action") and not admin: why.append("admin-only action but no admin recipient")
        verdicts.append({"kind": a["kind"], "affected": a.get("affected"), "evidence": a.get("evidence"), "evidence_strength": a.get("evidence_strength"), "admin_action": a.get("admin_action"), "closes_gap_alone": a.get("closes_gap_alone"), "blocked_by": why})
    ready = next((v for v in verdicts if not v["blocked_by"]), None)
    out["assessed"] = verdicts
    if ready:
        out.update(state="ready", opportunity=dict(ready, title=pp.get("title"), expected_behavior=pp.get("expected_behavior"), first_task=ft, audience=(ft or {}).get("audience")), why="%s: %s" % (ready["kind"].replace("_", " "), ready["evidence"]))
        out["recipient_basis"] = "admin recipient present" if admin else "non-admin recipient; action needs no administrator"
    else:
        out.update(state="verify", why="; ".join(sorted({w for v in verdicts for w in v["blocked_by"]}))[:220])
    return out

def combine(cap_out, part):
    """Overall decision from the two lanes. intervention: Both / Participation / Capability / None. Participation comes first when both are ready (the capability becomes the next lane)."""
    capr = cap_out["outcome"] == "Recommend" and bool(cap_out.get("selected")); pr = part.get("state") == "ready"
    iv = "Both" if capr and pr else "Participation" if pr else "Capability" if capr else "None"
    if iv != "None": ov = "Recommend"
    else:
        ov = cap_out["outcome"]
        if ov == "No Recommendation" and part.get("state") == "verify": ov = "Verify"
    return iv, ov

def decide_adopting(aid):
    C = ctx(); adv = C["adv"].get(aid) or {}; gap = adv.get("gap_type"); prof = profile(aid); pl = prof["program"]
    need, why = need_adopting(aid, prof, gap)
    cands = candidates(aid, prof, gap) if need == "Develop" else []
    sel = select(aid, cands, prof, gap) if need == "Develop" else {"outcome": {"Investigate": "Investigate", "Monitor": "No Recommendation"}[need], "selected": None, "why": why}
    out, prof = finish(aid, prof, gap, need, why, cands, sel, "Adopting")
    part = participation_track(aid, prof, gap)
    out["capability_outcome"] = out["outcome"]; out["capability_selected"] = out["selected"]; out["participation"] = part
    out["intervention"], out["overall_outcome"] = combine(out, part)
    return out, prof

def finish(aid, prof, gap, need, why, cands, sel, stage, mode=None):
    C = ctx(); s = next((c for c in cands if c["strategy"] == sel.get("selected")), None); adv = C["adv"].get(aid) or {}
    missing = sorted({r for c in cands if c["status"] in ("verify",) for r in c["reasons"]})[:6] + ([] if s else ["no eligible candidate"] if need == "Develop" else [])
    entry = s["entry_step"] if s else None
    rec = None
    if s:
        stp = C["strat"][s["strategy"]]["steps"][entry]; b = C["bl"]["bundles"].get(s["bundle"]) if s.get("bundle") and "|" not in s["bundle"] else None
        keys = [k for r in s["capability_refs"] for k, v in C["rid"].items() if v == r]
        primary = keys[0] if keys else None; supp = keys[1:3]
        rec = {"strategy": s["strategy"], "strategy_name": s["name"], "entry_step": entry, "bundle": s.get("bundle"), "primary_feature": primary and {"id": C["rid"][primary], "key": primary, "name": C["catkey"][primary]["name"]},
               "supporting_features": [{"id": C["rid"][k], "key": k, "name": C["catkey"][k]["name"]} for k in supp][:2], "customer_objective": (b or {}).get("customer_objective") or stp["rationale"],
               "target_roles": s.get("roles"), "expected_behavior": s["expected_behavior"],
               "expected_customer_outcome": "Outcome is measured separately from usage; no outcome is claimed from temporal association",
               "primary_action": (C["catkey"][primary].get("how_to_use") or C["feat"][primary].get("recommended_action")) if primary else None, "how_to_use": C["catkey"][primary].get("how_to_use") if primary else None,
               "links": {"documentation": (C["feat"][primary].get("documentation") or [None])[0], "video": ((C["feat"][primary].get("customer_video") or {}).get("value") if (C["feat"][primary].get("customer_video") or {}).get("state") == "approved id" else None)} if primary else None,
               "progression_conditions": {"advance": "completion evidence for %s" % entry, "continue": "partial progress on %s" % entry, "follow_up": "reliable evidence of no progress: FU1 barrier, FU2 value, FU3 intent", "hold": "evidence becomes unknown or entitlement changes", "close": "Operating reached, cap or deadline"}}
    out = {"account_id": aid, "stage": stage, "gap_type": gap, "mode": mode, "need": need, "need_reason": why, "outcome": sel["outcome"], "outcome_reason": sel["why"], "selected": rec,
           "candidates": [dict({k: v for k, v in c.items() if k in ("strategy", "name", "status", "reasons", "entry_step", "gates", "score", "entry_condition", "bundle", "capability_refs")}, step_states={st: v["state"] for st, v in c["steps"].items()}) for c in cands],
           "rejected": [{"strategy": c["strategy"], "status": c["status"], "reasons": c["reasons"]} for c in cands if c["strategy"] != sel.get("selected")],
           "missing_evidence": missing, "workflows": {k: v["maturity"] for k, v in prof["workflows"].items()}, "profile_ids": len(prof["observations"]),
           "versions": C["versions"]}
    return out, prof

# ---------------------------------------------------------------- Operating
def decide_operating(aid):
    """Operating: five modes. Feature-level usage is not available for Operating accounts, so Optimize and Expand are never selected from real evidence; Deepen needs step evidence; Recover is an investigation trigger from a colour change, never a diagnosis; Sustain is the default."""
    C = ctx(); op = C["op"]; prof = profile(aid); pl = prof["program"]; wk = C["wk"]["accounts"].get(aid) or []
    ch = next((c for c in op.get("colour_changes", []) if c["id"] == aid), None); first = (op.get("first_operating_week") or {}).get(aid)
    rank = {"red": 0, "yellow": 1, "green": 2}
    worse = bool(ch and rank.get(ch["to"], 9) < rank.get(ch["from"], 9)); better = bool(ch and rank.get(ch["to"], 0) > rank.get(ch["from"], 0))
    newly = aid in (op.get("new_this_week") or [])
    flags = {"newly_operating": newly, "weeks_since_first_operating": None if not first else None, "colour_change": ch, "first_operating_week": first}
    if pl not in ("ta", "tm"): return None, prof
    import strategy_backtest as B   # experimental decline rules (shadow, not approved policy); the warehouse colour is supporting evidence only
    bt = B.assess(aid); flags["decline_assessment"] = {"state": bt["state"], "why": bt["why"], "rules": {k: (v.get("state") if isinstance(v, dict) else v) for k, v in bt["rules"].items()}, "path": bt.get("path"), "small_population": bt.get("small_population"), "setting": "30% for 2 completed weeks vs median of 4 prior weeks (experimental, not approved)"}
    flags["warehouse_colour_supporting"] = {"changed_to_worse": worse, "changed_to_better": better, "note": "supporting evidence only; never a trigger by itself"}
    obs_w = [r for r in wk if r and (not first or r[0] >= first)]; cols = [r[6] for r in obs_w]; latest = cols[-1] if cols else None
    flags["status_series"] = "".join({"green": "G", "yellow": "Y", "red": "R"}.get(c, "-") for c in cols); flags["observed_weeks_since_first_operating"] = len(cols); flags["latest_status"] = latest
    sup = " (warehouse colour %s is supporting evidence only)" % ("worsened" if worse else "unchanged or better")
    if bt["state"] == "decline":
        need, mode, why = "Investigate", "Recover", "decline rule fired (%s): an investigation trigger, not a diagnosis. Check support cases and replies first; pause conflicting development%s" % (bt["why"], sup)
        sel = {"outcome": "Investigate", "selected": None, "why": why}; cands = []
    elif bt["state"] == "investigate":
        need, mode, why = "Investigate", "Investigate", "small-population participation loss without enough evidence for Recover (%s)%s" % (bt["why"], sup)
        sel = {"outcome": "Investigate", "selected": None, "why": why}; cands = []
    elif bt["state"] == "watch":
        need, mode, why = "Monitor", "Watch", "one-week fluctuation: Watch, no intervention (%s)%s" % (bt["why"], sup)
        sel = {"outcome": "No Recommendation", "selected": None, "why": why}; cands = []
    elif bt["state"] == "unassessed":
        need, mode = "Investigate", "Unassessed"; why = "decline cannot be assessed: %s. Not Sustain and not Recover; hold and verify%s" % (bt["why"], sup)
        sel = {"outcome": "Verify", "selected": None, "why": why}; cands = []
    else:
        cands = candidates(aid, prof, None)
        el = [c for c in cands if c["status"] == "eligible" and any(v["state"] == "completed" for v in c["steps"].values())]
        for c in el: c["score"] = score(aid, c, prof, None)
        if el:
            sel = select(aid, el, prof, None); need = "Develop" if sel["outcome"] == "Recommend" else "Investigate"; mode = "Deepen" if sel["outcome"] == "Recommend" else "Sustain"
            why = "an established capability has a verified next step" if sel["outcome"] == "Recommend" else sel["why"]
        else:
            need, mode = "Monitor", "Sustain"; why = "stable by the decline rules (no 30%% decline for 2 weeks, no interrupted workflow); no verified opportunity: Monitor Only, no mandatory email" + ("; newly Operating monitoring flag set" if newly else "")
            sel = {"outcome": "No Recommendation", "selected": None, "why": why}
    out, prof = finish(aid, prof, None, need, why, cands, sel, "Operating", mode)
    out["operating_flags"] = flags; out["limitations"] = ["Operating feature-level usage is not available: Optimize and Expand need evidence of avoidable effort or a verified adjacent need and are not selected", "decline rules are experimental (shadow, not approved): 30% for 2 weeks; critical reliability has no incident feed"]
    return out, prof

def canonical(obj): return json.dumps(obj, sort_keys=True, ensure_ascii=False)
def digest(obj): return hashlib.sha256(canonical(obj).encode()).hexdigest()[:16]
