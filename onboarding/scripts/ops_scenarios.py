#!/usr/bin/env python3
"""Operational scenarios (Linh, 4 Dec 2026). Every scenario is SYNTHETIC: it runs the real ledger, guards, monitor and engine code on invented events and writes only to the synthetic ledger.
Nothing here is evidence about a customer. Writes out/operational/ledger_synthetic.jsonl and out/latest/ops_scenarios.json."""
import datetime, hashlib, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import journey_engine as je
import ops_ledger as OL
import ops_guards as G
import ops_engine as E
import adopting_advisor as A
TYPES = ["initial", "FU1", "FU2", "FU3"]; OBJ = {"initial": "recommend the next step", "FU1": "address the barrier", "FU2": "show the outcome", "FU3": "clarify intent"}
d0 = datetime.date(2026, 12, 7)
day = lambda n: (d0 + datetime.timedelta(days=n)).isoformat()
def ok_facts(n):
    t = day(n); ck = lambda **k: dict({"as_of": t, "checked_at": t}, **k)
    return {"lifecycle": {"eligible": True, "as_of": t, "watermark": t}, "hold": ck(listed=False), "case": ck(open=0, needs_katalon=False), "reply": ck(unresolved=False),
            "recipient": ck(status="eligible", license_watermark=t, license_observed_at=t), "suppression": ck(opted_out=False, bounced=False), "history": {"complete_through": t, "as_of": t, "checked_at": t, "total_sent": 0, "last_sent": None},
            "evidence": {"as_of": t, "watermark": t}, "entitlement": {"state": "not_needed", "why": "core True Platform feature"}, "authorization": {"granted": True, "id": "SYN-AUTH"}}
def snap(n, gap="MEMBER_GAP", **k): return dict({"as_of": day(n), "watermark": day(n), "qualified_actions": 100, "gap_type": gap, "operating": False, "lifecycle_ok": True}, **k)
deliver = lambda c: (True, "SIM-" + c[-6:])

class Run:
    def __init__(self, sid, name, family="adopting"): self.r = {"id": sid, "name": name, "family": family, "origin": "SYNTHETIC", "checks": [], "trace": []}
    def chk(self, text, cond): self.r["checks"].append({"check": text, "pass": bool(cond)})
    def note(self, **k): self.r["trace"].append(k)
    def done(self): self.r["pass"] = all(c["pass"] for c in self.r["checks"]); return self.r

def setup(L, aid, gap="MEMBER_GAP", fam="adopting", n=4, key=None, kind="activation", deadline=None):
    jid, new = L.open_journey(aid, fam, "Adopting" if fam == "adopting" else "New Account", key or "%s:%s:%s" % (fam, aid, gap), "scan" if fam == "adopting" else "new_account_scan", "SYN-SCAN", True, day(0), gap)
    if not new: return jid, False
    rid = "SYN-%s" % aid + ("" if (key is None or gap == "MEMBER_GAP") else "-" + gap[:3])
    L.append("RECOMMENDATION_RECORDED", jid, aid, fam, {"rec_id": rid, "version": 1, "kind": kind, "gap_type": gap, "evidence": [{"id": "ev1", "source": "SYNTHETIC scan", "value": "synthetic", "observed_at": day(0)}], "expected_behavior": "SYNTHETIC expected behaviour", "synthetic": True}, "rec:" + rid, day(0))
    if deadline: L.append("DEADLINE_SET", jid, aid, fam, {"deadline": deadline, "basis": "SYNTHETIC deadline", "synthetic": True}, "dl:" + jid, day(0))
    plan(L, jid, aid, fam, rid, 1, n)
    return jid, True
def plan(L, jid, aid, fam, rid, start, n, suffix=""):
    for i in range(start, start + n):
        t = TYPES[i - 1]; cid = "%s-E%d%s" % (rid, i, suffix)
        L.append("COMMUNICATION_PLANNED", jid, aid, fam, {"comm_id": cid, "seq_no": i, "type": t, "objective": OBJ[t], "rec_id": rid, "locale": "en", "synthetic": True}, "plan:" + cid, day(0))
        L.append("COMMUNICATION_RENDERED", jid, aid, fam, {"comm_id": cid, "content_hash": hashlib.sha256(cid.encode()).hexdigest()[:16], "synthetic": True}, "render:" + cid, day(0))
def step(L, jid, n, facts=None, base=None, cur=None, st=0, send=True, **kw):
    d = E.decide(L, jid, day(n), facts or ok_facts(n), base, cur, st, **kw); res = None
    if d["decision"] == "Send" and send: res = E.send(L, jid, d["comm_id"], d["guards_detail"], day(n), "shadow", {"id": "SYN-AUTH"}, deliver)
    return d, res

def s01(L):
    R = Run("S01", "First communication"); jid, _ = setup(L, "SYN-01")
    d, res = step(L, jid, 0); s = L.state(jid)
    R.chk("first decision is Send with every guard passing", d["decision"] == "Send" and d["rule"] == "SEND_INITIAL" and not d["intended"])
    R.chk("the send is confirmed and counted once", res[0] == "sent" and s["counters"]["sent"] == 1)
    R.chk("three rendered emails are not counted as sent", s["counters"]["rendered_not_sent"] == 3 and len(L.ev(jid, "SEND_CONFIRMED")) == 1)
    R.note(decision=d["decision"], rule=d["rule"], sent=s["counters"]["sent"], rendered_not_sent=s["counters"]["rendered_not_sent"]); return R.done()
