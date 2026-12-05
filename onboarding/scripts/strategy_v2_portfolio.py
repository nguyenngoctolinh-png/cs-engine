#!/usr/bin/env python3
"""Phase C of the v2 implementation: reassess the Adopting and Operating portfolios with the Customer Strategy Library v2. SHADOW ONLY.
Populations: 78 participation accounts (user-level evidence), 99 Adopting EV07 scope, 80 Operating accounts. The 78 are a subset of the 99; Operating is separate. Union 179.
Writes out/latest/strategy_v2_portfolio.json and docs/strategy_v2_portfolio.md (aggregates only). Never sends, never writes the real ledger."""
import collections, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strategy_review_v3 as V3, strategy_engine as S, strategy_v2 as D
ROOT = D.ROOT; LAT = os.path.join(ROOT, "out", "latest")
num = V3.num
EVROW = {r["account_id"]: r for r in V3.ev07_cache()["accounts"]}; EVIC = {r["account_id"]: r for r in V3.ev07_cache()["investigation_candidates"]}
OPS = set(V3.OPS); PART = list(V3.PART); AD99 = list(EVROW); CL = {r["account_id"]: r for r in V3.classify3()}
OPR = {r["account_id"]: r for r in V3.operating_profiles()}
RESID = {r["account_id"] for r in V3.reconcile_v3()["zero_action_differences"] if str(r.get("status", "")).startswith("residual")}
FRESH_NOTE = "evidence retrieved 2026-12-05 (v3); window to 2026-11-29"


def drafts_of(a):
    st = (V3.SC.get(a) or {}).get("steps") or {}
    m = re.search(r"saved status[^:]*: (\d+) \(Draft (\d+), Published (\d+)", (st.get("q") or {}).get("evidence") or "")
    if not m: return None, None, None
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


def manual_runs_tp(a):
    st = (V3.SC.get(a) or {}).get("steps") or {}
    m = re.search(r"runs=(\d+)", (st.get("t") or {}).get("evidence") or ""); return int(m.group(1)) if m else None


