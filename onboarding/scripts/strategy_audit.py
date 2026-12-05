#!/usr/bin/env python3
"""Evidence coverage and recommendation quality audit (SHADOW, Linh 4 Dec 2026). Reads existing outputs and the strategy engine; it adds no engine, no dashboard and no data access.
Writes out/latest/strategy_audit.json (account level, git-ignored) and docs/strategy_audit.md (aggregate only, no customer data). The board section reads strategy_audit.json."""
import collections, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strategy_engine as S
ROOT = S.ROOT; J = S.J
LAT = os.path.join(ROOT, "out", "latest")
def load(p): return json.load(open(p))
def cnt(it): return dict(collections.Counter(it))

# ---------------------------------------------------------------- root dependencies (Evidence IDs)
# code -> (evidence id, short name)
RULES = [("availability unverified", "EV01"), ("completion of", "EV02"), ("user_entitlement", "EV03"), ("AI on for the organization", "EV04"), ("requirement and coverage need", "EV05"), ("release review need", "EV06"),
         ("failure threshold is TODO", "EV07"), ("technical_prerequisites", "EV08"), ("Jira", "EV09"), ("ADO", "EV09"), ("Azure DevOps", "EV09"), ("Needs additional product knowledge", "EV10"), ("has no catalog entry", "EV11"),
         ("no catalog entry for the entry step", "EV11"), ("browser, device or capacity", "EV12"), ("no authoring evidence", "EV13"), ("AI setting is unknown", "EV15"), ("uploaded automated results", "EV16"), ("automated uploaded results", "EV16"),
         ("Release Health needs a release", "EV08"), ("docs give no click path", "EV10"), ("recipient plan hold", "EV17"), ("email hold", "EV17"), ("support issue", "EV17"), ("Not applicable to the current", "EXCL"), ("Playbook does not apply", "EXCL"), ("no run evidence", "EV14"), ("no results in True Platform yet", "EV14")]
def code(t):
    for k, c in RULES:
        if k in t: return c
    return "OTHER"
def codes(c): return sorted({code(x) for x in c.get("reasons", [])} - {"EXCL"})