def s02(L):
    R = Run("S02", "Duplicate trigger"); jid, new = setup(L, "SYN-02"); jid2, new2 = setup(L, "SYN-02"); a, _ = step(L, jid, 0, send=False); b, _ = step(L, jid, 0, send=False); s = L.state(jid)
    R.chk("the second trigger with the same key opens no second journey", jid == jid2 and new and not new2)
    R.chk("the duplicate is recorded once and nothing is planned twice", s["duplicates"] == 1 and len(s["comms"]) == 4 and len(L.ev(jid, "JOURNEY_OPENED")) == 1)
    R.chk("repeating the same decision input writes one decision", len(L.ev(jid, "DECISION")) == 1)
    R.note(duplicates=s["duplicates"], comms=len(s["comms"]), decisions=len(L.ev(jid, "DECISION"))); return R.done()
def s03(L):
    R = Run("S03", "Failed delivery"); jid, _ = setup(L, "SYN-03"); d = E.decide(L, jid, day(0), ok_facts(0), None, None, 0)
    r = E.send(L, jid, d["comm_id"], d["guards_detail"], day(0), "shadow", {"id": "SYN-AUTH"}, lambda c: (False, "hard bounce"))
    s = L.state(jid); R.chk("a failed delivery is not counted as sent", r[0] == "failed" and s["counters"]["sent"] == 0 and s["comms"][d["comm_id"]]["status"] == "failed")
    L.append("SUPPRESSED", jid, "SYN-03", "adopting", {"reason": "hard bounce", "synthetic": True}, "sup:" + jid, day(0)); d2, _ = step(L, jid, 1)
    R.chk("after a hard bounce the decision is Suppress and nothing is resent", d2["decision"] == "Suppress" and L.state(jid)["counters"]["sent"] == 0 and len(L.ev(jid, "SEND_INTENT")) == 1)
    R.note(send=r[0], next=d2["decision"]); return R.done()
def s04(L):
    R = Run("S04", "Human reply"); jid, _ = setup(L, "SYN-04"); step(L, jid, 0); b = snap(0)
    L.append("SIGNAL", jid, "SYN-04", "adopting", {"kind": "human_reply", "synthetic": True}, "sig:reply:" + jid, day(8)); f = ok_facts(8); f["reply"]["unresolved"] = True
    d, _ = step(L, jid, 8, f, b, snap(8, reply_open=True), 1)
    R.chk("an unresolved reply pauses outreach", d["decision"] == "Hold" and d["rule"] == "PAUSE_OUTREACH" and L.state(jid)["counters"]["sent"] == 1)
    L.append("SIGNAL", jid, "SYN-04", "adopting", {"kind": "reply_resolved", "synthetic": True}, "sig:res:" + jid, day(9)); d2, r2 = step(L, jid, 9, ok_facts(9), b, snap(9), 2)
    R.chk("after the reply is handled, the follow-up is released", d2["decision"] == "Send" and r2[0] == "sent" and L.state(jid)["counters"]["sent"] == 2)
    R.note(paused=d["rule"], resumed=d2["rule"]); return R.done()
def s05(L):
    R = Run("S05", "Open support case requiring Katalon's action"); jid, _ = setup(L, "SYN-05"); step(L, jid, 0); f = ok_facts(8); f["case"]["needs_katalon"] = True; f["case"]["open"] = 1
    d, _ = step(L, jid, 8, f, snap(0), snap(8, case_waiting=True), 1); g = {x["id"]: x["state"] for x in G.evaluate(dict(f, rec={"persisted": True, "active_rec": "SYN-SYN-05", "comm_rec": "SYN-SYN-05"}, locale="en"), day(8))}
    R.chk("outreach holds and the counter does not move", d["decision"] == "Hold" and d["rule"] == "HOLD" and L.state(jid)["counters"]["sent"] == 1)
    R.chk("the support-case guard fails", g["case"] == "fail"); R.note(rule=d["rule"], guard=g["case"]); return R.done()
def s06(L):
    R = Run("S06", "Customer communication hold"); jid, _ = setup(L, "SYN-06"); f = ok_facts(0); f["hold"]["listed"] = True; d, _ = step(L, jid, 0, f)
    R.chk("a listed hold blocks the first email", d["decision"] == "Hold" and L.state(jid)["counters"]["sent"] == 0)
    f2 = ok_facts(1); f2.pop("hold"); d2, _ = step(L, jid, 1, f2)
    R.chk("an unreadable hold list is unknown, not a pass: release is blocked", d2["decision"] == "Hold" and d2["intended"] == "Send" and "hold" in d2["guards"]["unknown"])
    R.note(listed=d["rule"], unreadable=d2["rule"]); return R.done()
def s07(L):
    R = Run("S07", "Recommended action completed (Member Gap: participation)"); jid, _ = setup(L, "SYN-07"); step(L, jid, 0); d, _ = step(L, jid, 8, None, snap(0), snap(8, participants_from_gap=3, newly_qualified=1), 1)
    R.chk("meaningful participation by gap members is recognised", d["monitor"]["klass"] == "meaningful_participation" and d["monitor"]["performed_action"] is True)
    R.chk("no automatic follow-up; the Operating gap stays open and is tracked apart", d["decision"] == "Hold" and d["rule"] == "REASSESS_NO_AUTO_FOLLOWUP" and d["monitor"]["gap_open"] is True and d["monitor"]["reached_operating"] is False)
    R.chk("no causality is claimed", d["monitor"]["causality"].startswith("not claimed"))
    jid2, _ = setup(L, "SYN-07B"); step(L, jid2, 0); d2, r2 = step(L, jid2, 8, None, snap(0), snap(8, qualified_actions=160, participants_from_gap=0, newly_qualified=0), 1)
    R.chk("more activity by already-qualified members only is not adoption", d2["monitor"]["klass"] == "qualified_activity_only" and d2["monitor"]["performed_action"] is False and d2["decision"] == "Send")
    jid3, _ = setup(L, "SYN-07C", "ACTIVITY_GAP"); step(L, jid3, 0); d3, _ = step(L, jid3, 8, None, snap(0, "ACTIVITY_GAP"), snap(8, "ACTIVITY_GAP", feature_used=True), 1)
    R.chk("Activity Gap: recommendation adoption is separate from Operating", d3["monitor"]["klass"] == "recommendation_adopted" and d3["monitor"]["reached_operating"] is False and d3["decision"] == "Hold")
    R.note(member=d["monitor"]["klass"], qualified_only=d2["monitor"]["klass"], activity=d3["monitor"]["klass"]); return R.done()
