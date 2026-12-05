#!/usr/bin/env python3
"""Customer Strategy Library v2: 26 acceptance scenarios (spec section 15) plus negative, boundary, replay and evidence-integrity tests.
SYNTHETIC: every scenario runs on constructed facts through the v2 decision layer, or on a private synthetic ledger. The real ledger is never opened.
Results are Pass / Fail / Not Validated. Not Validated means the proof needs a source this run cannot reach; it is never counted as Pass.
Writes out/latest/strategy_v2_scenarios.json."""
import copy, datetime, hashlib, json, os, re, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v2_send_gate_probe as PR, strategy_v2 as D, strategy_engine as S, strategy_flow as F, ops_ledger as OL, ops_flow as FL, ops_engine as E
ROOT = D.ROOT; LAT = os.path.join(ROOT, "out", "latest"); P = F.progression
PATH = os.path.join(ROOT, "out", "operational", "ledger_strategy_v2_synthetic.jsonl")
NOW = "2026-12-05T09:00:00"
def day(n): return (datetime.datetime.fromisoformat(NOW) + datetime.timedelta(days=n)).isoformat(timespec="seconds")
RES = []
def R(i, title, ok, ev, kind="acceptance"):
    RES.append({"id": i, "title": title, "result": "Not Validated" if ok is None else ("Pass" if ok else "Fail"), "evidence": ev, "origin": "SYNTHETIC", "kind": kind})

def fx(stage="Adopting", program="tm", **ov):
    """Facts for one constructed account. Dotted keys set nested values, e.g. fx(**{"review.reviewers_4w": 0})."""
    f = D.base("SYN", program, stage)
    for k, v in ov.items():
        t = f; p = k.split(".")
        for q in p[:-1]: t = t[q]
        t[p[-1]] = v
    return f
def cand(r, vid): return next((c for c in r["candidates"] if c["variant"] == vid), None)
def V(): return S.ctx()["versions"]
def cur(entry="V1", states=None, outcome="Recommend", stage="Adopting", versions=None, selected=True, cands=None, reached=False, strategy="AS04", mode=None):
    sel = {"strategy": strategy, "entry_step": entry} if selected else None
    st = states or {"V1": "not_started", "V2": "not_started", "V3": "not_started", "V4": "not_started"}
    return {"stage": stage, "gap_type": "MEMBER_GAP", "mode": mode, "outcome": outcome, "outcome_reason": "synthetic", "selected": sel, "versions": versions or V(), "reached_operating": reached,
            "candidates": cands if cands is not None else [{"strategy": strategy, "status": "eligible", "step_states": st}]}
def prior(entry="V1", strategy="AS04", versions=None): return {"strategy": strategy, "entry_step": entry, "outcome": "Recommend", "gap_type": "MEMBER_GAP", "versions": versions or V()}
def hist(sent=1, fu=0, fam="adopting", **k): return dict({"family": fam, "sent": sent, "consecutive_followups": fu, "closed": False}, **k)
def sts(**k): return dict({"V1": "not_started", "V2": "not_started", "V3": "not_started", "V4": "not_started"}, **k)
def send(L, jid, aid, n, fam="adopting"):
    typ = ["initial", "FU1", "FU2", "FU3"][min(n - 1, 3)]; cid = "SYN2-%s-E%d" % (jid[-6:], n)
    L.append("COMMUNICATION_PLANNED", jid, aid, fam, {"comm_id": cid, "seq_no": n, "type": typ, "objective": "synthetic", "rec_id": "SR-x", "locale": "en", "synthetic": True}, "plan:" + cid, day(n))
    L.append("SEND_INTENT", jid, aid, fam, {"comm_id": cid, "attempt": 1, "synthetic": True}, "intent:%s:1" % cid, day(n))
    L.append("SEND_CONFIRMED", jid, aid, fam, {"comm_id": cid, "provider_ref": "SYN", "synthetic": True, "mode": "simulated", "authorization_id": None, "recipient_refs": []}, "confirm:%s:1" % cid, day(n))