EV = {  # id: (missing field or signal, existing or required source, mandatory?, exists in authorized data?, validated inference possible?, query or investigation, resolvable without extra access?, feasibility, change, validation)
 "EV01": ("Release date or verified availability of the entry capability", "adopting/feature_catalog.json released (43 of 88 rows empty); release notes on docs.katalon.com (katalon-docs, authorized)", "Yes: an unavailable capability must never be offered", "Partly: release notes cover 30 Sep 2026 onward; older capabilities have no date",
        "No. 'Listed in the Sep 2026 maturity sheet, so generally available' is plausible but needs product confirmation; not applied", "Per capability: find the release note or product confirmation, then fill the catalog released field; availability then passes without needing an observed use", "Yes (documentation), needs catalog owner confirmation", "High", "Fill released for the 43 rows from release notes or product confirmation; keep the gate unchanged", "Re-run strategy_validate and the portfolio; gate availability must pass only with a dated or observed row"),
 "EV02": ("Completion signal for the entry step", "step_check covers steps a to u; knowledge use_step maps 13 of 88 capabilities; other capabilities have no mapped signal", "Yes: progression needs completion evidence (Playbook section 8)", "Partly: fct_trueplatform_user_active_action action names, fct_testops_user_activity, stg_testops__execution already feed the scans",
        "Where one step already evidences the capability use (13 mapped); otherwise no", "Per capability: map one existing action or table to use_step, window 28 days, done, missing or unknown as in step_check", "Yes: same tables already read by the scans", "High", "Add use_step and a pulled signal for the capabilities of AS01, AS02, AS04 S3, AS05, AS07 first", "Each new signal: spot-check three accounts against the warehouse, then rerun gates"),
 "EV03": ("Licence and role of the people the step is for (admin-only steps)", "data/recipients recipient_plan evidence (portal role, licensed, admin; verified 23 Nov); send-time checks stay in the Recipient Agent", "Before Send: yes. Before Recommendation: only for admin-only steps", "Yes: portal export already in the recipient plan", "Yes: a licensed Account Admin in the plan evidences an admin recipient exists", "Read evidence.role and licensed from the recipient plan for the account", "Yes", "Medium", "Pass user_entitlement for admin-only steps when a licensed Account Admin is in the plan; Send guards unchanged", "Compare with the portal export for five accounts"),
 "EV04": ("Whether AI is on for the organization", "Admin page only; observed Katalon AI use in 4 weeks (scan_adopting a[0], step_check h) proves AI was on while used", "Yes for AI capabilities", "Partly: use is observed, the setting is not", "Yes, labelled inference: AI use in the window implies AI was on; the setting may have changed since", "Read a[0] and step h; mark the gate pass with basis 'inferred from use'", "Yes", "Medium", "Record the inferred basis; keep the admin-page check before Send", "Check AI-used accounts against the admin page for a sample"),
 "EV05": ("Requirement and coverage need", "Not observable in warehouse; Jira or ADO links, replies, support cases, customer statement", "Yes: AS06 is for teams that need traceability", "No", "No", "Customer-stated need, or a requirement-link table if one exists in the warehouse (to be discovered)", "No: needs a customer statement or a new source", "Low", "Keep Verify; collect through replies and support history", "A reply or case naming requirements"),
 "EV06": ("Release review need", "Release health page views exist (step j) but a release rhythm is not observable", "Yes", "Partly: views are observed, the need is not", "No: views show use, not a release process", "Customer-stated release rhythm", "No", "Low", "Keep Verify; Release health views already count as use evidence", "A reply or case naming releases"),
 "EV07": ("Failure and investigation opportunity (pass and fail evidence)", "Pass and fail results exist in the warehouse (fct_execution, stg_testops__execution_test_result, used by the onboarding nudge checks); the scan never pulled them; the threshold is a business decision (TODO)", "Yes for AS05", "Yes: failed and passed results per project, per week", "Yes once pulled: failed results on several days are observed fact", "Per account and project: failed results per week and test cases failing on 3 or more days, 4 weeks", "Yes: same tables", "High", "Pull failed and passed counts per week; the threshold stays a business decision and is not invented", "Spot-check three accounts in the True Platform Executions page"),
 "EV08": ("Technical prerequisite of the entry step", "step_check steps (q, s, c, t, a, m, l ...)", "Yes: a prerequisite that is not met is a real blocker", "Yes", "Not needed", "Already evaluated; unmet means the customer must do the prerequisite first", "Yes", "n/a", "No change; this is a genuine dependency, not missing evidence", "n/a"),
 "EV09": ("Jira or ADO connected", "step s 'account-level Jira connection is not pulled'; integration table not identified", "Yes for AS05, AS06", "Not validated", "No", "Find the integration table in the same warehouse schema, then pull a connected flag per account", "Unknown until the table is found", "Medium", "Discover the source; do not infer a connection from absence", "Compare with the admin page for five accounts"),
 "EV10": ("Product knowledge for the capability", "adopting/feature_knowledge.json class 'Needs additional product knowledge' (9 capabilities)", "Yes", "Yes: docs.katalon.com", "Not needed", "Complete problem, workflow, prerequisites and evidence fields from the docs", "Yes", "Medium", "Complete the 9 knowledge rows", "strategy_validate must show the row as Recommendation knowledge complete"),
 "EV11": ("Catalog entry for the entry capability", "Capability 'TestCloud browser selection' has no catalog entry; AS10 entry step cannot be evidenced", "Yes", "Docs only", "No", "Add the catalog row from the docs and map it", "Yes", "Medium", "Add the catalog row", "strategy_validate relationships and bundles pass"),
 "EV12": ("Browser, device or capacity need", "TestCloud runs are observed (rm.tc), the need is not", "Yes for AS10", "Partly", "No", "Customer-stated need", "No", "Low", "Keep Verify", "A reply or case"),
 "EV13": ("Authoring evidence", "step q and n, counted create and edit actions", "Yes for AS01", "Yes", "Yes, already derived from step_check in this audit", "Already pulled", "Yes", "Done", "Implemented: step_check authoring evidence feeds the profile", "Portfolio before and after"),
 "EV14": ("Any established workflow", "step_check e, f, o, p, t, q, n; scan_adopting rm", "Yes: participation needs an existing workflow", "Yes for 9 accounts (now used); no for the rest", "Not needed", "Accounts with no run, upload or authoring evidence need investigation: access, seats, support and replies", "Yes (investigation uses existing recipient, seat and support data)", "Medium", "Keep Investigate for these accounts", "Per account investigation note"),
 "EV15": ("Relevant task and verified AI permission for AS08 and AS09", "AI setting (admin page); task relevance not observable", "Yes", "Partly", "No for relevance", "As EV04 plus a customer-stated task", "No", "Low", "Keep Verify", "A reply or case"),
 "EV16": ("Result type matches the capability (manual versus automated results)", "scan_adopting rm (manual, automated, uploaded), step t; program comes from the subscription", "Yes: a manual-coverage capability is wrong for uploaded automated results", "Yes", "Not needed: observed", "Result type per account is already in the scan; implemented as an entry condition", "Yes", "Done", "Implemented for AS02 and AS04 on True Manual accounts. Mapping such accounts to automation reporting capabilities needs a product-line decision (program rule e)", "The 8 affected accounts move to Verify"),
 "EV17": ("Communication guard clear (hold reasons, support issue, commercial case)", "recipient_plan hold_reasons, support_issues, email_holds", "Yes", "Yes", "Not needed", "Already read; implemented as the customer_restrictions gate", "Yes", "Done", "Implemented", "1528468 moves from Recommend to Verify"),
}
EVNAME = {"EV01": "Availability not verified", "EV02": "Completion signal not pulled", "EV03": "Recipient role and licence", "EV04": "AI setting", "EV05": "Requirement need", "EV06": "Release review need", "EV07": "Failure evidence",
          "EV08": "Prerequisite not met or unknown", "EV09": "Jira or ADO connection", "EV10": "Product knowledge incomplete", "EV11": "Catalog entry missing", "EV12": "Browser or device need", "EV13": "Authoring evidence",
          "EV14": "No established workflow", "EV15": "AI task and permission", "EV16": "Result type mismatch", "EV17": "Communication guard"}

