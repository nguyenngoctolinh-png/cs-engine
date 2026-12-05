#!/usr/bin/env python3
"""Full portfolio evaluation (Playbook sections 11 and 14), SHADOW. Evaluates every in-scope Adopting account and every True Automation / True Manual Operating account, persists one STRATEGY_DECISION per account to the real ledger
(idempotent), re-evaluates the Chapter 11 cases, builds synthetic mode scenarios with labelled evidence, and writes out/latest/strategy_portfolio.json (full) and out/latest/strategy_board.json (slim, for the board).
Readiness is four separate levels: Analysis Ready, Recommendation Ready, Content Ready, Send Eligible. Content Ready is never Send Eligible: nothing is authorized and release guards are not evaluated for production."""
import collections, datetime, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strategy_engine as S, strategy_flow as F, strategy_email as M, ops_ledger as OL
ROOT = S.ROOT; OUT = os.path.join(ROOT, "out", "latest")
FORBID = ("watu", "on-track", "on track", "stage", "health score", "ranking", "gap type", "member gap", "activity gap")
def content_check(path):
    """Content checks on every rendered email: length, verified link, action, reply line, no internal words, direction card in progressive, no milestone bar."""
    bad = []
    for k in ("success", "partial", "no_progress"):
        for e in path.get(k, []):
            if e.get("kind") == "hold": continue
            t = e["text"].lower()
            if e["words"] > 200: bad.append("%s: %d words" % (e["label"], e["words"]))
            if any(w in t for w in FORBID): bad.append("%s: internal word" % e["label"])
            if "reply to this email" not in t and not (e["kind"] == "pt_fu3" and "reply" in t): bad.append("%s: no reply line" % e["label"])
            if e["kind"] in ("initial", "progressive", "continue") and not e["links"]: bad.append("%s: no verified link" % e["label"])
            if e["kind"] in ("progressive", "continue", "initial") and not e["direction_card"]: bad.append("%s: no direction card" % e["label"])
            if "milestone" in t and "of 4" in t: bad.append("%s: onboarding milestone bar" % e["label"])
            if re.search(r"\S+@\S+\.\S+", e["text"]): bad.append("%s: address" % e["label"])
    return bad

def profile_display(aid):
    """Account fields for the right-hand drawer. Member addresses are never shown: roles and counts only."""
    ap = S.J("data", "account_profile.json").get(aid) or {}; pj = (S.J("data", "account_projects.json") or {}).get(aid); pj = pj if isinstance(pj, dict) else {}; acc = S.ctx()["acc"].get(aid) or {}
    ap = ap if isinstance(ap, dict) else {}; mem = [m for m in (ap.get("members") or []) if isinstance(m, dict)] if isinstance(ap.get("members"), list) else []
    roles = collections.Counter(m.get("account_role") or "unknown" for m in mem); pr = collections.Counter(r.get("role") or "unknown" for m in mem if isinstance(m.get("project_roles"), list) for r in m["project_roles"] if isinstance(r, dict))
    return {"account_id": aid, "name": acc.get("name") or ap.get("name"), "arr": (ap.get("arr") or {}).get("value"), "expiry": ((ap.get("expiry") or {}).get("value") or acc.get("subscription_end") or "")[:10] or None, "sku": ap.get("sku") or acc.get("sku"),
            "members": len(mem), "account_roles": dict(roles), "project_roles": dict(pr), "true_platform_projects": pj.get("first_projects") or [], "project_count": pj.get("project_count"), "licensed": ((S.ctx()["sc"].get(aid) or {}).get("licensed")), "purchased": ((S.ctx()["sc"].get(aid) or {}).get("purchased"))}

def tiles_for(aid):
    e = S.ctx()["scan"].get(aid) or {}; rm = e.get("rm") or {}; us = e.get("us") or []; t = []
    tot = (rm.get("m") or 0) + (rm.get("a") or 0) + (rm.get("up") or 0)
    if e and tot: t.append({"label": "test results in True Platform", "value": "{:,}".format(tot), "window": "last 12 weeks"})
    if us and us[0]: t.append({"label": "licensed users", "value": str(us[0]), "window": "today"})
    return t