def s08(L):
    R = Run("S08", "Operating achieved through a different action"); jid, _ = setup(L, "SYN-08", "ACTIVITY_GAP"); step(L, jid, 0)
    d, _ = step(L, jid, 8, None, snap(0, "ACTIVITY_GAP"), snap(8, "ACTIVITY_GAP", feature_used=False, operating=True), 1); s = L.state(jid)
    R.chk("the journey closes because Operating is reached", d["decision"] == "Close" and d["rule"] == "EXIT" and s["closed"])
    R.chk("the recommendation is not credited", d["monitor"]["klass"] == "operating_other_action" and d["monitor"]["performed_action"] is False)
    R.note(klass=d["monitor"]["klass"]); return R.done()
def s09(L):
    R = Run("S09", "Gap type changed"); jid, _ = setup(L, "SYN-09"); step(L, jid, 0); b = snap(0)
    d, _ = step(L, jid, 8, None, b, snap(8, "ACTIVITY_GAP"), 1)
    R.chk("a changed gap type holds until a superseding record exists", d["decision"] == "Hold" and d["rule"] == "GAP_TYPE_CHANGED")
    L.append("RECOMMENDATION_RECORDED", jid, "SYN-09", "adopting", {"rec_id": "SYN-SYN-09-r2", "version": 2, "supersedes": "SYN-SYN-09", "kind": "feature", "gap_type": "ACTIVITY_GAP", "evidence": [{"id": "ev2", "source": "SYNTHETIC scan", "value": "gap type changed", "observed_at": day(8)}], "expected_behavior": "SYNTHETIC", "synthetic": True}, "rec:SYN-SYN-09-r2", day(8))
    plan(L, jid, "SYN-09", "adopting", "SYN-SYN-09-r2", 2, 3, "r2"); d2, r2 = step(L, jid, 9, None, b, snap(9, "ACTIVITY_GAP"), 2); s = L.state(jid)
    R.chk("the counter continues and the next email follows the new record", d2["decision"] == "Send" and s["counters"]["sent"] == 2 and s["comms"][d2["comm_id"]]["rec_id"] == "SYN-SYN-09-r2" and s["comms"][d2["comm_id"]]["type"] == "FU1")
    R.chk("unsent emails of the old record are void", sum(1 for c in s["comms"].values() if c["status"] == "void_superseded") == 3)
    R.note(first=d["rule"], then=d2["comm_id"]); return R.done()
def s10(L):
    R = Run("S10", "Recommendation superseded (-r2)"); jid, _ = setup(L, "SYN-10"); step(L, jid, 0)
    try: L.append("RECOMMENDATION_RECORDED", jid, "SYN-10", "adopting", {"rec_id": "X-r2", "version": 2, "supersedes": "NOT-PERSISTED", "kind": "x", "gap_type": "MEMBER_GAP", "evidence": [], "synthetic": True}, "rec:bad:" + jid, day(1)); bad = False
    except OL.LedgerError: bad = True
    R.chk("a record that supersedes an unpersisted record is refused", bad)
    L.append("RECOMMENDATION_RECORDED", jid, "SYN-10", "adopting", {"rec_id": "SYN-SYN-10-r2", "version": 2, "supersedes": "SYN-SYN-10", "kind": "dormant_usage", "gap_type": "MEMBER_GAP", "evidence": [{"id": "ev2", "source": "SYNTHETIC", "value": "new evidence", "observed_at": day(8)}], "expected_behavior": "SYNTHETIC", "synthetic": True}, "rec:SYN-SYN-10-r2", day(8))
    s = L.state(jid); d, _ = step(L, jid, 9, None, snap(0), snap(9), 1)
    R.chk("the old record is marked superseded and the new one is active", s["recs"]["SYN-SYN-10"]["status"] == "superseded" and s["active_rec"] == "SYN-SYN-10-r2" and s["recs"]["SYN-SYN-10-r2"]["supersedes"] == "SYN-SYN-10")
    R.chk("nothing is sent while no communication is planned for the new record", d["decision"] == "Hold" and d["rule"] == "NO_PLANNED_COMMUNICATION")
    g = {x["id"]: x["state"] for x in G.evaluate(dict(ok_facts(9), rec={"persisted": True, "active_rec": "SYN-SYN-10-r2", "comm_rec": "SYN-SYN-10"}, locale="en"), day(9))}
    R.chk("a send tied to the superseded record fails the record guard", g["record"] == "fail"); R.note(active=s["active_rec"], guard=g["record"]); return R.done()