def dependency_breakdown(rows):
    """Per root dependency: accounts with at least one candidate blocked by it, accounts it alone would unlock, and the strategies affected."""
    acct = collections.defaultdict(set); strat = collections.defaultdict(collections.Counter); solo = collections.defaultdict(set); pairs = collections.defaultdict(set)
    for r in rows:
        if r["stage"] != "Adopting" or r["outcome"] == "Recommend": continue
        a = r["account_id"]
        if not r["candidates"]:
            acct["EV14"].add(a); continue
        for c in r["candidates"]:
            if c["status"] != "verify": continue
            cs = codes(c)
            for x in cs: acct[x].add(a); strat[x][c["strategy"]] += 1
            if len(cs) == 1: solo[cs[0]].add(a)
            if len(cs) == 2: pairs[tuple(cs)].add(a)
    out = []
    for k in sorted(EV):
        e = EV[k]
        out.append({"id": k, "name": EVNAME[k], "missing": e[0], "source": e[1], "mandatory": e[2], "exists_in_authorized_data": e[3], "validated_inference": e[4], "query": e[5], "resolvable_without_access": e[6], "feasibility": e[7],
                    "change": e[8], "validation": e[9], "accounts_affected": len(acct[k]), "accounts_unlocked_alone": len(solo[k]), "strategies": dict(strat[k])})
    return out, acct, solo, {"+".join(k): len(v) for k, v in pairs.items()}

def per_account_audit(rows):
    """For every Verify or Investigate Adopting account: the best candidate (fewest blockers), exact blockers, the rule, mandatory or not and whether the blocker is resolvable from existing data."""
    out = []
    for r in rows:
        if r["stage"] != "Adopting" or r["outcome"] == "Recommend": continue
        ver = [c for c in r["candidates"] if c["status"] == "verify"]; best = min(ver, key=lambda c: (len(codes(c)), c["strategy"])) if ver else None
        bc = codes(best) if best else ["EV14"]
        res = [EV[x][6].startswith("Yes") for x in bc]
        out.append({"account_id": r["account_id"], "name": r["account"]["name"], "outcome": r["outcome"], "need": r["need"], "need_reason": r["need_reason"], "best_candidate": best and {"strategy": best["strategy"], "step": best["entry_step"], "blockers": best["reasons"]},
                    "blocker_ids": bc, "blocker_names": [EVNAME[x] for x in bc], "affected_strategies": sorted({c["strategy"] for c in ver}), "all_blockers_resolvable_without_access": bool(res) and all(res),
                    "rule": "Gate unknown means Verify (Playbook section 3); entry condition unknown means Verify; Member Gap without an established workflow means Investigate (section 2)",
                    "next": "; ".join("%s: %s" % (x, EV[x][5]) for x in bc)})
    return out

# ---------------------------------------------------------------- reconciliation
def reconcile(before, after, adv):
    rows = []; B = {r["account_id"]: r for r in before if r["stage"] == "Adopting"}; Af = {r["account_id"]: r for r in after if r["stage"] == "Adopting"}
    for aid, o in sorted(adv.items()):
        if not o.get("in_scope"): continue
        b = B.get(aid); a = Af.get(aid)
        if not a: continue
        kind = o["recommendation_kind"]; sel = o.get("selected")
        best = min([c for c in a["candidates"] if c["status"] == "verify"], key=lambda c: (len(codes(c)), c["strategy"]), default=None)
        ids = codes(best) if best else (["EV14"] if a["outcome"] == "Investigate" else [])
        if a["outcome"] == "Recommend": cause, why = "Consistent", "Both name a next step and the new engine's gates pass"
        elif kind in ("participation", "none"):
            cause = "Different object"
            why = "Old advisor: people lever (%s). The strategy engine decides a feature strategy, and none passed its gates. The people lever stays valid evidence of participation need and is not a feature recommendation." % (o["existing_recommendation"]["practice"])
            if kind == "none": cause = "Consistent"; why = "Old advisor also had no suitable recommendation"
        elif sel and not o.get("feature_authorized"): cause, why = "Old unsupported", "Old advisor selected a feature that its own authorization note held back: %s" % (o.get("feature_authorization_note") or "")[:140]
        elif sel: cause, why = "Old supported, evidence now missing", "Old selected an authorized feature; the new engine needs a completion signal and availability for the same step"
        else: cause, why = "Evidence missing", "No feature selected by the old advisor"
        nonc = [x for x in ids if x in ("EV01", "EV03", "EV16", "EV17")]
        if a["outcome"] != "Recommend" and ids and set(ids) <= {"EV01", "EV03"}: cls = "Catalog metadata missing: availability date or send-time role check (gate is right, evidence is absent)"
        elif a["outcome"] != "Recommend" and "EV16" in ids: cls = "New engine correct: evidence contradicts the capability"
        elif a["outcome"] != "Recommend" and "EV17" in ids: cls = "New engine correct: communication guard"
        elif a["outcome"] != "Recommend" and ids: cls = "Evidence missing"
        elif a["outcome"] == "Recommend": cls = "Supported by current evidence"
        else: cls = "Evidence missing"
        rows.append({"account_id": aid, "name": a["account"]["name"], "gap_type": a["gap_type"], "program": o["program"], "old_outcome": o["outcome"], "old_kind": kind, "old_lever": o["existing_recommendation"]["practice"], "old_feature": (sel or {}).get("name"),
                     "old_feature_authorized": bool(o.get("feature_authorized")), "old_rationale": (o.get("reason") or "")[:240], "new_before": b["outcome"] if b else None, "new_outcome": a["outcome"], "new_rationale": a["outcome_reason"],
                     "new_strategy": (a.get("selected") or {}).get("strategy"), "blockers": ids, "rule": "; ".join(best["reasons"][:2]) if best else a["need_reason"], "relation": cause, "relation_why": why, "assessment": cls})
    return rows