def readiness(out, path, fresh, pt_hold=None):
    """Separate levels: Analysis, Participation Ready, Capability Ready (and Both), Recommendation Ready (either lane), Content Ready (every ready lane renders and passes the content checks), Send Eligible (never in shadow)."""
    sel = out.get("capability_selected") if "capability_selected" in out else out.get("selected"); bl = []; part = out.get("participation") or {}
    ana = bool(fresh and out["profile_ids"] > 0)
    if not ana: bl.append("evidence older than 168 hours or no profile")
    cap = bool(ana and (out.get("capability_outcome") or out["outcome"]) == "Recommend" and sel)
    pt = bool(ana and part.get("state") == "ready")
    rec = cap or pt
    if not rec: bl.append("no recommendation: %s" % ((part.get("why") if part.get("state") == "verify" else None) or out["outcome_reason"] or out["outcome"])[:120])
    ok = bool(path and not content_check(path)) if (rec and path) else False
    if pt and pt_hold: ok = False; bl.append("participation content held: %s" % pt_hold[:90])
    elif rec and not ok: bl.append("content not buildable or failed the content checks")
    return {"analysis_ready": ana, "participation_ready": pt, "capability_ready": cap, "both_ready": pt and cap, "recommendation_ready": rec, "content_ready": ok, "send_eligible": False, "blockers": bl + ["send: shadow mode, no production authorization, release guards not evaluated for production"]}

def ledger_view(o):
    """The journey is keyed on one selected position. Participation first: it is recorded as the pseudo-strategy PT at position P1 in the same journey and ledger; the capability stays in the snapshot as capability_selected."""
    if o.get("stage") != "Adopting" or (o.get("participation") or {}).get("state") != "ready": return o
    op = o["participation"]["opportunity"]
    pt = {"strategy": "PT", "strategy_name": "Participation Development", "entry_step": "P1", "bundle": None, "capability_next": (o.get("capability_selected") or {}).get("strategy"), "primary_feature": None, "supporting_features": [], "customer_objective": op.get("title"), "target_roles": None, "expected_behavior": op.get("expected_behavior"),
          "participation_kind": op["kind"], "progression_conditions": {"advance": "a licensed teammate starts real work", "continue": "partial progress", "follow_up": "reliable no progress: FU1 barrier, FU2 value, FU3 intent", "hold": "evidence unknown or a restriction appears", "close": "Operating reached, cap or deadline"}}
    return dict(o, outcome="Recommend", outcome_reason="participation: " + (o["participation"].get("why") or ""), selected=pt, candidates=[{"strategy": "PT", "name": "Participation Development", "status": "eligible", "reasons": [], "entry_step": "P1", "step_states": {"P1": "not_started"}}] + (o.get("candidates") or []))

CASES = {
 "1005214": {"label": "Momentum", "family": "adopting", "expect": "AS04 participation-first using existing results; verify access and roles", "want": ["AS04"]},
 "1290458": {"label": "Merchants Fleet", "family": "adopting", "expect": "Compare AS02 scheduling with AS04; external scheduling and cadence are unknown", "want": ["AS02", "AS04"]},
 "1720444": {"label": "Cityway", "family": "adopting", "expect": "AS07 only if release scope is shared; AS04 as the alternative", "want": ["AS07", "AS04"]},
 "1675257": {"label": "Account 1675257", "family": "adopting", "expect": "Investigate test readiness; do not force a recommendation", "want": []},
 "1293947": {"label": "Operating 1293947", "family": "operating", "expect": "Colour worsened (supporting evidence only). Recover needs a decline rule; a small population stays Unassessed", "want": ["Recover", "Unassessed"]},
 "1685894": {"label": "Operating 1685894", "family": "operating", "expect": "Colour worsened (supporting evidence only). Recover needs a decline rule; a small population stays Unassessed", "want": ["Recover", "Unassessed"]},
 "1398402": {"label": "Operating 1398402", "family": "operating", "expect": "Newly Operating: stability monitoring. Sustain is claimed only with a stable observed window, otherwise Unassessed", "want": ["Sustain", "Unassessed", "Watch", "Deepen"]},
}
def cases(rows):
    out = []; by = {r["account_id"]: r for r in rows}
    for aid, c in CASES.items():
        r = by.get(aid)
        if not r: out.append({"account_id": aid, "label": c["label"], "expected": c["expect"], "found": False, "note": "Not in the current evaluated portfolio (not in scope, not found, or program not supported): not asserted"}); continue
        cand = {x["strategy"]: x["status"] for x in r["candidates"]}
        if c["family"] == "operating": ok = r["mode"] in c["want"]; seen = "mode %s, outcome %s, colour change %s, newly Operating %s" % (r["mode"], r["outcome"], bool((r.get("operating_flags") or {}).get("colour_change")), bool((r.get("operating_flags") or {}).get("newly_operating")))
        else:
            ok = all(cand.get(w) not in (None, "excluded") for w in c["want"]) if c["want"] else r["outcome"] in ("Investigate", "Verify", "No Recommendation")
            seen = "outcome %s, selected %s, candidates %s" % (r["outcome"], (r.get("selected") or {}).get("strategy"), ", ".join("%s %s" % (k, cand[k]) for k in c["want"] if k in cand) or "none of the expected strategies")
        out.append({"account_id": aid, "label": c["label"], "family": c["family"], "expected": c["expect"], "found": True, "engine": seen, "consistent_with_playbook": ok, "readiness": r["readiness"], "note": "Re-evaluated on current evidence; not asserted send eligible. Revalidate every source fact before any customer-facing content."})
    return out