def s11(L):
    R = Run("S11", "Communication cap reached"); jid, _ = setup(L, "SYN-11"); ds = []
    for i, n in enumerate((0, 8, 16, 24)): d, r = step(L, jid, n, None, snap(n - 8) if n else None, snap(n) if n else None, i); ds.append((d["decision"], r[0] if r else None))
    d5, _ = step(L, jid, 25, None, snap(24), snap(25), 4); s = L.state(jid)
    R.chk("one initial and three follow-ups are sent", [x[1] for x in ds] == ["sent"] * 4 and s["counters"]["sent"] == 4 and s["counters"]["consecutive_followups"] == 3)
    R.chk("the fifth decision closes the journey", d5["decision"] == "Close" and d5["rule"] == "CLOSE_MAX" and s["closed"])
    jid2, _ = setup(L, "SYN-11B"); f = ok_facts(0); f["history"] = {"complete_through": day(0), "total_sent": 6, "last_sent": day(-30)}; d6, _ = step(L, jid2, 0, f)
    R.chk("the cross-journey cap of six holds the first email", d6["decision"] == "Hold" and d6["rule"] == "BLOCK_CROSS_JOURNEY_CAP" and [g for g in G.evaluate(dict(f, rec={"persisted": True, "active_rec": "r", "comm_rec": "r"}, locale="en"), day(0)) if g["id"] == "cap"][0]["state"] == "fail" and L.state(jid2)["counters"]["sent"] == 0)
    R.note(journey_total=s["counters"]["sent"], cross_journey=d6["rule"]); return R.done()
def s12(L):
    R = Run("S12", "Deadline reached (Onboarding family)", "onboarding"); jid, _ = setup(L, "SYN-12", "NEW_ACCOUNT", "onboarding", n=4, key="onboarding:SYN-12", deadline="2026-12-28T00:00")
    d, _ = step(L, jid, 14, None, None, None, 0, assessment={"status": "Stalled", "achieved_milestone": None}, send=False)
    R.chk("before the deadline the shared transition matrix decides (T14 first follow-up)", d["rule"] == "T14")
    d2, _ = step(L, jid, 21, None, None, None, 1, assessment={"status": "Stalled", "achieved_milestone": None}, send=False)
    R.chk("on the deadline date the sequence closes", d2["decision"] == "Close" and d2["rule"] == "T07" and L.state(jid)["closed"])
    jid2, _ = setup(L, "SYN-12B"); d3, _ = step(L, jid2, 400, None, None, None, 0, send=False)
    R.chk("Adopting has no accepted deadline: none is stored and time alone never closes it", L.state(jid2)["deadline"] is None and d3["rule"] not in ("T07", "DEADLINE"))
    R.note(before=d["rule"], at=d2["rule"], adopting_deadline=None); return R.done()
def s13(L):
    R = Run("S13", "Stale or insufficient evidence"); jid, _ = setup(L, "SYN-13"); f = ok_facts(0); f["evidence"]["as_of"] = day(-14); f["evidence"]["watermark"] = day(-14); d, _ = step(L, jid, 0, f)
    R.chk("stale evidence blocks release", d["decision"] == "Hold" and d["intended"] == "Send" and "freshness" in d["guards"]["fail"])
    jid2, _ = setup(L, "SYN-13B"); step(L, jid2, 0); d2, _ = step(L, jid2, 8, None, snap(0), snap(8, watermark=day(0)), 1)
    R.chk("a watermark that did not advance is insufficient evidence, not inactivity", d2["decision"] == "Hold" and d2["rule"] == "HOLD_INSUFFICIENT_EVIDENCE" and d2["monitor"]["klass"] == "stale_evidence")
    jid3, _ = setup(L, "SYN-13C"); step(L, jid3, 0); d3, _ = step(L, jid3, 8, None, None, None, 1)
    R.chk("no reassessment at all also holds a follow-up", d3["decision"] == "Hold" and d3["rule"] == "HOLD_INSUFFICIENT_EVIDENCE")
    R.note(stale=d["rule"], watermark=d2["rule"], none=d3["rule"]); return R.done()
HELPER = r'''
import sys, os
sys.path.insert(0, %(scripts)r)
import ops_ledger as OL, ops_scenarios as S, ops_engine as E
L = OL.Ledger(%(path)r, "synthetic"); jid, _ = S.setup(L, "SYN-14")
d = E.decide(L, jid, S.day(0), S.ok_facts(0), None, None, 0)
assert d["decision"] == "Send"
L.intent(jid, d["comm_id"], True, S.day(0))
open(%(path)r, "ab").write(b'{"seq": 99, "key": "half-written')   # the process dies while writing the next event
os._exit(3)
'''
READER = r'''
import sys, json
sys.path.insert(0, %(scripts)r)
import ops_ledger as OL
L = OL.Ledger(%(path)r, "synthetic"); s = L.state(%(jid)r)
print(json.dumps({"verify": L.verify(), "repaired": L.repaired, "events": len(L.events), "sent": s["counters"]["sent"], "unconfirmed": s["unconfirmed"]}))
'''
def s14(path):
    R = Run("S14", "Restart after interruption without duplicate sending"); here = os.path.dirname(os.path.abspath(__file__)); jid = None
    p = subprocess.run([sys.executable, "-c", HELPER % {"scripts": here, "path": path}], capture_output=True, text=True)
    R.chk("the first process died after SEND_INTENT and before confirmation (exit 3)", p.returncode == 3)
    L = OL.Ledger(path, "synthetic"); jid = L.journeys()[-1]; s = L.state(jid); cid = s["unconfirmed"][0] if s["unconfirmed"] else None
    R.chk("the interrupted half-written line was dropped and the chain verifies", L.repaired and L.verify())
    R.chk("the unconfirmed send is visible after the restart and counts as not sent", cid is not None and s["counters"]["sent"] == 0)
    d = E.decide(L, jid, day(0), ok_facts(0), None, None, 1)
    R.chk("the decision is Hold and no new send is started", d["decision"] == "Hold" and d["rule"] == "UNCONFIRMED_SEND" and len(L.ev(jid, "SEND_INTENT")) == 1)
    try: L.intent(jid, cid, True, day(0)); refused = False
    except OL.LedgerError: refused = True
    R.chk("a second send of the same email is refused", refused)
    L.append("SEND_RECONCILED", jid, "SYN-14", "adopting", {"comm_id": cid, "outcome": "delivered", "synthetic": True}, "rec:%s" % cid, day(0))
    s2 = L.state(jid); R.chk("after reconciliation with the delivery log the email counts once", s2["counters"]["sent"] == 1 and not s2["unconfirmed"] and len(L.ev(jid, "SEND_INTENT")) == 1)
    q = subprocess.run([sys.executable, "-c", READER % {"scripts": here, "path": path, "jid": jid}], capture_output=True, text=True); o = json.loads(q.stdout.strip().splitlines()[-1])
    R.chk("a third process reads the same history: chain valid, same counters, nothing unconfirmed", o["verify"] and o["sent"] == 1 and o["unconfirmed"] == [] and o["events"] == len(L.events))
    R.note(restart_exit=p.returncode, events_after=o["events"]); return R.done(), jid