def real_facts(a):
    stage = "Operating" if a in OPS else "Adopting"; f = D.base(a, S.program_of(a) or "tm", stage); f["origin"] = "real"; f["name"] = V3.nm(a)
    f["restrictions"] = list(S.restrictions(a)); f["residual_unreconciled"] = a in RESID
    if stage == "Adopting":
        ad = V3.AD.get(a) or {}; e = EVROW.get(a); u = V3.UL.get(a); rm = ad.get("rm") or {}; act = ad.get("a") or [None] * 7; cl = CL.get(a); st = (V3.SC.get(a) or {}).get("steps") or {}
        if cl:
            h = cl["usage_health"]; f["health"] = {"state": "meets_threshold" if h.startswith("meeting") else "below_threshold", "note": h}
        else: f["health"] = {"state": "unknown", "note": "no user-level evidence; gap type %s" % V3.R[a].get("gap_type")}
        if u:
            f["access"].update(users=u["users"], role=u["users"] - u["without_project_role"], auth=u["authentication_observed_12w"], effective=u["effective_access_observed"], never_acted=u["never_acted"], close=u["close_1_to_14"], lapsed=u["qualified_then_lapsed"], acted_before=u["acted_before_window_only"],
                               single_user_work=sum(1 for x in V3.U78[a] if sum(x["w"]) > 0) == 1)
            us_ = V3.U78[a]; acted12 = lambda x: bool(x["last_a"] and x["last_a"] >= 20260907); authd = lambda x: bool(x["last_l"] and x["last_l"] >= 20260907)
            f["access"]["no_auth_no_action"] = sum(1 for x in us_ if x["role_n"] > 0 and not x["last_a"] and not authd(x)); f["access"]["auth_no_action"] = sum(1 for x in us_ if x["role_n"] > 0 and not x["last_a"] and authd(x))
            if u["qualified_then_lapsed"]:
                f["recovery"] = {"signal": True, "unresolved": True, "basis": "%s users reached the weekly mark earlier in the window and no longer do" % u["qualified_then_lapsed"]}
        n, dr, pb = drafts_of(a)
        if n is not None: f["assets"].update(manual_cases=n, drafts=dr, published=pb, drafts_verified_in_repo=True)
        f["execution"].update(results_available=bool((e and e["executions_12w"]) or rm.get("up")), uploaded_12w=rm.get("up"), manual_runs_tp=manual_runs_tp(a), executions_12w=e and e["executions_12w"], tp_started_12w=e and e["true_platform_started_executions_12w"])
        if e: f["execution"]["external_only"] = e["true_platform_started_executions_12w"] == 0
        rv = max([x or 0 for x in act[5:7]]) if ad else None
        seen12 = [((st.get(k) or {}).get("status")) for k in ("i", "j", "k")]
        f["review"].update(reviewers_4w=rv, reviewers_12w=(1 if "done" in seen12 else 0 if all(x == "missing" for x in seen12) else None))
        f["ai"]["hist_use"] = bool(act[0])
        if e:
            f["failure"].update(pattern=e["pattern"], criteria=(EVIC[a]["criteria"] if a in EVIC else []))
    else:
        o = {k: (v if k in ("last_exec_date", "has_alm", "has_github", "has_gitlab", "has_bitbucket", "has_ado") else num(v)) for k, v in V3.OP[a].items() if k != "account_id"}; r = V3.R[a]; da = (r.get("operating_flags") or {}).get("decline_assessment") or {}
        stt = da.get("state") or "unassessed"; f["health"] = {"state": stt, "note": da.get("why") or "", "engine_mode": r.get("mode")}
        if stt in ("decline", "investigate") or r.get("mode") == "Recover":
            f["recovery"] = {"signal": True, "unresolved": True, "basis": "%s (experimental decline rules, shadow: not approved)" % (da.get("why") or "mode Recover")}
        f["assets"].update(manual_cases=o["tc_manual_total"])
        tot = o["exec_tp_12w"] + o["exec_studio_12w"] + o["exec_kre_12w"]
        f["execution"].update(results_available=tot > 0, tp_started_12w=o["exec_tp_12w"], manual_runs_tp=o["exec_manual_12w"] > 0, sched_runs=o["sched_runs_12w"], uploaded_12w=o["uploaded_runs_12w"], external_only=o["exec_tp_12w"] == 0, executions_12w=tot)
        f["review"].update(reviewers_4w=max(o["rpt_viewers_4w"], o["dash_viewers_4w"], o["trends_viewers_4w"] if "trends_viewers_4w" in o else 0), reviewers_12w=max(o["rpt_viewers_12w"], o["dash_viewers_12w"], o["trends_viewers_12w"]), trends_viewers_12w=o["trends_viewers_12w"])
        f["integration"]["configured"] = any(str(o.get(k)).lower() == "true" for k in ("has_alm", "has_github", "has_gitlab", "has_bitbucket", "has_ado"))
        ac = V3.ACA.get(a) or {}; f["ai"]["hist_use"] = bool((ac.get("interact_katalon_ai") or {}).get("t12"))
    return f


def v3_decision(a):
    if a in CL: return CL[a]["decision"], "participation %s, objective %s" % (CL[a]["v3_primary"], CL[a]["intervention_objective_class"])
    if a in OPR: return OPR[a]["enriched_decision"], "engine mode %s, opportunity %s" % (OPR[a]["engine_mode"], OPR[a]["opportunity_type"])
    r = V3.R[a]; return r["need"], "v1 engine need %s, outcome %s" % (r["need"], r["outcome"])


def change_reason(a, v3d, rec):
    v2d = rec["decision"]
    if v3d == v2d: return None
    gs = [g for g in rec["guards_applied"]]
    if rec["recovery_signal"]["signal"] and rec["recovery_signal"]["unresolved"] and v2d == "Investigate" and v3d == "Monitor": return "recovery signal kept apart from the capability assessment (v3 cleared it when no capability opportunity was found)"
    if v2d == "Hold": return "restriction blocks outreach: " + "; ".join(rec["limits"] and a and [])
    if gs and v3d == "Develop" and v2d in ("Investigate", "Monitor"): return "guard: " + gs[0]["pattern"]
    if v3d == "Develop" and v2d == "Verify": return "a selection gate is Unknown: " + rec["decision_reason"][:140]
    if v3d == "Develop" and v2d == "Investigate": return "opportunity rests on a hypothesis: " + rec["decision_reason"][:140]
    if v3d == "Develop" and v2d == "Monitor": return "no actionable opportunity after the guards"
    if v3d == "Investigate" and v2d == "Develop": return "participation or capability opportunity is evidenced: " + rec["decision_reason"][:120]
    if v3d == "Investigate" and v2d == "Verify": return "unknown gate stated explicitly: " + rec["decision_reason"][:120]
    return "v2 rules: " + rec["decision_reason"][:140]