SYN = [
 {"id": "SYN-MG", "title": "Member Gap: invite more of the team into an existing workflow", "group": "Adopting Member Gap", "pl": "tm", "strat": "AS04", "start": "S1", "gap": "MEMBER_GAP",
  "tiles": [{"label": "test results in True Platform", "value": "2,400", "window": "last 12 weeks"}, {"label": "licensed users", "value": "6", "window": "today"}], "sentence": "2,400 test results in True Platform over the last 12 weeks",
  "assume": "Evidence constructed. Participation need assumed assessed; access and roles assumed verified."},
 {"id": "SYN-AG", "title": "Activity Gap: deepen a workflow already in use", "group": "Adopting Activity Gap", "pl": "ta", "strat": "AS02", "start": "S3", "gap": "ACTIVITY_GAP",
  "tiles": [{"label": "automated runs in True Platform", "value": "310", "window": "last 12 weeks"}, {"label": "licensed users", "value": "8", "window": "today"}], "sentence": "310 automated runs in True Platform over the last 12 weeks",
  "assume": "Evidence constructed. Steps S1 and S2 assumed completed by independent evidence, so the journey starts at S3 (skip)."},
 {"id": "SYN-OP-OPT", "title": "Operating Optimize: improve an existing workflow", "group": "Operating", "pl": "tm", "strat": "AS03", "start": "S1", "gap": None,
  "tiles": [{"label": "manual test cases", "value": "180", "window": "today"}], "sentence": "180 manual test cases in True Platform",
  "assume": "Evidence constructed. Avoidable effort assumed observed (repeated steps across many cases); Operating feature-level evidence does not exist today."},
 {"id": "SYN-OP-DEEP", "title": "Operating Deepen: extend an established capability", "group": "Operating", "pl": "ta", "strat": "AS04", "start": "S2", "gap": None,
  "tiles": [{"label": "automated runs in True Platform", "value": "1,150", "window": "last 12 weeks"}], "sentence": "1,150 automated runs in True Platform over the last 12 weeks",
  "assume": "Evidence constructed. Review of individual results assumed completed (S1), so the journey starts at S2."},
 {"id": "SYN-OP-EXP", "title": "Operating Expand: use an entitled adjacent capability", "group": "Operating", "pl": "ta", "strat": "AS10", "start": "S1", "gap": None,
  "tiles": [{"label": "automated runs in True Platform", "value": "820", "window": "last 12 weeks"}], "sentence": "820 automated runs in True Platform over the last 12 weeks",
  "assume": "Evidence constructed. Adjacent need and TestCloud entitlement assumed verified on the admin page. Commercial opportunity is handled separately by the account manager."},
 {"id": "SYN-OP-REC", "title": "Operating Recover: investigate first, then offer enablement", "group": "Operating", "pl": "ta", "strat": "AS05", "start": "S1", "gap": None, "recovery": True,
  "tiles": [], "sentence": None, "assume": "Evidence constructed. A colour decline opened an investigation; support and replies were checked and a barrier was named. No email is sent before that."},
 {"id": "SYN-OP-SUS", "title": "Operating Sustain: monitor only", "group": "Operating", "pl": "ta", "strat": None, "start": None, "gap": None, "monitor": True, "tiles": [], "sentence": None,
  "assume": "Evidence constructed. Stable workflow and no concrete opportunity: Monitor Only, no mandatory email. Newly Operating is a monitoring flag, not a stage."},
]
def synthetic():
    out = []
    for s in SYN:
        d = {"id": s["id"], "title": s["title"], "group": s["group"], "origin": "SYNTHETIC", "assumptions": s["assume"], "paths": None, "monitor": bool(s.get("monitor"))}
        if s.get("monitor"): d["note"] = "No email. Weekly evaluation continues; a colour change, a verified opportunity or a new capability would wake the journey."
        elif s.get("recovery"):
            f = M.step_features(s["strat"], s["start"], s["pl"])[0]
            e1 = M.render("recovery", {"primary": f, "account": "Your team", "greeting": "team", "synthetic": True, "why_now": "Whenever your team is ready, here is a short guide that may save time after the recent change.", "decides": "Next step depends on the investigation result and on completion evidence."}); e1["label"] = "Email 1 · Recovery Guidance"
            nop = [e1]; e2 = M.render("fu1", {"primary": f, "account": "Your team", "greeting": "team", "synthetic": True, "prev": f, "decides": M.DECIDES}); e2["label"] = "Email 2 · FU1 Barrier Discovery"; nop.append(e2)
            d["paths"] = {"success": [e1], "partial": [e1], "no_progress": nop, "note": "Recovery follows the investigation. The success path ends once recovery is evidenced."}
        else: d["paths"] = M.path(None, s["pl"], s["tiles"], s["sentence"], "Your team", True, start=s["start"], strat=s["strat"], gap_type=s["gap"])
        if d["paths"]: d["content_issues"] = content_check(d["paths"])
        out.append(d)
    return out