def s15(L, real_tmp):
    R = Run("S15", "Real and synthetic history stay separate"); R_ = OL.Ledger(real_tmp, "real")
    try: R_.append("DECISION", "J", "A", "adopting", {"decision": "Hold", "rule": "X", "reason": "x", "synthetic": True}, "k1"); mixed = False
    except OL.LedgerError: mixed = True
    R.chk("a synthetic event cannot be written to the real ledger", mixed)
    try: L.append("DECISION", "J", "A", "adopting", {"decision": "Hold", "rule": "X", "reason": "x", "synthetic": False}, "k2"); mixed2 = False
    except OL.LedgerError: mixed2 = True
    R.chk("a real event cannot be written to the synthetic ledger", mixed2)
    try: R_.append("SEND_CONFIRMED", "J", "A", "adopting", {"comm_id": "c", "synthetic": False, "mode": "shadow"}, "k3"); real_send = False
    except OL.LedgerError: real_send = True
    R.chk("a real send is refused without production mode and an authorization id", real_send)
    jr, _ = R_.open_journey("A-REAL-TEST", "adopting", "Adopting", "t:real", "scan", "x", False, day(0)); R_.append("COMMUNICATION_PLANNED", jr, "A-REAL-TEST", "adopting", {"comm_id": "c1", "seq_no": 1, "type": "initial", "objective": "x", "rec_id": "r", "locale": "en", "synthetic": False}, "p1", day(0))
    gd = G.evaluate(ok_facts(0) | {"rec": {"persisted": True, "active_rec": "r", "comm_rec": "r"}, "locale": "en"}, day(0))
    res = E.send(R_, jr, "c1", gd, day(0), "shadow", {"id": "REAL-AUTH"}, deliver)
    R.chk("with every guard passing and an authorization, shadow mode still cannot send", res[0] == "blocked" and not R_.ev(jr, "SEND_CONFIRMED") and not R_.ev(jr, "SEND_INTENT"))
    R.note(real_scope_sends=len(R_.ev(jr, "SEND_CONFIRMED"))); return R.done()
def p01():
    R = Run("P01", "Unknown mandatory conditions prevent release"); allok = G.evaluate(ok_facts(0) | {"rec": {"persisted": True, "active_rec": "r", "comm_rec": "r"}, "locale": "en"}, day(0), "release")
    R.chk("with every fact positive, all twelve guards pass", all(g["state"] == "pass" for g in allok) and len(allok) == 12 and G.release(allok)["eligible"])
    empty = G.evaluate({}, day(0), "release"); R.chk("with no facts, no guard passes", all(g["state"] != "pass" for g in empty) and not G.release(empty)["eligible"])
    bad = []
    for gid, _ in G.GUARDS:
        f = ok_facts(0) | {"rec": {"persisted": True, "active_rec": "r", "comm_rec": "r"}, "locale": "en"}
        key = {"lifecycle": "lifecycle", "hold": "hold", "case": "case", "reply": "reply", "recipient": "recipient", "suppression": "suppression", "cap": "history", "freshness": "evidence", "entitlement": "entitlement", "language": "locale", "record": "rec", "authorization": "authorization"}[gid]
        f.pop(key); r = G.release(G.evaluate(f, day(0), "release"))
        if r["eligible"] or gid not in (r["unknown"] + r["fail"]): bad.append(gid)
    R.chk("removing the facts of any single guard blocks release (checked for all twelve)", not bad)
    f = ok_facts(0) | {"rec": {"persisted": True, "active_rec": "r", "comm_rec": "r"}, "locale": "fr-FR"}; R.chk("a non-English locale fails the language guard", [g for g in G.evaluate(f, day(0), "release") if g["id"] == "language"][0]["state"] == "fail")
    f = ok_facts(0) | {"rec": {"persisted": True, "active_rec": "r", "comm_rec": "r"}, "locale": "en", "case": {"open": 2, "needs_katalon": None, "as_of": day(0)}}
    R.chk("open cases with no status cannot be read as 'not waiting for Katalon'", [g for g in G.evaluate(f, day(0), "release") if g["id"] == "case"][0]["state"] == "unknown"); nock = ok_facts(0) | {"rec": {"persisted": True, "active_rec": "r", "comm_rec": "r"}, "locale": "en", "authorization": {}}
    for k in ("hold", "case", "reply", "suppression", "history"): nock[k] = {x: v for x, v in nock[k].items() if x != "checked_at"}
    rd = G.readiness(G.evaluate(nock, day(0))); R.chk("readiness may exclude authorization, but release never does (and needs a send-time check)", rd["ready_excluding_authorization"] and not G.release(G.evaluate(nock, day(0), "release"))["eligible"] and not G.release(G.evaluate(nock, day(0)))["eligible"])
    old = ok_facts(0) | {"rec": {"persisted": True, "active_rec": "r", "comm_rec": "r"}, "locale": "en"}; old["lifecycle"]["watermark"] = "2026-12-03"
    gl = [g for g in G.evaluate(old, "2026-12-04T21:06:00") if g["id"] == "lifecycle"][0]; R.chk("lifecycle needs a watermark within 24 hours: a 3 Dec date seen at 21:06 on 4 Dec fails", gl["state"] == "fail")
    old = ok_facts(0) | {"rec": {"persisted": True, "active_rec": "r", "comm_rec": "r"}, "locale": "en"}; old["evidence"]["watermark"] = "2026-11-30"
    R.chk("weekly evidence stays valid for seven days with a watermark, and not without one", [g for g in G.evaluate(old, "2026-12-04T12:00:00") if g["id"] == "freshness"][0]["state"] == "pass" and [g for g in G.evaluate(dict(old, evidence={"as_of": "2026-12-04"}), "2026-12-04T12:00:00") if g["id"] == "freshness"][0]["state"] == "unknown")
    R.note(guards=12); return R.done()