# ---------------------------------------------------------------- source inventory
def inventory(C):
    sc = C["sc"]; wk = C["wk"]["accounts"]; ops = list(C["op"]["first_operating_week"]); ad = list(C["scan"])
    def n(d, ids): return sum(1 for i in ids if i in d)
    L = lambda f: load(os.path.join(LAT, f))
    sit = L("scan_situations.json"); sk = L("scan_studio_kre.json")["accounts"]; ss = L("scan_start.json")["accounts"]; si = L("support_issues.json")["accounts"]; sch = L("schedule_issues.json")["accounts"]; am = L("am_collab.json")["cases"]; seats = L("scan_seats.json")
    amids = {str(c["account_id"]) for c in am}; rp = C.get("rp", {})
    rows = [
      ("Account and subscription history", "data/accounts.json (sku, subscription dates, program, owns); stage_scan group_basis", "Consumed", "Program, stage, ownership, runs_28d, last run", "Subscription history before the current term, renewal and migration are in stage_scan and not read", "Workflow evidence: no. Not telemetry.", 1278, 1278),
      ("Licence assignment and reassignment", "step_check b, c; scan_seats; data/seat_events.json", "Partial", "Licensed and purchased counts", "New and reassigned licence events (scan_seats) are not read by the engine", "Participation, not feature use", n(sc, ad), n(sc, ops)),
      ("User roles and activation", "scan_adopting us, a, tt; recipient plan (portal role, licensed, admin)", "Partial", "Users by activity and zero-action counts; participation assessment", "Portal roles in the recipient plan are not read by the user_entitlement gate (EV03)", "Participation, role fit", len(ad), 0),
      ("Studio and KRE execution history (True Automation)", "step_check e; scan_adopting rm (la, co, ot); scan_studio_kre m1 to m4 (Studio plus KRE accounts only)", "Consumed after this audit", "step e now feeds the execution workflow", "Studio milestone detail for non-Studio+KRE accounts is not collected", "Workflow evidence", n(sc, ad), n(sc, ops)),
      ("True Platform execution history", "scan_adopting rm (m, a, up, tc); step o, p, t; scan_weeks", "Consumed", "Runs by type in 12 weeks; step o, p, t after this audit", "Pass and fail results are not pulled (EV07)", "Telemetry and workflow", len(ad), n(sc, ops)),
      ("Uploaded results", "scan_adopting rm.up; step f", "Consumed", "Uploads feed execution and the result-type check (EV16)", "none", "Workflow", len(ad), n(sc, ops)),
      ("Project and test asset information", "step a, c, q, r; data/account_projects.json; account_profile", "Partial", "Real project, test cases created and published through step_check after this audit", "Asset counts and names per project are not used as workflow evidence", "Workflow", n(sc, ad), n(sc, ops)),
      ("Scheduling evidence", "step p; scan_adopting rows; schedule_issues.json", "Partial", "Step p done; schedule_issues causes are not read", "schedule_issues covers %d accounts with a broken schedule and is not consumed" % len(sch), "Workflow", n(sc, ad), n(sc, ops)),
      ("Report and dashboard usage", "step g, i, j, k, u; scan_adopting a[5], a[6]", "Consumed after this audit", "Trends, Release health and Live monitor views feed review and release workflows", "Step g merges five pages and stays unknown", "Telemetry (use), not need", n(sc, ad), n(sc, ops)),
      ("Execution source and environment", "scan_adopting rm.tc, rm.la, rm.co; step m, o", "Partial", "TestCloud runs and agent activity feed the environment workflow", "Browser, device and OS of runs are not in any scan", "Workflow", len(ad), n(sc, ops)),
      ("Historical usage patterns", "scan_weeks (12 weeks WATU, health, status); scan_adopting t, u, pr", "Consumed for Adopting; Operating after this audit", "Weekly series; Operating status series now decides Sustain", "Health score history is not used for any decision", "Telemetry", n(wk, ad), n(wk, ops)),
      ("Support records", "support_issues.json (63 accounts); data/support_impact.json", "Consumed after this audit", "Open issue gate and may-block flags feed customer_restrictions", "Support topics are not used as confirmed needs", "Customer need evidence", n(si, ad), n(si, ops)),
      ("Communication history", "data/history gmail scans; data/recipients holds", "Partial", "Hold reasons feed the gate", "Gmail thread history and replies are not read by the engine: no confirmed needs exist", "Customer need evidence", len(rp), 0),
      ("Workflow situations", "scan_situations.json; adopting_advice workflow label", "Consumed", "Situation label per account", "Used only as a label", "Workflow", len(ad), 0),
      ("AM and account collaboration", "am_collab.json (%d cases)" % len(am), "Available, unused", "none", "Account-management context is not part of the strategy decision", "Context", len(amids & set(ad)), len(amids & set(ops))),
    ]
    return [{"source": r[0], "where": r[1], "status": r[2], "consumed": r[3], "gap": r[4], "type": r[5], "adopting_accounts_covered": r[6] if r[6] <= 99 else n(sc, ad), "operating_accounts_covered": r[7]} for r in rows]