def lanes(rs):
    """Adopting lane report (separate, with overlap). Verify / Investigate / Monitor are the overall outcome of accounts with no ready lane."""
    pt = {r["account_id"] for r in rs if r["readiness"]["participation_ready"]}; cp = {r["account_id"] for r in rs if r["readiness"]["capability_ready"]}; rec = pt | cp
    rest = [r for r in rs if r["account_id"] not in rec]; oc = collections.Counter(r.get("overall_outcome") or r["outcome"] for r in rest)
    return {"participation_ready": len(pt), "capability_ready": len(cp), "both_ready": len(pt & cp), "participation_only": len(pt - cp), "capability_only": len(cp - pt), "either": len(rec), "verify": oc.get("Verify", 0), "investigate": oc.get("Investigate", 0), "monitor": oc.get("No Recommendation", 0),
            "content_ready": sum(1 for r in rs if r["readiness"]["content_ready"]), "send_eligible": 0, "intervention": dict(collections.Counter(r.get("intervention") for r in rs))}
def _renum(e, k):
    e = dict(e); e["label"] = re.sub(r"Email (\d+)", lambda m: "Email %d" % (int(m.group(1)) + k), e.get("label", "")); return e
def combine_paths(pt, cap):
    """Participation first. Progressive (success/partial) steps exist only when a next capability lane exists; participation alone gets the initial email and the follow-up path."""
    if pt and not cap: return {"success": [pt[0]], "partial": [pt[0]], "no_progress": pt, "strategy": "PT", "start": "P1", "lane": "Participation", "note": "Participation lane: initial and follow-ups only. No progressive path: no verified next capability lane."}
    if pt and cap:
        return {"success": [pt[0]] + [_renum(e, 1) for e in cap["success"]], "partial": [pt[0]] + [_renum(e, 1) for e in cap["partial"]], "no_progress": pt, "strategy": cap.get("strategy"), "start": cap.get("start"), "lane": "Participation then Capability", "note": "Participation first; the capability lane follows on completion evidence."}
    return cap