def run():
    ids = sorted(set(PART) | set(AD99) | OPS); rows = []
    for a in ids:
        f = real_facts(a); rec = D.decide(f); v3d, v3why = v3_decision(a)
        rec["populations"] = {"participation_78": a in set(PART), "adopting_ev07_99": a in set(AD99), "operating_80": a in OPS}
        rec["v3"] = {"decision": v3d, "basis": v3why}; rec["changed"] = v3d != rec["decision"]; rec["change_reason"] = change_reason(a, v3d, rec) if rec["changed"] else None
        rec["evidence_summary"] = {"health": f["health"], "assets": f["assets"], "execution": f["execution"], "review": f["review"], "access": f["access"], "failure": f["failure"], "watermark": FRESH_NOTE}
        rows.append(rec)
    cnt = lambda rs, k: dict(collections.Counter(r[k] for r in rs))
    ad = [r for r in rows if r["lifecycle_stage"] == "Adopting"]; op = [r for r in rows if r["lifecycle_stage"] == "Operating"]; pt = [r for r in rows if r["populations"]["participation_78"]]
    trans = collections.Counter((r["v3"]["decision"], r["decision"]) for r in rows)
    summ = {"populations": {"participation_78": len(pt), "adopting_ev07_99": len(ad), "operating_80": len(op), "union": len(rows), "participation_in_adopting_99": sum(1 for r in ad if r["populations"]["participation_78"]), "adopting_only_not_in_78": sum(1 for r in ad if not r["populations"]["participation_78"]), "operating_overlap_with_adopting": sum(1 for r in op if r["populations"]["adopting_ev07_99"])},
            "decisions": {"all": cnt(rows, "decision"), "participation_78": cnt(pt, "decision"), "adopting_99": cnt(ad, "decision"), "operating_80": cnt(op, "decision")},
            "objectives": {"adopting_99": cnt(ad, "objective"), "operating_80": cnt(op, "objective")},
            "selected_variants": dict(collections.Counter(r["selected"]["variant"] for r in rows if r["selected"])), "conditional_develop": sum(1 for r in rows if r["selected"] and r["selected"]["conditional"]),
            "guards_applied": dict(collections.Counter(g["pattern"] for r in rows for g in r["guards_applied"])), "recovery_signals_preserved": sum(1 for r in rows if r["recovery_signal"]["signal"] and r["recovery_signal"]["unresolved"] and r["decision"] != "Monitor"),
            "recovery_signals_total": sum(1 for r in rows if r["recovery_signal"]["signal"] and r["recovery_signal"]["unresolved"]),
            "changed_from_v3": sum(1 for r in rows if r["changed"]), "transitions": {"%s -> %s" % k: v for k, v in sorted(trans.items())},
            "release_eligible": sum(1 for r in rows if r["release_eligibility"]["eligible"]), "opportunity_types_not_selected": dict(collections.Counter(c["status"] for r in rows for c in r["candidates"]))}
    json.dump({"_meta": {"title": "Strategy v2 portfolio assessment (SHADOW, nothing sent)", "library": D.LIB["_meta"]["version"], "library_sha256": D.LIB["_meta"]["sha256"], "date": "2026-12-05", "denominator_note": "78 participation accounts are a subset of the 99 Adopting accounts; Operating (80) does not overlap Adopting; union 179"}, "summary": summ, "rows": rows}, open(os.path.join(LAT, "strategy_v2_portfolio.json"), "w"), indent=1, default=str)
    print(json.dumps(summ["populations"]), json.dumps(summ["decisions"]), json.dumps(summ["selected_variants"]), summ["changed_from_v3"], summ["recovery_signals_preserved"], "/", summ["recovery_signals_total"])
    return rows


if __name__ == "__main__":
    run()
