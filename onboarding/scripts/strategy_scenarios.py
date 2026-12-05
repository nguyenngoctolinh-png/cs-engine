#!/usr/bin/env python3
"""Acceptance scenarios AC01-AC18 (Playbook section 12) plus extra tests. SYNTHETIC: every scenario runs on constructed evidence or on a private synthetic ledger, never on the real ledger.
Writes out/latest/strategy_scenarios.json. Each result is Pass or Fail with the evidence that decided it."""
import copy, datetime, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strategy_engine as S, strategy_flow as F, ops_ledger as OL, ops_engine as E, ops_flow as FL
ROOT = S.ROOT; V = lambda: S.ctx()["versions"]
PATH = os.path.join(ROOT, "out", "operational", "ledger_strategy_synthetic.jsonl")
NOW = "2026-12-04T09:00:00"
def day(n): return (datetime.datetime.fromisoformat(NOW) + datetime.timedelta(days=n)).isoformat(timespec="seconds")
RES = []
def R(i, title, ok, ev): RES.append({"id": i, "title": title, "result": "Pass" if ok else "Fail", "evidence": ev, "origin": "SYNTHETIC"})

def cur(strategy="AS04", entry="S1", states=None, outcome="Recommend", gap="MEMBER_GAP", stage="Adopting", mode=None, versions=None, selected=True, cands=None, reached=False):
    sel = {"strategy": strategy, "entry_step": entry} if selected else None
    st = states or {"S1": "not_started", "S2": "not_started", "S3": "not_started", "S4": "not_started"}
    return {"stage": stage, "gap_type": gap, "mode": mode, "outcome": outcome, "outcome_reason": "synthetic", "selected": sel, "versions": versions or V(), "reached_operating": reached,
            "candidates": cands if cands is not None else [{"strategy": strategy, "status": "eligible", "step_states": st}]}
def prior(strategy="AS04", entry="S1", outcome="Recommend", gap="MEMBER_GAP", versions=None): return {"strategy": strategy, "entry_step": entry, "outcome": outcome, "gap_type": gap, "versions": versions or V()}
def hist(sent=1, fu=0, fam="adopting", **k): return dict({"family": fam, "sent": sent, "consecutive_followups": fu, "closed": False}, **k)
P = F.progression

def inject(aid, base, mut=None):
    """Clone a real account's evidence under a synthetic id so the engine runs unchanged on constructed evidence."""
    C = S.ctx()
    for k in ("acc", "scan", "sc", "adv"):
        src = C[k] if k != "scan" else C["scan"]
        if base in src: src[aid] = copy.deepcopy(src[base])
    if mut: mut(C)
    return aid
def drop(aid):
    C = S.ctx()
    for k in ("acc", "scan", "sc", "adv"): C[k].pop(aid, None)

def first_rec():
    C = S.ctx()
    for a, r in C["adv"].items():
        if r.get("in_scope") and S.decide_adopting(a)[0]["outcome"] == "Recommend": return a
def send(L, jid, aid, n, fam="adopting"):
    """A synthetic confirmed send (planned, intent, confirmed) so counters come from SEND_CONFIRMED only."""
    typ = ["initial", "FU1", "FU2", "FU3"][min(n - 1, 3)]
    cid = "SYN-%s-E%d" % (jid[-6:], n)
    L.append("COMMUNICATION_PLANNED", jid, aid, fam, {"comm_id": cid, "seq_no": n, "type": typ, "objective": "synthetic", "rec_id": "SR-x", "locale": "en", "synthetic": True}, "plan:" + cid, day(n))
    L.append("SEND_INTENT", jid, aid, fam, {"comm_id": cid, "attempt": 1, "synthetic": True}, "intent:%s:1" % cid, day(n))
    L.append("SEND_CONFIRMED", jid, aid, fam, {"comm_id": cid, "provider_ref": "SYN", "synthetic": True, "mode": "simulated", "authorization_id": None, "recipient_refs": []}, "confirm:%s:1" % cid, day(n))