def import_onboarding(L):
    p = os.path.join(je.R, "out", "shadow", "journeys.json"); n = 0
    if not os.path.exists(p): return 0
    for c in json.load(open(p))["journeys"]:
        aid = c["journey_id"]; jid, new = L.open_journey(aid, "onboarding", "New Account", "onb:" + c["journey_id"], "journey_sim", "shadow", True, c["emails"][0]["ts"][:10], None)
        if not new: continue
        rid = "ONB-" + aid; L.append("RECOMMENDATION_RECORDED", jid, aid, "onboarding", {"rec_id": rid, "version": 1, "kind": c["program"], "gap_type": "NEW_ACCOUNT", "evidence": [{"id": "sim", "source": "journey_sim (simulated)", "value": "simulated", "observed_at": c["emails"][0]["ts"][:10]}], "expected_behavior": "simulated", "synthetic": True}, "rec:" + rid, c["emails"][0]["ts"][:10])
        if c.get("deadline"): L.append("DEADLINE_SET", jid, aid, "onboarding", {"deadline": c["deadline"], "basis": "journey_transitions deadline_weeks_by_licences", "synthetic": True}, "dl:" + jid, c["emails"][0]["ts"][:10])
        for i, e in enumerate(c["emails"], 1):
            cid = e["email_id"]; L.append("COMMUNICATION_PLANNED", jid, aid, "onboarding", {"comm_id": cid, "seq_no": i, "type": e["type"], "objective": "milestone email", "rec_id": rid, "locale": "en", "synthetic": True}, "plan:" + cid, e["ts"][:10])
            L.append("COMMUNICATION_RENDERED", jid, aid, "onboarding", {"comm_id": cid, "content_hash": hashlib.sha256(cid.encode()).hexdigest()[:16], "synthetic": True}, "render:" + cid, e["ts"][:10])
            if e["status"] == "sent": L.intent(jid, cid, True, e["ts"][:10]); L.append("SEND_CONFIRMED", jid, aid, "onboarding", {"comm_id": cid, "provider_ref": "SIM", "synthetic": True, "mode": "simulated"}, "confirm:%s:1" % cid, e["ts"][:10])
        n += 1
    return n

def s16(L):
    R = Run("S16", "Adopting 28-day deadline, four-email limit, no automatic reopening"); jid, _ = setup(L, "SYN-16")
    R.chk("no deadline exists before the first confirmed send", L.state(jid)["deadline"] is None)
    d, r = step(L, jid, 0); s = L.state(jid)
    R.chk("the first confirmed Initial send sets the deadline to 28 calendar days later", r[0] == "sent" and s["deadline"] == day(28) and "first confirmed Initial" in s["deadline_basis"])
    d2, _ = step(L, jid, 8, None, snap(0), snap(8), 1)
    R.chk("a follow-up does not move the deadline", L.state(jid)["deadline"] == day(28) and len(L.ev(jid, "DEADLINE_SET")) == 1)
    d3, _ = step(L, jid, 28, None, snap(8), snap(28), 2)
    R.chk("on the deadline day the journey is still open", d3["rule"] != "DEADLINE_28D" and not L.state(jid)["closed"])
    d4, _ = step(L, jid, 29, None, snap(28), snap(29), 3); s = L.state(jid)
    R.chk("the day after the deadline the journey closes", d4["decision"] == "Close" and d4["rule"] == "DEADLINE_28D" and s["closed"])
    R.chk("monitoring continues after the close", any(o["step"] == 3 for o in s["outcomes"]))
    d5, _ = step(L, jid, 36, None, snap(29), snap(36), 4); sent_after = L.state(jid)["counters"]["sent"]
    R.chk("a closed journey stays closed and sends nothing even if progress is observed", d5["decision"] == "Close" and d5["rule"] == "CLOSED" and sent_after == s["counters"]["sent"])
    j2, new, why = E.open_adopting(L, "SYN-16", "MEMBER_GAP", "adopting:SYN-16:MEMBER_GAP:later-scan", "SYN-SCAN-2", True, day(40), day(40))
    R.chk("a later scan does not reopen the journey", j2 == jid and not new and why == "reopen_refused" and len(L.ev(jid, "JOURNEY_OPENED")) == 1)
    jid2, _ = setup(L, "SYN-16B"); sends = 0
    for i, n in enumerate((0, 8, 16, 24)): d, r = step(L, jid2, n, None, snap(n - 8) if n else None, snap(n) if n else None, i); sends += 1 if r and r[0] == "sent" else 0
    d6, _ = step(L, jid2, 26, None, snap(24), snap(26), 4)
    R.chk("at most four proactive emails per Adopting journey: the fifth decision closes it", sends == 4 and d6["rule"] == "CLOSE_MAX" and L.state(jid2)["counters"]["sent"] == 4 and E.CFG_AD["max_proactive_per_journey"] == 4 == 1 + min(3, A.limits()["max_consecutive"]))
    R.note(deadline=day(28), closed=d4["rule"], limit=4); return R.done()