def run(persist=True):
    C = S.ctx(); now = OL.now_iso(); scan_date = C["scan_meta"]["date"]; age_h = (datetime.datetime.fromisoformat(now) - datetime.datetime.fromisoformat(scan_date + "T00:00:00")).total_seconds() / 3600
    fresh = age_h <= S.J("programs", "ops_guards.json")["source_policies"]["usage_evidence"]["max_age_hours"]
    L = OL.Ledger(OL.REAL, "real") if persist else None; rows = []; full = []
    ad = [a for a, r in C["adv"].items() if r.get("in_scope")]; opx = [a for a, v in C["acc"].items() if (v.get("stage") or "").upper() == "OPERATING" and S.program_of(a) in ("ta", "tm")]
    for fam, ids in (("Adopting", ad), ("Operating", opx)):
        for aid in ids:
            o, prof = S.decide_adopting(aid) if fam == "Adopting" else S.decide_operating(aid)
            if o is None: continue
            pl = prof["program"]; path = None
            cap_path = pt_em = pt_hold = None
            if o["outcome"] == "Recommend" and o.get("selected"):
                cap_path = M.path(o, pl, tiles_for(aid), (tiles_for(aid) and ("%s %s in True Platform over the last 12 weeks" % (tiles_for(aid)[0]["value"], tiles_for(aid)[0]["label"].replace("test results in True Platform", "test results")))) or None, (C["acc"][aid].get("name") or aid))
            if (o.get("participation") or {}).get("state") == "ready":
                pt_em, pt_hold = M.pt_emails(aid, C["acc"][aid].get("name") or aid)
            path = combine_paths(pt_em, cap_path)
            rd = readiness(o, path, fresh, pt_hold)
            rec = {"persisted": None}
            if persist:
                r = F.persist(L, ledger_view(o), now, scan_date, False); rec = {"journey_id": r["journey_id"], "record": r["rec_id"], "version": r["version"], "duplicate": r["duplicate"], "progression": r["progression"]}
            row = dict(o, account=profile_display(aid), readiness=rd, record=rec, paths_built=bool(path), content_issues=content_check(path) if path else [])
            row.pop("versions", None); full.append(dict(row, versions=o["versions"], profile=prof["observations"], unknown=prof["unknown"], paths=path)); rows.append(row)
    ad_rows = [r for r in rows if r["stage"] == "Adopting"]; op_rows = [r for r in rows if r["stage"] == "Operating"]
    cnt = lambda rs, k: dict(collections.Counter(r[k] for r in rs))
    rd_count = {k: sum(1 for r in rows if r["readiness"][k]) for k in ("analysis_ready", "participation_ready", "capability_ready", "both_ready", "recommendation_ready", "content_ready", "send_eligible")}
    base = {"adopting_in_scope": {"baseline": 109, "evaluated": len(ad_rows), "note": "109 was the earlier advisor population (91 Member, 8 Activity, 10 out of scope). The current scan has %d in scope; the rest are out of scope." % len(ad_rows)},
            "gap_types": cnt(ad_rows, "gap_type"), "operating": {"baseline": 80, "evaluated": len(op_rows)}}
    cs = cases(rows); syn = synthetic()
    summary = {"date": now[:10], "scan_date": scan_date, "evidence_age_hours": round(age_h, 1), "fresh": fresh, "adopting": {"accounts": len(ad_rows), "outcomes": cnt(ad_rows, "outcome"), "need": cnt(ad_rows, "need"), "selected_strategy": dict(collections.Counter((r["selected"] or {}).get("strategy") for r in ad_rows if r["selected"]))},
               "operating": {"accounts": len(op_rows), "modes": cnt(op_rows, "mode"), "outcomes": cnt(op_rows, "outcome")}, "readiness": rd_count, "lanes": lanes(ad_rows), "reconciliation": base,
               "limitations": ["Feature-level completion is unknown for most account and feature pairs, so most Adopting accounts are Verify or Investigate", "Operating feature-level usage does not exist: Optimize and Expand are not selected from real data", "AI settings and TestCloud add-ons need the admin page", "Ranking weights are experimental and not approved"],
               "progression_counts": dict(collections.Counter(r["record"]["progression"]["action"] for r in rows if r["record"].get("progression"))), "versions": C["versions"]}
    json.dump({"_meta": {"title": "Strategy portfolio evaluation (SHADOW, nothing sent)", "date": now[:10]}, "summary": summary, "rows": full, "cases": cs, "synthetic": syn}, open(os.path.join(OUT, "strategy_portfolio.json"), "w"), indent=1, default=str)
    slim = []
    for r in rows:
        slim.append({k: r[k] for k in ("account_id", "stage", "gap_type", "mode", "need", "need_reason", "outcome", "outcome_reason", "selected", "rejected", "missing_evidence", "workflows", "readiness", "record", "account", "operating_flags", "limitations", "content_issues", "participation", "intervention", "overall_outcome", "capability_outcome") if k in r})
        slim[-1]["candidates"] = [{k: c[k] for k in ("strategy", "name", "status", "reasons", "entry_step", "score") if k in c} for c in r["candidates"]]
        slim[-1]["paths"] = next((x["paths"] for x in full if x["account_id"] == r["account_id"]), None)
    reg = S.J("out", "latest", "strategy_validation.json")
    _bp = os.path.join(OUT, "strategy_board.json"); _old_audit = (json.load(open(_bp)).get("audit") if os.path.exists(_bp) else None)
    json.dump({"audit": _old_audit, "summary": summary, "rows": slim, "cases": cs, "synthetic": syn, "validation": reg["summary"], "reconciliation": {"by_status": S.J("out", "latest", "strategy_reconciliation.json")["_meta"]["by_status"]} if os.path.exists(os.path.join(OUT, "strategy_reconciliation.json")) else None,
               "scenarios": S.J("out", "latest", "strategy_scenarios.json") if os.path.exists(os.path.join(OUT, "strategy_scenarios.json")) else None}, open(os.path.join(OUT, "strategy_board.json"), "w"), default=str)
    print(json.dumps({"adopting": summary["adopting"], "operating": summary["operating"], "readiness": rd_count, "progression": summary["progression_counts"], "cases": [(c["account_id"], c.get("consistent_with_playbook")) for c in cs]}, default=str))
    return 0
if __name__ == "__main__": sys.exit(run(persist="--no-persist" not in sys.argv))