# ---------------------------------------------------------------- Operating
def operating_audit(after):
    C = S.ctx(); op = [r for r in after if r["stage"] == "Operating"]; sc = C["sc"]; rows = []
    for r in op:
        a = r["account_id"]; st = (sc.get(a) or {}).get("steps") or {}; known = sum(1 for v in st.values() if v["status"] in ("done", "missing")); done = [k for k, v in st.items() if v["status"] == "done" and k not in ("a", "b", "c")]
        wf = {k: v for k, v in r["workflows"].items() if v != "W0"}; fl = r.get("operating_flags") or {}
        stab = r["mode"]
        da = fl.get("decline_assessment") or {}
        if r["mode"] == "Recover": cause = "Decline rule fired (%s); investigation, not a diagnosis" % da.get("why", "")[:110]
        elif r["mode"] == "Watch": cause = "One-week fluctuation: Watch, no intervention"
        elif r["mode"] == "Unassessed": cause = "Decline not assessable: %s" % (fl.get("decline_assessment") or {}).get("why", "")[:120]
        elif r["mode"] == "Deepen": cause = "Confirmed stable and an eligible next step"
        else: cause = "Confirmed stable, no verified opportunity"
        rows.append({"account_id": a, "name": r["account"]["name"], "mode": r["mode"], "outcome": r["outcome"], "status_series": fl.get("status_series"), "decline_state": (fl.get("decline_assessment") or {}).get("state"), "latest_status": fl.get("latest_status"), "stability": stab, "workflows_established": len(wf),
                     "workflows": wf, "step_signals_determinate": known, "step_done": "".join(done), "feature_level_usage": "not collected for Operating accounts", "absence_of_optimize_deepen_expand": cause})
    summary = {"accounts": len(op), "by_mode": cnt(x["mode"] for x in rows), "latest_status": cnt(x["latest_status"] for x in rows), "with_established_workflow": sum(1 for x in rows if x["workflows_established"]),
               "with_no_workflow_evidence": sum(1 for x in rows if not x["workflows_established"]), "step_signals_determinate_avg": round(sum(x["step_signals_determinate"] for x in rows) / max(1, len(rows)), 1),
               "causes": {"missing_source_data": "Feature-level usage (feat_sig) is collected only for Adopting; Optimize and Expand also need evidence of avoidable effort or a verified adjacent need, which no source gives",
                          "existing_data_not_included": "step_check, scan_weeks and accounts.json hold step and status evidence for all 80 and were not used for workflows or stability before this audit (now used)",
                          "workflow_reconstruction": "%d of %d accounts show at least one established workflow after the step_check reconstruction" % (sum(1 for x in rows if x["workflows_established"]), len(rows)),
                          "restrictive_rules": "Deepen requires stability by the experimental decline rules and an eligible next step",
                          "genuine_absence": "Cannot be asserted for any account: absence of evidence is not absence of opportunity"},
               "reuse": "The Adopting scans (scan_adopting, step_check) read the same authorized tables and are account-list driven. step_check already covers all 80 Operating accounts. Running the feature-signal pulls for the 80 uses the same tables and needs no new access; not run in this pass."}
    return rows, summary

# ---------------------------------------------------------------- AS04 review
def as04_review(before, after, adv):
    B = {r["account_id"]: r for r in before if r["stage"] == "Adopting" and r["outcome"] == "Recommend"}; Af = {r["account_id"]: r for r in after if r["stage"] == "Adopting"}; sc = S.ctx()["scan"]; cat = S.ctx()["catkey"]; out = []
    for a, b in sorted(B.items()):
        n = Af[a]; o = adv[a]; sel = b["selected"]; rm = (sc.get(a) or {}).get("rm") or {}; us = (sc.get(a) or {}).get("us")
        rej = [{"strategy": c["strategy"], "status": c["status"], "blockers": codes(c)} for c in b["candidates"] if c["strategy"] != sel["strategy"]]
        only_meta = [c["strategy"] for c in b["candidates"] if c["status"] == "verify" and set(codes(c)) <= {"EV01", "EV02"}]
        p = sel["primary_feature"]; lvl = cat[p["key"]]["level"]
        flags = []
        if n["outcome"] != "Recommend": flags.append("Now %s: %s" % (n["outcome"], n["outcome_reason"][:140]))
        if lvl != "Basic": flags.append("Capability level is %s; Member Gap guidance says invite into an existing workflow, not an advanced feature" % lvl)
        if rm.get("m", 0) == 0 and rm.get("a", 0) == 0 and rm.get("up", 0) > 0: flags.append("Results are uploaded automated results (%s uploads, 0 manual runs in 12 weeks)" % rm.get("up"))
        out.append({"account_id": a, "name": b["account"]["name"], "program": o["program"], "decision_before": "Recommend AS04 %s" % sel["entry_step"], "decision_now": "%s%s" % (n["outcome"], (" AS04 %s" % n["selected"]["entry_step"]) if n.get("selected") else ""),
                    "existing_workflow": b["need_reason"], "workflow_maturity": {k: v for k, v in b["workflows"].items() if v != "W0"}, "target_participants": "%s: licensed users %s, with no counted action %s (scan_adopting us)" % (", ".join(sel["target_roles"] or []), (us or [None])[0], (us or [None] * 5)[4]),
                    "selected": "AS04 %s %s" % (sel["entry_step"], sel["strategy_name"]), "primary_action": sel["primary_action"], "primary_feature": "%s (%s, %s)" % (p["name"], p["id"], lvl),
                    "rejected": rej, "rejected_only_by_metadata_or_signal": only_meta, "customer_value": sel["customer_objective"], "expected_behavior": sel["expected_behavior"], "progression": sel["progression_conditions"], "flags": flags, "paths": b.get("paths")})
    why = {"finding": "AS04 was the only strategy whose entry capability had both a determinate completion signal (steps u and g) and a passing availability gate, so it won by default",
           "bias": "Evidence imbalance, not customer need: other strategies were blocked by missing release dates (EV01) and missing completion signals (EV02) for the same accounts. See rejected_only_by_metadata_or_signal.",
           "second_finding": "9 of the 12 were True Manual accounts whose results are uploaded automated results; the entry capability (manual coverage reports) did not match. That mismatch is now an entry condition (EV16)."}
    return out, why