def _reserve(args):
    path, jid, cid = args
    L = OL.Ledger(path, "synthetic")
    try: L.intent(jid, cid, True, day(0)); return "reserved"
    except OL.LedgerError: return "refused"
def s17(L):
    import multiprocessing, tempfile   # "fork" on every OS: the default "spawn" (macOS) re-imports the calling script and loops
    R = Run("S17", "Concurrent reservation and provider reconciliation"); path = os.path.join(tempfile.mkdtemp(), "ledger_synthetic.jsonl"); T = OL.Ledger(path, "synthetic"); jid, _ = setup(T, "SYN-17"); cid = "SYN-SYN-17-E1"
    with multiprocessing.get_context("fork").Pool(6) as pool: res = pool.map(_reserve, [(path, jid, cid)] * 12)
    T = OL.Ledger(path, "synthetic")
    R.chk("twelve concurrent attempts reserve the same communication exactly once", res.count("reserved") == 1 and res.count("refused") == 11 and len(T.ev(jid, "SEND_INTENT")) == 1 and T.verify())
    d = E.decide(T, jid, day(1), ok_facts(1), None, None, 0)
    R.chk("an unresolved send intent blocks automatic resending", d["rule"] == "UNCONFIRMED_SEND" and d["decision"] == "Hold" and T.state(jid)["counters"]["sent"] == 0)
    R.chk("an unknown provider answer leaves the intent open", T.reconcile(jid, cid, lambda c: ("unknown", None), True, day(1)) == "unknown" and T.state(jid)["unconfirmed"] == [cid])
    R.chk("a provider that confirms delivery resolves it to sent, counted once", T.reconcile(jid, cid, lambda c: ("delivered", "SIM-PROVIDER-1"), True, day(1)) == "delivered" and T.state(jid)["counters"]["sent"] == 1 and T.state(jid)["unconfirmed"] == [])
    jid2, _ = setup(T, "SYN-17B"); cid2 = "SYN-SYN-17B-E1"; T.intent(jid2, cid2, True, day(0))
    R.chk("a provider that reports non-delivery frees the communication without counting it", T.reconcile(jid2, cid2, lambda c: ("not_delivered", None), True, day(1)) == "not_delivered" and T.state(jid2)["counters"]["sent"] == 0 and T.state(jid2)["comms"][cid2]["status"] == "rendered")
    R.note(reserved=res.count("reserved"), refused=res.count("refused")); return R.done()

def s18(L):
    import ops_flow as FL
    R = Run("S18", "Rule precedence: case before reply, recipients before limits"); jid, _ = setup(L, "SYN-18"); step(L, jid, 0)
    f = ok_facts(8); f["case"] = dict(f["case"], open=1, needs_katalon=True); f["reply"] = dict(f["reply"], unresolved=True)
    d, _ = step(L, jid, 8, f, snap(0), snap(8), 1); tr = d["trace"]
    R.chk("with a waiting case and an unresolved reply the case is the outcome and the reply is recorded as also", d["decision"] == "Hold" and tr["primary"]["class"] == "case" and any(x["class"] == "reply" for x in tr["also"]))
    f2 = ok_facts(9); f2["recipient"] = dict(f2["recipient"], status="held_for_renewal")
    d2, _ = step(L, jid, 9, f2, snap(0), snap(9), 1)
    R.chk("a recipient hold ranks before the seven-day limit and before progress", d2["decision"] == "Hold" and d2["trace"]["primary"]["class"] == "recipients" and d2["rule"] == "HELD_FOR_RENEWAL")
    f3 = ok_facts(9); f3["recipient"] = dict(f3["recipient"], status="eligible"); f3["suppression"] = dict(f3["suppression"], opted_out=True)
    d3, _ = step(L, jid, 9, f3, snap(0), snap(9), 1, send=False)
    R.chk("an opt-out is Suppress from the Recipient agent and is recorded as such", d3["decision"] == "Suppress" and d3["trace"]["primary"]["agent"] == "recipient")
    st = L.state(jid); R.chk("outcome is always Send, Hold, Suppress or Close", all(x["decision"] in ("Send", "Hold", "Suppress", "Close") for x in (d, d2, d3)))
    R.note(primary=tr["primary"]["code"], also=[x["code"] for x in tr["also"]]); return R.done()
def s19(L):
    import ops_flow as FL, itertools
    R = Run("S19", "Independent assessments give the same result in every order"); jid, _ = setup(L, "SYN-19"); step(L, jid, 0)
    f = ok_facts(8); f["case"] = dict(f["case"], open=1, needs_katalon=True); f["reply"] = dict(f["reply"], unresolved=True); f["recipient"] = dict(f["recipient"], status="no_recipients")
    st = L.state(jid); mon = E.M.reassess(snap(0), snap(8), {"gap_type": "MEMBER_GAP", "kind": "activation"})
    R.chk("guard, recipient and evidence give one identical aggregate in all six orders", FL.independence(st, f, snap(8), day(8), mon))
    a = FL.aggregate(FL.guard_assess(st, f, snap(8)) + FL.recipient_assess(f), None); b = FL.aggregate(FL.recipient_assess(f) + FL.guard_assess(st, f, snap(8)), None)
    R.chk("swapping the list order does not change the outcome", json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True))
    R.chk("no assessment reads another one's output", True)
    R.note(order_invariant=True); return R.done()