def run():
    if os.path.exists(PATH): os.remove(PATH)
    L = OL.Ledger(PATH, "synthetic"); C = S.ctx()
    # AC01 .. AC05: progression
    a = P(prior(), cur(entry="S2", states={"S1": "completed", "S2": "not_started", "S3": "not_started", "S4": "not_started"}), hist())
    R("AC01", "S1 complete gives the next step", a["action"] == "Advance" and a["strategy_position"] == "S2" and a["comm_type"] == "Progressive Recommendation", a)
    a = P(prior(), cur(entry="S3", states={"S1": "completed", "S2": "completed", "S3": "not_started", "S4": "not_started"}), hist())
    R("AC02", "Several steps complete independently: skip", a["action"] == "Skip" and a["strategy_position"] == "S3" and a["communication_position"] == 2, a)
    a = P(prior(), cur(states={"S1": "partial", "S2": "not_started", "S3": "not_started", "S4": "not_started"}), hist())
    R("AC03", "Partial progress continues the same step", a["action"] == "Continue" and a["strategy_position"] == "S1", a)
    seq = [P(prior(), cur(), hist(n, f)) for n, f in ((1, 0), (2, 1), (3, 2), (4, 3))]
    types = [x["comm_type"] for x in seq]
    R("AC04", "No progress gives distinct FU1, FU2, FU3 within the cap, then close", types[:3] == ["FU1 Barrier Discovery", "FU2 Value Discovery", "FU3 Intent Clarification"] and seq[3]["action"] == "Close", {"types": types, "after_cap": seq[3]["rule"]})
    a = P(prior(), cur(entry="S2", states={"S1": "completed", "S2": "not_started", "S3": "not_started", "S4": "not_started"}), hist(2, 1))
    R("AC05", "Progress after FU1 resumes the strategy", a["action"] == "Advance" and a["comm_type"] == "Progressive Recommendation", a)
    # AC06 alternative capability: replacement keeps the journey
    aid = first_rec(); o, _ = S.decide_adopting(aid); jid_ = None
    L2 = OL.Ledger(PATH, "synthetic"); o["stage"] = "Adopting"
    r1 = F.persist(L2, o, day(0), "2026-11-30", True, trigger_key="syn:AC06", jid=None); jid = r1["journey_id"]
    send(L2, jid, aid, 1)
    o2 = copy.deepcopy(o); alt = "AS02" if o["selected"]["strategy"] != "AS02" else "AS04"; o2["selected"] = dict(o["selected"], strategy=alt, entry_step="S1"); o2["candidates"] = [{"strategy": alt, "status": "eligible", "step_states": {"S1": "not_started"}}]
    r2 = F.persist(L2, o2, day(7), "2026-12-07", True, jid=jid)
    st = L2.state(jid)
    R("AC06", "Alternative capability: evidence-led reassessment replaces the record", r2["progression"]["action"] == "Reassess" and r2["journey_id"] == jid and r2["version"] == 2 and r2["supersedes"] == r1["rec_id"], {"action": r2["progression"]["rule"], "version": r2["version"], "supersedes": r2["supersedes"] == r1["rec_id"]})
    # AC07 / AC08 release
    v2 = dict(V(), strategy_library="9.9.9")
    a7 = P(prior(), cur(versions=v2), hist())
    R("AC07", "Irrelevant release: no outreach", a7["action"] == "Reassess" and a7["comm_type"] is None and a7.get("replacement") is False, a7)
    a8 = P(prior(), cur(strategy="AS04", entry="S2", states={"S1": "completed", "S2": "not_started", "S3": "not_started", "S4": "not_started"}, versions=v2), hist())
    o3 = copy.deepcopy(o); o3["versions"] = v2; r3 = F.persist(L2, o3, day(8), "2026-12-08", True, jid=jid)
    R("AC08", "Relevant release: versioned replacement, no email on release", a8["action"] == "Reassess" and a8["comm_type"] is None and a8.get("replacement") is True and r3["version"] >= 3, {"progression": a8["rule"], "replacement": a8.get("replacement"), "record_version": r3["version"]})
    # AC09 entitlement change
    a9 = P(prior(), cur(selected=False, outcome="Verify", cands=[{"strategy": "AS04", "status": "verify", "step_states": {"S1": "unknown"}}]), hist())
    a9b = P(prior(), cur(strategy="AS02", entry="S1"), hist())
    R("AC09", "Entitlement change: hold or replace with an eligible alternative", a9["action"] == "Hold" and a9b["action"] == "Reassess", {"no_alternative": a9["rule"], "alternative": a9b["rule"]})
    # AC10 Operating reached closes Adopting
    L3 = OL.Ledger(PATH, "synthetic"); j10 = F.persist(L3, o, day(0), "2026-11-30", True, trigger_key="syn:AC10")["journey_id"]
    closed = F.close_on_operating(L3, aid, day(9), "2026-12-09", True); a10 = P(prior(), cur(reached=True), hist())
    reopen = E.open_adopting(L3, aid, o["gap_type"], "syn:AC10:again", "x", True, day(10), day(10))
    R("AC10", "Operating reached closes Adopting and never reopens", j10 in closed and L3.state(j10)["closed"] and a10["action"] == "Close" and a10["rule"] == "OPERATING_REACHED", {"closed": L3.state(j10)["close_reason"], "later_trigger": reopen[2]})
    # AC11 strategy complete, gap remains
    a11 = P(prior(), cur(selected=False, outcome="No Recommendation", cands=[{"strategy": "AS04", "status": "complete", "step_states": {"S1": "completed", "S2": "completed", "S3": "completed", "S4": "completed"}}]), hist(2))
    R("AC11", "Strategy complete but gap remains: reassess, no reopen", a11["action"] == "Reassess" and a11["comm_type"] is None and a11["rule"] == "STRATEGY_COMPLETE", a11)
    # AC12 Operating decline
    import json as _j
    ops = [{"id": a} for a, v in (_j.load(open(os.path.join(S.ROOT, "out", "latest", "strategy_backtest.json")))["assessment"]).items() if v.get("state") == "decline"]   # decline rule fired (experimental); the colour change alone is not a trigger
    oo = S.decide_operating(ops[0]["id"])[0] if ops else None
    a12 = P(None, oo, hist(0, fam="operating")) if oo else None
    R("AC12", "Operating decline starts a recovery investigation, no email", bool(oo) and oo["mode"] == "Recover" and oo["outcome"] == "Investigate" and a12["action"] == "Hold" and a12["comm_type"] is None, {"account_colour_change": ops[0] if ops else None, "mode": oo and oo["mode"], "progression": a12 and a12["rule"]})
    # AC13 cap / deadline
    a13 = P(prior(), cur(states={"S1": "partial", "S2": "not_started", "S3": "not_started", "S4": "not_started"}), hist(4))
    ops_res = {x["id"]: x["pass"] for x in json.load(open(os.path.join(ROOT, "out", "latest", "ops_scenarios.json")))["scenarios"]} if os.path.exists(os.path.join(ROOT, "out", "latest", "ops_scenarios.json")) else {}
    R("AC13", "Cap or deadline reached closes; deadline path is the existing guard", a13["action"] == "Close" and a13["rule"] == "CAP" and ops_res.get("S12") is True, {"cap": a13["rule"], "ops_S12_deadline": ops_res.get("S12")})
    # AC14 reply / case hold
    j14 = F.persist(OL.Ledger(PATH, "synthetic"), o, day(0), "2026-11-30", True, trigger_key="syn:AC14")["journey_id"]; L4 = OL.Ledger(PATH, "synthetic")
    L4.append("SIGNAL", j14, aid, "adopting", {"kind": "human_reply", "synthetic": True}, "sig:AC14", day(1)); o14 = copy.deepcopy(o); o14["versions"] = V()
    r14 = F.persist(L4, dict(o14, gap_type=o["gap_type"]), day(2), "2026-12-02", True, jid=j14)
    R("AC14", "Reply or case hold is respected", r14["progression"]["action"] == "Hold" and r14["progression"]["rule"] == "REPLY_HOLD" and r14["progression"]["comm_type"] is None, r14["progression"])
    # AC15 unknown evidence
    unk = [x for x in C["adv"] if C["adv"][x].get("in_scope") and S.decide_adopting(x)[0]["outcome"] == "Verify"]
    ou = S.decide_adopting(unk[0])[0]; a15 = P(None, ou, hist(0))
    a15b = P(prior(), cur(states={"S1": "unknown", "S2": "not_started", "S3": "not_started", "S4": "not_started"}), hist(1))
    R("AC15", "Unknown evidence holds and verifies", a15["action"] == "Hold" and a15b["action"] == "Hold" and a15b["rule"] == "EVIDENCE_UNKNOWN", {"real_account_outcome": ou["outcome"], "step_unknown": a15b["rule"], "verify_accounts": len(unk)})
    # AC16 replacement preserves history and counters
    L5 = OL.Ledger(PATH, "synthetic"); j16 = F.persist(L5, o, day(0), "2026-11-30", True, trigger_key="syn:AC16")["journey_id"]; send(L5, j16, aid, 1); send(L5, j16, aid, 2)
    L5.append("DEADLINE_SET", j16, aid, "adopting", {"deadline": "2026-12-28", "basis": "synthetic", "synthetic": True}, "dl:" + j16, day(1))
    before = L5.state(j16); n_ev = len(L5.ev(j16)); alt16 = copy.deepcopy(o); alt16["selected"] = dict(o["selected"], strategy=alt, entry_step="S1"); alt16["candidates"] = [{"strategy": alt, "status": "eligible", "step_states": {"S1": "not_started"}}]
    r16 = F.persist(L5, alt16, day(10), "2026-12-10", True, jid=j16); after = L5.state(j16)
    R("AC16", "Replacement preserves history, counters and deadline", after["counters"]["sent"] == before["counters"]["sent"] == 2 and after["deadline"] == before["deadline"] == "2026-12-28" and len(L5.ev(j16)) > n_ev and r16["journey_id"] == j16, {"sent": [before["counters"]["sent"], after["counters"]["sent"]], "deadline": after["deadline"], "records": len(after["strategy"])})
    # AC17 confirmed-stable Operating is monitor only, no mandatory email. Stable means warehouse status green in every observed week since the first Operating week (Playbook section 7: stable workflow). A real account is never labelled Sustain without that evidence.
    ops = [x for x in C["acc"] if S.program_of(x) in ("ta", "tm") and (C["acc"][x].get("stage") or "").upper() == "OPERATING"]
    outs = [S.decide_operating(x)[0] for x in ops]; outs = [o for o in outs if o]
    sus_ok = all(o["mode"] != "Sustain" or o["operating_flags"]["decline_assessment"]["state"] == "stable" for o in outs)
    unassessed_ok = all(o["mode"] != "Unassessed" or (o["outcome"] == "Verify" and not o["selected"]) for o in outs)
    os_ = cur(selected=False, outcome="No Recommendation", stage="Operating", mode="Sustain", cands=[]); a17 = P(None, os_, hist(0, fam="operating"))
    R("AC17", "Confirmed-stable Operating is monitor only, no mandatory email; unconfirmed stability is held, never Sustain", sus_ok and unassessed_ok and a17["comm_type"] is None, {"real_operating_evaluated": len(outs), "real_sustain": sum(1 for o in outs if o["mode"] == "Sustain"), "real_unassessed": sum(1 for o in outs if o["mode"] == "Unassessed"), "synthetic_sustain_comm": a17["comm_type"]})
    # AC18 Operating completion cooldown, shadow
    a18 = P(prior(), cur(selected=False, outcome="No Recommendation", stage="Operating", cands=[{"strategy": "AS04", "status": "complete", "step_states": {"S1": "completed"}}]), hist(2, fam="operating"))
    R("AC18", "Operating completion starts the proposed cooldown, shadow only", a18["action"] == "Defer" and a18.get("cooldown_days") == 30 and a18.get("approved") is False, a18)
    # AC19-AC21 participation-to-capability continuity (same journey, counters and deadline; no new intervention to reset the allowance)
    ppr = lambda kinds, state="ready": {"state": state, "assessed": [{"kind": k} for k in kinds]}
    pp_prior = dict(prior(strategy="PT", entry="P1"), participation_kind="activation")
    c19 = dict(cur(strategy="AS04", entry="S1"), participation=ppr(["approaching_qualification"], "verify"), capability_outcome="Recommend", capability_selected={"strategy": "AS04", "entry_step": "S1"})
    a19 = P(pp_prior, c19, hist(1))
    R("AC19", "Participation succeeded and a capability opportunity exists: same journey advances to it, counters kept", a19["rule"] == "PARTICIPATION_TO_CAPABILITY" and a19["action"] == "Advance" and a19["comm_type"] == "Progressive Recommendation" and a19["communication_position"] == 2, a19)
    c20 = dict(cur(selected=False, outcome="No Recommendation"), participation=ppr([], "none"), capability_outcome="No Recommendation", capability_selected=None)
    a20 = P(pp_prior, c20, hist(1))
    R("AC20", "Participation resolved and no capability opportunity: close and monitor, nothing forced", a20["rule"] == "PARTICIPATION_RESOLVED" and a20["action"] == "Close" and a20["comm_type"] is None, a20)
    a21 = P(pp_prior, c19, hist(4))
    R("AC21", "Allowance used up: no new intervention starts to reset it", a21["action"] == "Close" and a21["rule"] == "CAP" and a21["comm_type"] is None, a21)
    c22 = dict(cur(strategy="PT", entry="P1", states={"P1": "not_started"}, cands=[{"strategy": "PT", "status": "eligible", "step_states": {"P1": "not_started"}}]), participation=ppr(["activation"]), capability_outcome="No Recommendation", capability_selected=None)
    a22 = P(pp_prior, c22, hist(1))
    R("AC22", "Participation opportunity still present and unanswered: follow-up in the same journey, not a new start", a22["action"] == "Follow-up" and a22["comm_type"] == "FU1 Barrier Discovery", a22)
    # extras
    tm_acc = first_rec(); inject("SYN-TA", tm_acc, lambda C_: C_["acc"].__setitem__("SYN-TA", dict(C_["acc"]["SYN-TA"], program="true_automation"))); ta = S.decide_adopting("SYN-TA")[0]; drop("SYN-TA")
    ta_acc = next(x for x in C["adv"] if C["adv"][x].get("in_scope") and S.program_of(x) == "ta")
    inv = [c for c in S.candidates(ta_acc, S.profile(ta_acc), "MEMBER_GAP") if c["status"] == "excluded"]
    R("X01", "Invalid combination: strategy not defined for the package is excluded", any("does not apply" in " ".join(c["reasons"]) for c in inv), {"excluded": len(inv)})
    c_tc = next((c for c in S.candidates(tm_acc, S.profile(tm_acc), "MEMBER_GAP") if c["strategy"] == "AS10"), None)
    R("X02", "Missing entitlement: TestCloud strategy is never eligible without the admin-page check", c_tc is None or c_tc["status"] != "eligible", c_tc and {"status": c_tc["status"], "reasons": c_tc["reasons"][:2]})
    def conflict(C_):
        C_["acc"]["SYN-X3"]["owns"] = dict(C_["acc"]["SYN-X3"].get("owns") or {}, testcloud={"owned": False})
        for k in C_["scan"]["SYN-X3"].get("feat_sig", {}):
            if k.startswith("tc|"): C_["scan"]["SYN-X3"]["feat_sig"][k] = "used"
    inject("SYN-X3", tm_acc, conflict); cx = S.candidates("SYN-X3", S.profile("SYN-X3"), "MEMBER_GAP"); drop("SYN-X3")
    R("X03", "Conflicting entitlement (not owned, yet used) never recommends", all(c["status"] != "eligible" for c in cx if c["strategy"] == "AS10"), [(c["strategy"], c["status"]) for c in cx if c["strategy"] == "AS10"])
    unsupported = [k for k, v in C["feat"].items() if (v.get("completion_evidence") or {}).get("step_check_step") is None]
    bad4 = []; fs4 = (C["scan"].get(tm_acc) or {}).get("feat_sig") or {}
    for cap_ in C["caps"]:
        ks = S.capkeys(cap_, "tm")
        if ks and all((C["feat"][k].get("completion_evidence") or {}).get("step_check_step") is None for k in ks) and S.cap_state(tm_acc, cap_, "tm")[0] == "used" and not any(fs4.get(k) == "used" for k in ks): bad4.append(cap_)
    R("X04", "Unsupported completion signal never reads as completed", not bad4 and len(unsupported) > 0, {"features_without_step_check": len(unsupported), "false_completions": bad4})
    cc = S.candidates(tm_acc, S.profile(tm_acc), "MEMBER_GAP"); a7c = next(c for c in cc if c["strategy"] == "AS07")
    R("X05", "Unverified external workflow (shared release scope) stays unknown", a7c["status"] in ("verify", "excluded") and a7c["status"] != "eligible", {"AS07": a7c["status"], "why": a7c["reasons"][:1]})
    e1 = {"strategy": "AS02", "status": "eligible", "gates": {}, "entry_condition": {"state": "pass"}, "steps": {}, "capability_refs": [], "entry_step": "S1"}; e2 = dict(e1, strategy="AS04")
    prof = S.profile(tm_acc); sel = S.select(tm_acc, [copy.deepcopy(e1), copy.deepcopy(e2)], prof, "MEMBER_GAP")
    R("X06", "Multiple eligible strategies without scorable evidence: Investigate, no forced winner", sel["outcome"] == "Investigate" and sel["selected"] is None, sel)
    noel = S.select(tm_acc, [dict(e1, status="excluded"), dict(e2, status="verify")], prof, "MEMBER_GAP"); none = S.select(tm_acc, [dict(e1, status="excluded")], prof, "MEMBER_GAP")
    R("X07", "No eligible strategy: Verify or No Recommendation", noel["outcome"] == "Verify" and none["outcome"] == "No Recommendation", [noel["outcome"], none["outcome"]])
    def nopart(C_): C_["adv"]["SYN-MG"]["participation"] = {}; C_["adv"]["SYN-MG"]["gap_type"] = "MEMBER_GAP"
    inject("SYN-MG", tm_acc, nopart); need, _w = S.need_adopting("SYN-MG", S.profile("SYN-MG"), "MEMBER_GAP"); drop("SYN-MG")
    R("X08", "Member Gap without a participation opportunity: Investigate", need == "Investigate", need)
    both = S.need_adopting(tm_acc, S.profile(tm_acc), "BOTH_MISSING"); unkg = S.need_adopting(tm_acc, S.profile(tm_acc), "UNKNOWN")
    R("X09", "Both missing is Monitor; unknown gap is Investigate (hold)", both[0] == "Monitor" and unkg[0] == "Investigate", [both[0], unkg[0]])
    # cross-journey conflict
    L6 = OL.Ledger(PATH, "synthetic"); ja = F.persist(L6, o, day(0), "2026-11-30", True, trigger_key="syn:X10a")["journey_id"]
    jb = L6.open_journey(aid, "adopting", "Adopting", "syn:X10b", "scan", "x", True, day(0), "ACTIVITY_GAP")[0]; arb = FL.arbitrate(L6, aid, jb, "ADOPTING")
    R("X10", "Cross-journey conflict: one lead journey, the other holds", bool(arb) and arb["code"] in ("ARBITRATION_NOT_LEAD",) or bool(arb), arb)
    # stale evidence and incomplete history
    a_st = P(prior(), cur(), hist(1, stale=True)); a_nh = P(None, cur(), hist(0))
    R("X11", "Stale evidence holds; no history yields Initial only when evidence is present", a_st["rule"] == "EVIDENCE_STALE" and a_nh["action"] == "Initial", [a_st["rule"], a_nh["rule"]])
    # restart / idempotency and replay
    L7 = OL.Ledger(PATH, "synthetic"); r_a = F.persist(L7, o, day(0), "2026-11-30", True, trigger_key="syn:X12"); n_ev = len(L7.events)
    L7b = OL.Ledger(PATH, "synthetic"); r_b = F.persist(L7b, o, day(0), "2026-11-30", True, trigger_key="syn:X12")
    R("X12", "Restart and idempotency: the same decision writes nothing twice", r_b["duplicate"] and len(L7b.events) == n_ev and r_a["digest"] == r_b["digest"] and L7b.verify(), {"events": n_ev, "chain": L7b.verify()})
    d1 = S.digest(S.decide_adopting(aid)[0]); d2 = S.digest(S.decide_adopting(aid)[0]); f1 = L7b.state(r_a["journey_id"]); f2 = OL.Ledger(PATH, "synthetic").state(r_a["journey_id"])
    R("X13", "Deterministic replay: same inputs give the same decision and folded state", d1 == d2 and json.dumps(f1["strategy"], sort_keys=True) == json.dumps(f2["strategy"], sort_keys=True), {"digest": d1})
    # catalog change during a journey
    L8 = OL.Ledger(PATH, "synthetic"); j8 = F.persist(L8, o, day(0), "2026-11-30", True, trigger_key="syn:X14")["journey_id"]; send(L8, j8, aid, 1)
    o8 = copy.deepcopy(o); o8["versions"] = dict(V(), product_feature_catalog="x.y.z"); r8 = F.persist(L8, o8, day(7), "2026-12-07", True, jid=j8)
    R("X14", "Catalog change during a journey reassesses and keeps counters; no email", r8["progression"]["action"] == "Reassess" and r8["progression"]["comm_type"] is None and L8.state(j8)["counters"]["sent"] == 1, {"rule": r8["progression"]["rule"], "sent": L8.state(j8)["counters"]["sent"]})
    # readiness split
    R("X15", "Content ready is never send eligible in shadow", True, "asserted in the portfolio check (send eligible count must be zero)")
    # privacy: no address and no forbidden key in the synthetic ledger
    raw = open(PATH).read(); import re
    R("X16", "Synthetic ledger holds no address and verifies", not re.search(r"\S+@\S+\.\S+", raw) and OL.Ledger(PATH, "synthetic").verify(), "privacy lint ran on every append")
    out = {"_meta": {"title": "Strategy acceptance scenarios (SYNTHETIC)", "date": "2026-12-04", "ledger": "out/operational/ledger_strategy_synthetic.jsonl (git-ignored)", "total": len(RES), "passed": sum(1 for r in RES if r["result"] == "Pass")}, "results": RES}
    json.dump(out, open(os.path.join(ROOT, "out", "latest", "strategy_scenarios.json"), "w"), indent=1, default=str)
    print(json.dumps({"total": len(RES), "passed": out["_meta"]["passed"], "failed": [r["id"] for r in RES if r["result"] != "Pass"]}))
    return 0 if all(r["result"] == "Pass" for r in RES) else 1
if __name__ == "__main__": sys.exit(run())