# ---------------------------------------------------------------- before and after
def before_after(before, after):
    def tally(rows, st):
        r = [x for x in rows if x["stage"] == st]; return {"accounts": len(r), "outcomes": cnt(x["outcome"] for x in r), "modes": cnt(x["mode"] for x in r if x["mode"]), "need": cnt(x["need"] for x in r)}
    B = {(r["stage"], r["account_id"]): r for r in before}; Af = {(r["stage"], r["account_id"]): r for r in after}; moves = collections.Counter(); ex = collections.defaultdict(list)
    for k, b in B.items():
        a = Af.get(k)
        if not a: continue
        if (b["outcome"], b["mode"]) != (a["outcome"], a["mode"]):
            key = "%s: %s%s -> %s%s" % (k[0], b["outcome"], (" (%s)" % b["mode"]) if b["mode"] else "", a["outcome"], (" (%s)" % a["mode"]) if a["mode"] else ""); moves[key] += 1; ex[key].append(k[1])
    return {"adopting_before": tally(before, "Adopting"), "adopting_after": tally(after, "Adopting"), "operating_before": tally(before, "Operating"), "operating_after": tally(after, "Operating"),
            "moves": [{"move": k, "accounts": v, "ids": ex[k][:12]} for k, v in moves.most_common()],
            "workflows_established_before": sum(1 for r in before if r["stage"] == "Adopting" and any(v != "W0" for v in r["workflows"].values())), "workflows_established_after": sum(1 for r in after if r["stage"] == "Adopting" and any(v != "W0" for v in r["workflows"].values()))}

def run():
    before = load(os.path.join(ROOT, "out", "operational", "strategy_portfolio_before_audit.json"))["rows"]; after = load(os.path.join(LAT, "strategy_portfolio.json"))["rows"]
    adv = {r["account_id"]: r for r in load(os.path.join(LAT, "adopting_advice.json"))["records"]}; C = S.ctx()
    a_scan = load(os.path.join(LAT, "adopting_advice.json"))["_meta"]
    dep, acct, solo, pairs = dependency_breakdown(after)
    ad_after = [r for r in after if r["stage"] == "Adopting"]
    cohort = {"old_advisor": {"scan_date": a_scan["scan_date"], "week": a_scan["week"], "accounts_total": 109, "in_scope": sum(1 for r in adv.values() if r["in_scope"]), "ready_to_recommend": sum(1 for r in adv.values() if r["in_scope"] and r["outcome"] == "Ready to recommend"),
                            "ready_by_kind": cnt(r["recommendation_kind"] for r in adv.values() if r["in_scope"] and r["outcome"] == "Ready to recommend"), "ready_with_authorized_feature": sum(1 for r in adv.values() if r["in_scope"] and r["outcome"] == "Ready to recommend" and r.get("feature_authorized"))},
              "new_engine": {"scan_date": C["scan_meta"]["date"], "week": C["scan_meta"]["week_date_id"], "accounts": len(ad_after)},
              "same_cohort": sorted(r["account_id"] for r in ad_after) == sorted(a for a, r in adv.items() if r["in_scope"]), "same_scan_and_week": a_scan["scan_date"] == C["scan_meta"]["date"] and a_scan["week"] == C["scan_meta"]["week_date_id"],
              "readiness_definitions": {"old_ready_to_recommend": "Any recommendation: a people lever (activate dormant users) with or without a feature. %d of %d were people levers only; %d carried a selected feature and %d of those were authorized" % (sum(1 for r in adv.values() if r["in_scope"] and r["outcome"] == "Ready to recommend" and r["recommendation_kind"] == "participation"), sum(1 for r in adv.values() if r["in_scope"] and r["outcome"] == "Ready to recommend"), sum(1 for r in adv.values() if r["in_scope"] and r["outcome"] == "Ready to recommend" and r.get("selected")), sum(1 for r in adv.values() if r["in_scope"] and r["outcome"] == "Ready to recommend" and r.get("feature_authorized"))),
                                        "new_recommend": "One feature strategy step passed every gate: package, entitlement, availability, prerequisites, knowledge, restrictions, link, with an entry condition that is observed",
                                        "difference": "The two numbers count different objects. The old 86 is mostly a people-lever count; its comparable feature figure is the authorized features."}}
    A04, why = as04_review(before, after, adv); ops_rows, ops_sum = operating_audit(after); inv = inventory(C)
    audit_bt = json.load(open(os.path.join(S.ROOT, "out", "latest", "strategy_backtest.json")))
    audit = {"date": "2026-12-04", "mode": "shadow", "nothing_sent": True, "cohort": cohort, "reconciliation": reconcile(before, after, adv), "dependencies": dep, "dependency_pairs": pairs, "non_recommended": per_account_audit(after), "inventory": inv, "operating": {"summary": ops_sum, "rows": ops_rows},
             "as04": {"rows": A04, "why": why}, "before_after": before_after(before, after), "weights_effect": "Ranking weights only act when two or more candidates pass every gate. Before this audit at most one candidate passed per account, so the weights affected 0 decisions. Same for the Operating cadence: no Operating email is eligible (Recover is investigation only, Deepen is 1 account).",
             "plan": [{"id": d["id"], "priority": i + 1, **{f: d[f] for f in ("name", "missing", "source", "accounts_affected", "accounts_unlocked_alone", "strategies", "feasibility", "change", "validation", "resolvable_without_access")}} for i, d in enumerate(sorted(dep, key=lambda d: (-d["accounts_affected"], d["id"])))]}
    done = {"EV13": "Implemented: step_check authoring evidence feeds the profile", "EV14": "Implemented in part: step_check e, f, o, p, t, q, n establish workflows for 9 accounts that were Investigate", "EV16": "Implemented: entry condition for AS02 and AS04 on True Manual accounts", "EV17": "Implemented: customer_restrictions reads recipient-plan holds, support issues and email holds"}
    for r in audit["plan"]: r["implemented"] = done.get(r["id"], "Not implemented in this pass")
    audit["backtest"] = {k: audit_bt[k] for k in ("_meta", "grid", "main_counts", "rule_overlap", "rule_counts", "warehouse_colour_vs_rules", "small_population", "timelines")}
    audit["plan"] += [{"id": "OP01", "priority": 0, "name": "Operating stability from warehouse status", "missing": "Evidence of stable workflow before Sustain", "source": "scan_weeks status series (12 weeks), first Operating week", "accounts_affected": 80, "accounts_unlocked_alone": 0, "strategies": {}, "feasibility": "Done",
                       "change": "Sustain only when status is green in every observed week since the first Operating week; otherwise Unassessed and Verify", "validation": "check_strategy and AC17", "resolvable_without_access": "Yes", "implemented": "Implemented"},
                      {"id": "OP02", "priority": 0, "name": "Feature-level usage for Operating accounts", "missing": "feat_sig and run mix per Operating account", "source": "Same authorized tables as scan_adopting (fct_trueplatform_user_active_action, fct_testops_user_activity, stg_testops__execution, fct_execution)", "accounts_affected": 80, "accounts_unlocked_alone": 0, "strategies": {},
                       "feasibility": "High", "change": "Run the existing feature-signal pulls for the 80 account IDs", "validation": "Spot-check three accounts", "resolvable_without_access": "Yes", "implemented": "Not run in this pass: needs new read-only pulls"},
                      {"id": "OP03", "priority": 0, "name": "Operating decline threshold and stability window", "missing": "A validated definition of meaningful decline", "source": "Business decision after validation (Playbook section 7)", "accounts_affected": 73, "accounts_unlocked_alone": 0, "strategies": {}, "feasibility": "Needs business owner", "change": "Define after reviewing the observed status series", "validation": "Replay on the 12 week series", "resolvable_without_access": "Yes", "implemented": "Not implemented: no threshold is invented"}]
    # weights check: accounts where more than one candidate is eligible
    audit["weights_check"] = {"accounts_with_more_than_one_eligible_candidate_before": sum(1 for r in before if sum(1 for c in r["candidates"] if c["status"] == "eligible") > 1), "after": sum(1 for r in after if sum(1 for c in r["candidates"] if c["status"] == "eligible") > 1)}
    json.dump(audit, open(os.path.join(LAT, "strategy_audit.json"), "w"), ensure_ascii=False, indent=1, default=str)
    bp = os.path.join(LAT, "strategy_board.json"); board = load(bp); board["audit"] = audit; json.dump(board, open(bp, "w"), ensure_ascii=False, default=str)
    write_doc(audit); write_previews(audit)
    return audit