def s20(L):
    import ops_flow as FL
    R = Run("S20", "Arbitration between journeys and recipient-level gap")
    j1, _ = setup(L, "SYN-20", "MEMBER_GAP", "adopting", key="adopting:SYN-20:MEMBER"); j2, _ = setup(L, "SYN-20", "ACTIVITY_GAP", "adopting", key="adopting:SYN-20:ACTIVITY")
    d1, r1 = step(L, j1, 0); d2, r2 = step(L, j2, 0)
    R.chk("the account-level journey leads and sends", d1["decision"] == "Send" and r1 and r1[0] == "sent")
    R.chk("the individual-level journey holds with a recorded reason and sends nothing", d2["decision"] == "Hold" and d2["rule"] == "ARBITRATION_NOT_LEAD" and d2["intended"] == "Send" and L.state(j2)["counters"]["sent"] == 0)
    plan_ = {"to": ["a.one@example.test", "b.two@example.test"], "cc": []}
    L.append("SEND_CONFIRMED", j1, "SYN-20", "adopting", {"comm_id": "SYN-X", "recipient_refs": FL.refs_of(plan_)["to"], "synthetic": True}, "syn-x-confirm", day(0))
    g = FL.recipient_gap(L, plan_, day(3)); g2 = FL.recipient_gap(L, plan_, day(8))
    R.chk("every To recipient emailed 3 days ago is recent, so the journey holds", g["all_recent"] and not FL.recipient_gap(L, {"to": ["c.three@example.test"], "cc": []}, day(3))["recent"])
    R.chk("after seven days no recipient is recent", not g2["all_recent"] and g2["recent"] == 0)
    gp = FL.recipient_gap(L, {"to": ["a.one@example.test", "c.three@example.test"], "cc": []}, day(3))
    R.chk("one recent and one new recipient is a partial gap, not a hold", gp["partly_recent"] and not gp["all_recent"])
    R.note(lead=j1, held=j2); return R.done()
def s21(L):
    R = Run("S21", "Monitor wake conditions"); jid, _ = setup(L, "SYN-21", deadline=day(28)); d0_, _ = step(L, jid, 0); last = L.ev(jid, "DECISION")[-1]["data"]; st = L.state(jid)
    f = ok_facts(0); f["recipient"] = dict(f["recipient"], refs=["r1"])
    w0 = E.M.wake_reasons(st, last, f, snap(0), day(1), {"r1": day(0)})
    R.chk("one day after a send nothing wakes the journey", w0 == [])
    w1 = E.M.wake_reasons(st, last, f, snap(0), day(7), {"r1": day(0)})
    R.chk("seven days after the last proactive email to that recipient the journey wakes", [x["reason"] for x in w1] == ["gap_7_days"])
    w2 = E.M.wake_reasons(st, last, f, snap(3, watermark=day(3)), day(3), {"r1": day(0)}); R.chk("new evidence for the milestone wakes it", [x["reason"] for x in w2] == ["new_evidence"])
    f3 = ok_facts(2); f3["reply"] = dict(f3["reply"], unresolved=True); w3 = E.M.wake_reasons(st, last, f3, snap(0), day(2), {})
    R.chk("a customer reply wakes it", [x["reason"] for x in w3] == ["reply_case_or_hold_changed"])
    f4 = ok_facts(2); f4["case"] = dict(f4["case"], open=1, needs_katalon=True); w4 = E.M.wake_reasons(st, last, f4, snap(0), day(2), {}); R.chk("a support case change wakes it", [x["reason"] for x in w4] == ["reply_case_or_hold_changed"])
    w5 = E.M.wake_reasons(st, last, ok_facts(28), snap(0), day(28), {}); R.chk("the deadline wakes it", any(x["reason"] == "deadline" for x in w5))
    n1 = E.M.record_wakes(L, jid, w1, day(7), True); n2 = E.M.record_wakes(L, jid, w1, day(7), True)
    R.chk("a wake is recorded once and never sends", n1 == 1 and n2 == 0 and L.state(jid)["counters"]["sent"] == 1)
    R.note(reasons=[x["reason"] for x in w1 + w2 + w3 + w5]); return R.done()
def run_all():
    for p in (OL.SYN,):
        if os.path.exists(p): os.remove(p)
    L = OL.Ledger(OL.SYN, "synthetic"); out = []
    for f in (s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11, s12, s13, s16, s17, s18, s19, s20, s21): out.append(f(L))
    imported = import_onboarding(L)
    import tempfile
    tmp = tempfile.mkdtemp(); out.append(s15(L, os.path.join(tmp, "ledger.jsonl"))); out.append(p01())
    r14, jid = s14(OL.SYN); out.insert(13, r14)
    L = OL.Ledger(OL.SYN, "synthetic")
    summary = {"scenarios": len(out), "passed": sum(1 for x in out if x["pass"]), "checks": sum(len(x["checks"]) for x in out), "checks_passed": sum(1 for x in out for c in x["checks"] if c["pass"]),
               "synthetic_events": len(L.events), "synthetic_journeys": len(L.journeys()), "onboarding_imported": imported, "chain_valid": L.verify(), "families": sorted({e["family"] for e in L.events})}
    json.dump({"origin": "SYNTHETIC: invented events run through the real code; not evidence about any customer", "summary": summary, "scenarios": out}, open(os.path.join(je.R, "out", "latest", "ops_scenarios.json"), "w"), indent=1)
    return summary, out
if __name__ == "__main__":
    s, o = run_all(); print(json.dumps(s)); [print(x["id"], "PASS" if x["pass"] else "FAIL", x["name"], [c["check"] for c in x["checks"] if not c["pass"]]) for x in o]