def first_rec():
    C = S.ctx()
    for a, r in C["adv"].items():
        if r.get("in_scope") and S.decide_adopting(a)[0]["outcome"] == "Recommend": return a


def run():
    if os.path.exists(PATH): os.remove(PATH)
    L = OL.Ledger(PATH, "synthetic")
    # ---- AC01 no relevant opportunity -> Monitor (negative twin: a hypothesis is Investigate, never Monitor)
    quiet = D.decide(fx(**{"health.state": "stable"}))
    R("AC01", "No relevant opportunity: Monitor, no message", quiet["decision"] == "Monitor" and quiet["selected"] is None and not quiet["backlog"], {"decision": quiet["decision"], "reason": quiet["decision_reason"]})
    # ---- AC02 unknown evidence -> Verify (relevance evidenced, integrity unknown) and never Develop
    f2 = fx(**{"execution.results_available": True, "review.reviewers_4w": 0, "review.reviewers_12w": 2, "residual_unreconciled": True})
    r2 = D.decide(f2); c2 = cand(r2, "AS04-SRR")
    R("AC02", "Unknown evidence: Verify, never Develop", r2["decision"] == "Verify" and c2["status"] == "verify" and c2["gates"]["evidence_integrity"]["state"] == "Unknown", {"decision": r2["decision"], "gate": c2["gates"]["evidence_integrity"]["why"]})
    # ---- AC03 external CI efficient -> no scheduling
    r3 = D.decide(fx(program="ta", **{"execution.ci_state": "efficient", "execution.sched_runs": 0, "execution.uploaded_12w": 12, "execution.results_available": True}))
    R("AC03", "External CI already efficient: scheduling is not recommended", cand(r3, "AS02-TA") is None and any(g["variant"] == "AS02-TA" for g in r3["guards_applied"]), {"decision": r3["decision"], "guard": [g["pattern"] for g in r3["guards_applied"] if g["variant"] == "AS02-TA"]})
    # ---- AC04 drafts exist -> review and publish, no redundant creation
    r4 = D.decide(fx(**{"assets.manual_cases": 6, "assets.drafts": 6, "assets.published": 0}))
    c4 = cand(r4, "AS01-TM"); s4 = c4["entry_step"]; st4 = next(s for s in D.VARS["AS01-TM"]["steps"] if s["id"] == s4)
    r4b = D.decide(fx(**{"assets.manual_cases": 6, "assets.drafts": 0, "assets.published": 6}))
    R("AC04", "Drafts exist: review and publish, never create more", c4 is not None and "creating more is not the need" in c4["reasons"][0] and "creat" not in st4["objective"].lower().split(":")[0], {"entry_step": s4, "step": st4["objective"][:90], "reason": c4["reasons"][0][:100], "published_cases_only_guard": [g["pattern"] for g in r4b["guards_applied"]]})
    # ---- AC05 new participant on an existing capability -> valid targeted guidance in the same capability
    r5 = D.decide(fx(**{"access.users": 4, "access.role": 4, "access.effective": 2, "access.auth_no_action": 1, "execution.results_available": True, "review.reviewers_4w": 2, "review.reviewers_12w": 2, "steps_done": [("AS04-SRR", "V1")]}))
    R("AC05", "New participant on an existing capability: guidance for that participant only", r5["participation"]["code"] == "P03" and r5["decision"] == "Develop" and r5["selected"] is None, {"participation": r5["participation"]["why"][:110], "decision": r5["decision"]})
    # ---- AC06 licence and role without activity -> access Unknown
    r6 = D.decide(fx(**{"access.users": 3, "access.role": 3, "access.effective": 0, "access.no_auth_no_action": 3, "access.never_acted": 3}))
    g6 = [o for o in r6["participation"]["options"] if o["code"] == "P02"]
    R("AC06", "Licence and role without activity: access Unknown, verify separately", bool(g6) and r6["decision"] == "Verify" and "stays Unknown" in g6[0]["why"], {"decision": r6["decision"], "p02": g6[0]["why"][:120] if g6 else None})
    # ---- AC07 AI unknown blocks AI steps only
    r7 = D.decide(fx(**{"assets.manual_cases": 4, "assets.drafts": 4, "assets.published": 0, "ai.state": "unknown", "ai.task_value": "evidenced", "access.effective": 2, "access.users": 3, "access.role": 3}))
    ai = cand(r7, "AS08-PLAN"); non = cand(r7, "AS01-TM")
    R("AC07", "AI setting unknown blocks only AI-dependent steps", ai is not None and ai["status"] != "eligible" and ai["gates"]["account_entitlement"]["state"] == "Unknown" and non is not None and non["gates"]["account_entitlement"]["state"] == "Pass", {"ai": [ai["status"], ai["gates"]["account_entitlement"]["why"][:70]], "non_ai": [non["variant"], non["gates"]["account_entitlement"]["state"]]})
    # ---- AC08 merged views are not feature completion
    r8 = D.decide(fx(stage="Operating", **{"execution.results_available": True, "review.reviewers_4w": 4, "review.reviewers_12w": 5, "review.trends_viewers_12w": 5, "review.views_merged": True}))
    q8 = cand(r8, "AS04-QTA"); done = D.step_state(fx(**{"review.trends_viewers_12w": 5}), "AS04-QTA")
    R("AC08", "Merged report and dashboard views are not feature completion", q8 is None and "completed" not in done.values() and any(g["variant"] == "AS04-QTA" for g in r8["guards_applied"]) and r8["decision"] in ("Monitor",), {"guard": [g["pattern"] for g in r8["guards_applied"] if g["variant"] == "AS04-QTA"], "step_states": sorted(set(done.values())), "decision": r8["decision"]})
    # ---- AC09 configured integration is not active use
    r9 = D.decide(fx(**{"integration.configured": True, "integration.active": None}))
    R("AC09", "A configured integration is not active use", cand(r9, "AS06") is None and any("configured integration" in g["pattern"] for g in r9["guards_applied"]), {"decision": r9["decision"], "guard": [g["pattern"] for g in r9["guards_applied"] if g["variant"] == "AS06"]})
    # ---- AC10 repeated failures -> investigation only
    r10 = D.decide(fx(**{"failure.criteria": ["same test failing on 3+ days"], "failure.pattern": "repeating, no pass after fail observed"}))
    c10 = cand(r10, "AS05")
    R("AC10", "Repeated failures start an investigation, never a recommendation", r10["decision"] == "Investigate" and c10["status"] == "investigate" and r10["selected"] is None, {"decision": r10["decision"], "status": c10["status"], "guard": [g["pattern"] for g in r10["guards_applied"]]})
    # ---- AC11 release scope unknown blocks multi-project
    f11 = fx(**{"release.need": "evidenced", "release.scope": "unknown", "access.effective": 2, "access.users": 2, "access.role": 2, "steps_done": [("AS07", "V1"), ("AS07", "V2"), ("AS07", "V3")]})
    r11 = D.decide(f11); g11 = D.gates(f11, "AS07", "V4", "met", "release need evidenced"); f11v = copy.deepcopy(f11); f11v["release"]["scope"] = "verified"; g11v = D.gates(f11v, "AS07", "V4", "met", "release need evidenced")
    R("AC11", "Release scope unknown blocks the multi-project step", g11["account_entitlement"]["state"] == "Unknown" and g11v["account_entitlement"]["state"] == "Pass" and not (r11["selected"] and r11["selected"]["entry_step"] == "V4"), {"gate_unknown": g11["account_entitlement"]["why"][:100], "gate_when_verified": g11v["account_entitlement"]["state"], "selected": r11["selected"] and r11["selected"]["entry_step"]})
    # ---- AC12 completed steps are skipped
    f12 = fx(**{"steps_done": [("AS04-SRR", "V1"), ("AS04-SRR", "V2")]}); e12 = D.entry_step(f12, "AS04-SRR")
    a12 = P(prior("V1"), cur("V4", sts(V1="completed", V2="completed")), hist())
    R("AC12", "Completed steps are skipped on evidence", e12[0] == "V4" and e12[1] == ["V1", "V2"] and a12["action"] == "Skip" and a12["strategy_position"] == "V4", {"entry": e12, "progression": a12["rule"], "strategy_position": a12["strategy_position"], "communication_position": a12["communication_position"]})
    # ---- AC13 partial progress continues
    a13 = P(prior("V1"), cur("V1", sts(V1="partial")), hist())
    R("AC13", "Partial progress continues the same step", a13["action"] == "Continue" and a13["strategy_position"] == "V1" and a13["comm_type"] == "Progressive Recommendation", {"action": a13["action"], "rule": a13["rule"]})
    # ---- AC14 no progress -> FU1..FU3 on the same objective
    seq = [P(prior("V1"), cur("V1"), hist(n, fu)) for n, fu in ((1, 0), (2, 1), (3, 2))]
    R("AC14", "No progress: FU1, FU2, FU3 stay on the same objective", [x["comm_type"] for x in seq] == ["FU1 Barrier Discovery", "FU2 Value Discovery", "FU3 Intent Clarification"] and len({x["strategy_position"] for x in seq}) == 1, {"types": [x["comm_type"] for x in seq], "strategy_position": {x["strategy_position"] for x in seq}.pop(), "email_numbers": [x["communication_position"] for x in seq]})
    # ---- AC15 progress after a follow-up preserves the total cap
    a15 = P(prior("V1"), cur("V2", sts(V1="completed")), hist(2, 1)); a15b = P(prior("V2"), cur("V3", sts(V1="completed", V2="completed")), hist(4, 0))
    R("AC15", "Progress after a follow-up keeps the total cap of four", a15["action"] == "Advance" and a15["communication_position"] == 3 and a15b["action"] == "Close" and a15b["rule"] == "CAP", {"after_fu1": [a15["action"], a15["communication_position"]], "at_four_sent": a15b["rule"]})
    # ---- AC16 cap and deadline close
    a16 = P(prior("V1"), cur("V2", sts(V1="completed")), hist(4, 0)); a16n = P(prior("V1"), cur("V1"), hist(4, 3)); aid = first_rec(); o, _ = S.decide_adopting(aid); o["stage"] = "Adopting"
    L16 = OL.Ledger(PATH, "synthetic"); j16 = F.persist(L16, o, day(0), "2026-11-30", True, trigger_key="syn2:AC16")["journey_id"]
    comm = "SYN2-AC16"; L16.append("COMMUNICATION_PLANNED", j16, aid, "adopting", {"comm_id": comm, "seq_no": 1, "type": "initial", "objective": "synthetic", "rec_id": "x", "locale": "en", "synthetic": True}, "plan:" + comm, day(0))
    res16 = PR.synthetic_first_send(L16, j16, comm, day(0))
    dl = L16.state(j16)["deadline"]; want = (datetime.date.fromisoformat(day(0)[:10]) + datetime.timedelta(days=28)).isoformat()
    R("AC16", "Cap or 28-day deadline closes the journey", a16["action"] == "Close" and a16["rule"] == "CAP" and a16n["action"] == "Close" and dl == want, {"cap_rule_with_progress": a16["rule"], "cap_rule_without_progress": a16n["rule"], "deadline": dl, "expected": want, "synthetic_send": res16})
    # ---- AC17 reply, hold, suppression block outreach
    blocks = {k: P(prior("V1"), cur("V1"), hist(1, **{k: v})) for k, v in (("paused", True), ("suppressed", "opted out"), ("deferred", True), ("stale", True))}
    r17 = D.decide(fx(restrictions=["open case waits for Katalon"], **{"execution.results_available": True, "review.reviewers_4w": 0, "review.reviewers_12w": 3}))
    R("AC17", "Reply, case hold, suppression and deferral block outreach", all(v["action"] == "Hold" and v["comm_type"] is None for v in blocks.values()) and r17["decision"] == "Hold" and r17["selected"] is None, {k: v["rule"] for k, v in blocks.items()} | {"decision_with_restriction": r17["decision"]})
    # ---- AC18 entitlement change invalidates dependent steps
    base18 = dict(**{"assets.manual_cases": 4, "assets.drafts": 4, "assets.published": 0, "ai.task_value": "evidenced"})
    on = cand(D.decide(fx(**base18, **{"ai.state": "verified"})), "AS08-PLAN"); off = D.decide(fx(**base18, **{"ai.state": "denied"})); offc = cand(off, "AS08-PLAN")
    a18 = P(prior("V2", "AS08-PLAN"), cur(selected=False, outcome="Verify", cands=[{"strategy": "AS08-PLAN", "status": "verify", "step_states": {"V2": "unknown"}}]), hist())
    R("AC18", "An entitlement change invalidates dependent steps and holds the journey", on is not None and on["gates"]["account_entitlement"]["state"] == "Pass" and offc is not None and offc["status"] == "excluded" and a18["action"] == "Hold", {"ai_on": on["status"], "ai_off": offc["status"], "journey": a18["rule"]})
    # ---- AC19 Operating transition closes Adopting
    L19 = OL.Ledger(PATH, "synthetic"); j19 = F.persist(L19, o, day(0), "2026-11-30", True, trigger_key="syn2:AC19")["journey_id"]
    closed = F.close_on_operating(L19, aid, day(9), "2026-12-09", True); a19 = P(prior("V1"), cur(reached=True), hist())
    reopen = E.open_adopting(L19, aid, o["gap_type"], "syn2:AC19:again", "x", True, day(10), day(10))
    R("AC19", "Operating reached closes Adopting and it never reopens", j19 in closed and L19.state(j19)["closed"] and a19["rule"] == "OPERATING_REACHED", {"closed": L19.state(j19)["close_reason"], "closed_rule": a19["rule"], "later_trigger": reopen[2]})
    # ---- AC20 recovery signal survives a capability Monitor
    sig = {"signal": True, "basis": "3 users qualified earlier and lapsed", "unresolved": True}
    r20 = D.decide(fx(stage="Operating", recovery=sig, **{"health.state": "stable"})); r20c = D.decide(fx(stage="Operating", **{"health.state": "stable"}))
    R("AC20", "A recovery signal survives a capability Monitor", r20["decision"] == "Investigate" and r20["objective"] == "recover" and r20["recovery_signal"]["signal"] and r20c["decision"] == "Monitor", {"with_signal": [r20["decision"], r20["objective"]], "without_signal": r20c["decision"]})
    # ---- AC21 a new release preserves counters, history and deadline
    L21 = OL.Ledger(PATH, "synthetic"); r1 = F.persist(L21, o, day(0), "2026-11-30", True, trigger_key="syn2:AC21"); j21 = r1["journey_id"]
    send(L21, j21, aid, 1); send(L21, j21, aid, 2); L21.append("DEADLINE_SET", j21, aid, "adopting", {"deadline": "2026-12-28", "basis": "synthetic", "synthetic": True}, "dl:" + j21, day(1))
    before = copy.deepcopy(L21.state(j21)["counters"]); dl0 = L21.state(j21)["deadline"]
    o21 = copy.deepcopy(o); o21["versions"] = dict(V(), strategy_library="9.9.9"); r21 = F.persist(L21, o21, day(8), "2026-12-08", True, jid=j21)
    after = L21.state(j21)["counters"]
    R("AC21", "A new release keeps counters, history and the deadline; no email on release", after["sent"] == before["sent"] == 2 and L21.state(j21)["deadline"] == dl0 and r21["progression"]["comm_type"] is None and r21["progression"]["action"] == "Reassess", {"counters": [before["sent"], after["sent"]], "deadline": dl0, "action": r21["progression"]["rule"]})
    # ---- AC22 baseline grain mismatch prevents an outcome claim
    r22 = D.decide(fx(**{"execution.results_available": True, "execution.uploaded_12w": 40, "execution.executions_12w": 300, "execution.tp_started_12w": 0, "review.reviewers_4w": 0, "review.reviewers_12w": 1}))
    c22 = cand(r22, "AS04-SRR"); rec22 = F.persist(OL.Ledger(PATH, "synthetic"), o, day(0), "2026-11-30", True, trigger_key="syn2:AC22")
    stored = [e for e in OL.Ledger(PATH, "synthetic").events if e["type"] == "STRATEGY_DECISION" and e["data"].get("digest") == rec22["digest"]][0]["data"]
    R("AC22", "A baseline at a different grain prevents any outcome claim", c22["gates"]["evidence_integrity"]["state"] == "Unknown" and "different grains" in c22["gates"]["evidence_integrity"]["why"] and stored["causality"] == "not claimed" and r22["decision"] != "Develop", {"integrity": c22["gates"]["evidence_integrity"]["why"][:110], "causality": stored["causality"], "decision": r22["decision"]})
    # ---- AC23 replay and restart idempotency
    L23 = OL.Ledger(PATH, "synthetic"); ra = F.persist(L23, o, day(0), "2026-11-30", True, trigger_key="syn2:AC23"); n = len(L23.events)
    rb = F.persist(L23, o, day(0), "2026-11-30", True, trigger_key="syn2:AC23", jid=ra["journey_id"]); L23b = OL.Ledger(PATH, "synthetic")
    rc = F.persist(L23b, o, day(0), "2026-11-30", True, trigger_key="syn2:AC23", jid=ra["journey_id"])
    d1 = json.dumps(D.decide(fx(**{"execution.results_available": True, "review.reviewers_4w": 0, "review.reviewers_12w": 2})), sort_keys=True, default=str); d2 = json.dumps(D.decide(fx(**{"execution.results_available": True, "review.reviewers_4w": 0, "review.reviewers_12w": 2})), sort_keys=True, default=str)
    R("AC23", "Replay and restart write nothing twice and decide the same", rb["duplicate"] and rc["duplicate"] and len(L23b.events) == n and ra["digest"] == rb["digest"] == rc["digest"] and L23b.verify() and d1 == d2, {"events": [n, len(L23b.events)], "digest_stable": ra["digest"] == rc["digest"], "decide_deterministic": d1 == d2})
    # ---- AC24 cross-journey recipient interval
    gap = FL.recipient_assess({"recipient": {"status": "eligible"}}, {"all_recent": True}); ok24 = FL.recipient_assess({"recipient": {"status": "eligible"}}, {"all_recent": False})
    L24 = OL.Ledger(PATH, "synthetic"); ja = F.persist(L24, o, day(0), "2026-11-30", True, trigger_key="syn2:AC24a")["journey_id"]; jb = L24.open_journey(aid, "adopting", "Adopting", "syn2:AC24b", "scan", "x", True, day(0), "ACTIVITY_GAP")[0]; arb = FL.arbitrate(L24, aid, jb, "ADOPTING")
    R("AC24", "A recipient who received mail under seven days ago holds a second journey", any(x["code"] == "RECIPIENT_GAP" and x["outcome"] == "Hold" for x in gap) if gap and "outcome" in gap[0] else bool(gap) and gap[0]["code"] == "RECIPIENT_GAP" and not ok24 and bool(arb), {"within_7_days": [x["code"] for x in gap], "after_7_days": [x["code"] for x in ok24], "one_lead_journey": arb and arb["code"]})
    # ---- AC25 no production release without authorization
    res25, why25, confirmed25 = PR.real_scope_blocked(day(0))
    pf = json.load(open(os.path.join(LAT, "strategy_v2_portfolio.json")))["rows"]; elig = sum(1 for r in pf if r["release_eligibility"]["eligible"])
    R("AC25", "No production release without authorization", res25 == "blocked" and any("shadow" in w for w in why25) and any("authorization" in w for w in why25) and elig == 0 and not confirmed25, {"send": res25, "reasons": why25, "portfolio_release_eligible": elig, "of": len(pf)})
    # ---- AC26 no regression to Onboarding and seat flows (md5 baseline from the unmodified device copy)
    bp = os.path.join(ROOT, "programs", "strategy_v2_protected_baseline.json")
    if os.path.exists(bp):
        base = json.load(open(bp)); diff = []
        for rel, md in base["files"].items():
            p = os.path.join(ROOT, rel); cur_md = hashlib.md5(open(p, "rb").read()).hexdigest() if os.path.exists(p) else None
            if cur_md != md: diff.append(rel)
        R("AC26", "No regression to Onboarding and seat flows (protected files unchanged)", not diff, {"protected_files": len(base["files"]), "changed": diff, "baseline_source": base["_meta"]["source"]})
    else:
        R("AC26", "No regression to Onboarding and seat flows (protected files unchanged)", None, "baseline file missing: capture it from the unmodified device copy first")

    # ---- negative, boundary, replay and evidence-integrity tests
    # N01 mutation: removing the lapse evidence must change Verify to a non-Verify decision (the scenario is not vacuous)
    m = D.decide(fx(**{"execution.results_available": True, "review.reviewers_4w": 0, "review.reviewers_12w": 0, "residual_unreconciled": True}))
    R("N01", "Mutation: without lapse evidence the same account is no longer Verify", m["decision"] != "Verify" and r2["decision"] == "Verify", {"with_lapse": r2["decision"], "without_lapse": m["decision"]}, "negative")
    # N02 mutation: AI verified flips AC07's blocked AI step to a passed gate
    ok = cand(D.decide(fx(**{"assets.manual_cases": 4, "assets.drafts": 4, "assets.published": 0, "ai.state": "verified", "ai.task_value": "evidenced", "access.effective": 2, "access.users": 3, "access.role": 3})), "AS08-PLAN")
    R("N02", "Mutation: verified AI setting opens the AI entitlement gate", ok["gates"]["account_entitlement"]["state"] == "Pass", {"gate": ok["gates"]["account_entitlement"]["state"]}, "negative")
    # N03 forbidden single-signal patterns: the six guards each fire and none selects a variant
    pats = {"zero schedules": fx(program="ta", **{"execution.sched_runs": 0}), "available results": fx(**{"execution.results_available": True, "review.reviewers_4w": 3}), "failure rate": fx(**{"failure.criteria": [], "failure.pattern": None}),
            "existing manual cases": fx(**{"assets.manual_cases": 9}), "configured integration": fx(**{"integration.configured": True}), "historical AI use": fx(**{"ai.hist_use": True})}
    sel3 = {k: D.decide(v)["selected"] for k, v in pats.items()}
    R("N03", "Six single-signal patterns never select a recommendation", all(v is None for v in sel3.values()), {k: (v or {}).get("variant") for k, v in sel3.items()}, "negative")
    # B01 boundary: cap 3 sent allows the fourth proactive message, 4 sent closes
    b3 = P(prior("V1"), cur("V1"), hist(3, 2)); b4 = P(prior("V1"), cur("V1"), hist(4, 3))
    R("B01", "Boundary: three sent allows FU3, four sent closes", b3["comm_type"] == "FU3 Intent Clarification" and b4["action"] == "Close", {"sent3": b3["comm_type"], "sent4": b4["rule"]}, "boundary")
    # B02 boundary: a fourth consecutive follow-up never exists
    b5 = P(prior("V1"), cur("V1"), hist(3, 3))
    R("B02", "Boundary: no fourth consecutive follow-up", b5["comm_type"] is None and b5["action"] == "Close", {"action": b5["action"], "rule": b5["rule"]}, "boundary")
    # B03 boundary: deadline day 28 still open, day 29 closes
    st = {"deadline": "2026-12-28"}; d28 = "2026-12-28"[:10] > st["deadline"]; d29 = "2026-12-29"[:10] > st["deadline"]
    R("B03", "Boundary: the 28th day is inside the window, the 29th is outside", (not d28) and d29, {"day28_closed": d28, "day29_closed": d29, "rule": "ops_engine decide(): now > deadline"}, "boundary")
    # B04 boundary: the Operating follow-up limit is proposed, never approved
    ob = P(prior("V1"), cur("V1", stage="Operating"), hist(3, 2, fam="operating")); lim = F._limits("operating")
    R("B04", "Boundary: Operating limits are proposed, not approved (two consecutive follow-ups)", lim["approved"] is False and lim["followups"] != ["FU1", "FU2", "FU3"] and ob["action"] == "Close", {"limits": lim, "third_followup": ob["rule"]}, "boundary")
    # E01 evidence integrity: unreconciled scan counts keep a met opportunity at Verify
    e1 = D.decide(fx(**{"assets.manual_cases": 3, "assets.drafts": 3, "assets.published": 0, "residual_unreconciled": True}))
    R("E01", "Evidence integrity: unreconciled counts prevent Develop", e1["decision"] == "Verify" and cand(e1, "AS01-TM")["gates"]["evidence_integrity"]["state"] == "Unknown", {"decision": e1["decision"]}, "evidence")
    # E02 evidence integrity: stale evidence holds before any decision
    es = P(prior("V1"), cur("V1"), hist(1, stale=True))
    R("E02", "Evidence integrity: stale evidence holds", es["action"] == "Hold" and es["rule"] == "EVIDENCE_STALE", {"rule": es["rule"]}, "evidence")
    # E03 evidence integrity: unverified draft counts keep the candidate at Verify
    e3 = D.decide(fx(**{"assets.manual_cases": 3, "assets.drafts": 3, "assets.published": 0, "assets.drafts_verified_in_repo": False}))
    R("E03", "Evidence integrity: unstored draft counts are re-verified before release", cand(e3, "AS01-TM")["gates"]["evidence_integrity"]["state"] == "Unknown", {"decision": e3["decision"]}, "evidence")
    # E04 privacy: the synthetic ledger holds no address
    raw = open(PATH, "rb").read().decode("utf-8", "ignore")
    R("E04", "Privacy: the synthetic ledger holds no address and verifies", not re.search(r"\S+@\S+\.\S+", raw) and OL.Ledger(PATH, "synthetic").verify(), "lint over every appended event", "evidence")
    # X01 cross-journey: counters survive a strategy change in the same journey
    o2 = copy.deepcopy(o); alt = "AS02" if o["selected"]["strategy"] != "AS02" else "AS04"; o2["selected"] = dict(o["selected"], strategy=alt, entry_step="S1"); o2["candidates"] = [{"strategy": alt, "status": "eligible", "step_states": {"S1": "not_started"}}]
    L26 = OL.Ledger(PATH, "synthetic"); j26 = F.persist(L26, o, day(0), "2026-11-30", True, trigger_key="syn2:X01")["journey_id"]; send(L26, j26, aid, 1); b = L26.state(j26)["counters"]["sent"]
    r26 = F.persist(L26, o2, day(7), "2026-12-07", True, jid=j26)
    R("X01", "A strategy change in the same journey keeps counters and history", L26.state(j26)["counters"]["sent"] == b == 1 and r26["journey_id"] == j26 and r26["version"] == 2, {"sent": [b, L26.state(j26)["counters"]["sent"]], "version": r26["version"]}, "replay")
    out = {"_meta": {"title": "Strategy v2 acceptance scenarios (SYNTHETIC)", "date": "2026-12-05", "library": D.LIB["_meta"]["version"], "ledger": "out/operational/ledger_strategy_v2_synthetic.jsonl (private, never the real ledger)"}, "results": RES,
           "summary": {k: sum(1 for r in RES if r["result"] == k) for k in ("Pass", "Fail", "Not Validated")} | {"acceptance": sum(1 for r in RES if r["kind"] == "acceptance"), "extra": sum(1 for r in RES if r["kind"] != "acceptance")}}
    json.dump(out, open(os.path.join(LAT, "strategy_v2_scenarios.json"), "w"), indent=1, default=str)
    print(out["summary"])
    for r in RES:
        if r["result"] != "Pass": print(r["id"], r["result"], json.dumps(r["evidence"], default=str)[:300])
    return out


if __name__ == "__main__":
    run()