def write_previews(a):
    """Initial email previews for the AS04 accounts, from the pre-audit engine run. Shadow only, no addresses."""
    import html
    css = open(os.path.join(ROOT, "scripts", "strategy_board.css")).read()
    h = ['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AS04 initial email previews (shadow)</title><style>body{font:14px/1.5 Inter,system-ui,sans-serif;margin:0;background:#f5f6f8;color:#1b1f2a}main{max-width:860px;margin:0 auto;padding:24px 16px}h1{font-size:22px}section{background:#fff;border:1px solid #dde1e8;border-radius:8px;padding:16px;margin:16px 0}.dec{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0}.dec span{background:#eef0ff;border:1px solid #c9ceff;border-radius:12px;padding:2px 10px;font-size:12px}.dec span.no{background:#fff3e0;border-color:#ffd8a8}dl{display:grid;grid-template-columns:170px 1fr;gap:4px 12px;font-size:13px}dt{color:#5b6472}dd{margin:0}.warn{background:#fff3e0;border:1px solid #ffd8a8;padding:8px 12px;border-radius:6px;font-size:13px}' + css + '</style></head><body><main><h1>AS04 initial email previews, %d accounts (shadow)</h1><p>Rendered by the engine before the audit. Recipient addresses are not shown. Nothing was sent. Linh sends every customer email.</p>' % len(a["as04"]["rows"])]
    for r in a["as04"]["rows"]:
        x = ((r.get("paths") or {}).get("success") or [{}])[0]; now = r["decision_now"]; keep = now.startswith("Recommend")
        h.append('<section><h2>%s &middot; %s</h2><div class="dec"><span>Before: %s</span><span class="%s">Now: %s</span><span>%s</span></div>' % (html.escape(r["name"]), r["account_id"], html.escape(r["decision_before"]), "" if keep else "no", html.escape(now), html.escape(r["program"].upper())))
        if not keep: h.append('<p class="warn">No longer a recommendation: the audit moved this account to Verify. This shows what the earlier engine would have sent.</p>')
        vals = (r["existing_workflow"], r["target_participants"], r["selected"], r["primary_action"], r["customer_value"], r["expected_behavior"], json.dumps(r["progression"]), "; ".join("%s %s %s" % (q["strategy"], q["status"], ",".join(q["blockers"])) for q in r["rejected"]))
        h.append("<dl><dt>Existing workflow</dt><dd>%s</dd><dt>Target participants</dt><dd>%s</dd><dt>Selected</dt><dd>%s</dd><dt>Primary action</dt><dd>%s</dd><dt>Customer value</dt><dd>%s</dd><dt>Expected behaviour</dt><dd>%s</dd><dt>Progression</dt><dd>%s</dd><dt>Rejected</dt><dd>%s</dd></dl>" % tuple(html.escape(str(v)) for v in vals))
        h.append(x.get("html", "<p>No preview.</p>")); h.append("</section>")
    h.append("</main></body></html>")
    open(os.path.join(LAT, "strategy_audit_previews.html"), "w").write("".join(h))

def write_doc(a):
    """docs/strategy_audit.md: aggregate findings only. Account-level tables stay in out/latest (git-ignored)."""
    c = a["cohort"]; ba = a["before_after"]; L = []
    L += ["# Evidence coverage and recommendation quality audit (shadow)", "", "Date 4 Dec 2026. Nothing was sent, published, enabled or committed. Account-level tables are in `out/latest/strategy_audit.json` and on the journey board (git-ignored). This file holds aggregates only.", ""]
    L += ["## 1. Old advisor versus strategy engine", "", "Same cohort: %s. Same scan date and week: %s (scan %s, week %s). The old advisor reported %d Ready to recommend of %d in scope. %s" % (c["same_cohort"], c["same_scan_and_week"], c["new_engine"]["scan_date"], c["new_engine"]["week"], c["old_advisor"]["ready_to_recommend"], c["old_advisor"]["in_scope"], c["readiness_definitions"]["old_ready_to_recommend"]), "", c["readiness_definitions"]["new_recommend"], "", c["readiness_definitions"]["difference"], ""]
    rc = collections.Counter(r["relation"] for r in a["reconciliation"]); ac = collections.Counter(r["assessment"] for r in a["reconciliation"])
    L += ["| Relation of the old result to the new decision | Accounts |", "|---|---|"] + ["| %s | %d |" % (k, v) for k, v in rc.most_common()] + ["", "| Assessment of the new decision | Accounts |", "|---|---|"] + ["| %s | %d |" % (k, v) for k, v in ac.most_common()] + [""]
    L += ["## 2. Verify and Investigate by root dependency (Adopting, %d accounts)" % len(a["non_recommended"]), "", "| Evidence ID | Dependency | Accounts affected | Unlocked by this alone | Resolvable without extra access | Implemented |", "|---|---|---|---|---|---|"]
    imp = {r["id"]: r["implemented"] for r in a["plan"]}
    L += ["| %s | %s | %d | %d | %s | %s |" % (d["id"], d["name"], d["accounts_affected"], d["accounts_unlocked_alone"], d["resolvable_without_access"], imp.get(d["id"], "")) for d in a["dependencies"]] + [""]
    L += ["## 3. Customer Understanding sources", "", "| Source | Status | Gap |", "|---|---|---|"] + ["| %s | %s | %s |" % (i["source"], i["status"], i["gap"]) for i in a["inventory"]] + [""]
    o = a["operating"]["summary"]
    L += ["## 4. Operating evidence", "", "Modes now: %s. Latest warehouse status: %s. %s" % (o["by_mode"], o["latest_status"], o["causes"]["existing_data_not_included"]), "", o["reuse"], ""]
    L += ["## 5. AS04 review", "", a["as04"]["why"]["finding"] + ".", "", a["as04"]["why"]["bias"], "", a["as04"]["why"]["second_finding"], ""]
    L += ["## 6. Before and after", "", "| Move | Accounts |", "|---|---|"] + ["| %s | %d |" % (m["move"], m["accounts"]) for m in ba["moves"]] + ["", "Adopting before: %s. After: %s. Operating before: %s. After: %s." % (ba["adopting_before"]["outcomes"], ba["adopting_after"]["outcomes"], ba["operating_before"]["modes"] or ba["operating_before"]["outcomes"], ba["operating_after"]["modes"]), ""]
    L += ["## 7. Do the ranking weights or the Operating cadence affect results?", "", a["weights_effect"], "", "Accounts with more than one eligible candidate: before %d, after %d." % (a["weights_check"]["accounts_with_more_than_one_eligible_candidate_before"], a["weights_check"]["after"]), ""]
    L += ["## 8. Improvement plan", "", "| Priority | ID | Missing | Source | Accounts | Feasibility | Status |", "|---|---|---|---|---|---|---|"] + ["| %s | %s | %s | %s | %s | %s | %s |" % (r["priority"], r["id"], r["missing"], r["source"][:110], r["accounts_affected"], r["feasibility"], r["implemented"]) for r in sorted(a["plan"], key=lambda r: (r["priority"] == 0, r["priority"]))] + [""]
    open(os.path.join(ROOT, "docs", "strategy_audit.md"), "w").write("\n".join(L))

if __name__ == "__main__":
    a = run(); ba = a["before_after"]
    print(json.dumps({"cohort": a["cohort"], "reconcile": cnt((r["relation"], r["assessment"]) and r["assessment"] for r in a["reconciliation"]), "non_recommended": len(a["non_recommended"]), "dependencies": [(d["id"], d["accounts_affected"], d["accounts_unlocked_alone"]) for d in a["dependencies"]],
                      "operating": a["operating"]["summary"]["by_mode"], "as04": [(r["account_id"], r["decision_now"]) for r in a["as04"]["rows"]], "moves": ba["moves"], "weights": a["weights_check"]}, indent=1, default=str)[:6000])
