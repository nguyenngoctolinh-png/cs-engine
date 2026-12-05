#!/usr/bin/env python3
"""Decision and release layer over the shared ledger (Linh, 4 Dec 2026). Reuses the accepted transitions: adopting_advisor.journey_step for Adopting and journey_transitions.json (journey_engine.predicates)
for Onboarding. Adds: ledger-derived counters, outcome reassessment before every communication, the twelve release guards, and a gateway that can never send in shadow mode.
Decisions are Send, Hold, Suppress or Close (Pause and Wait are Hold with a reason code). A Send that is not releasable is recorded as Hold with intended 'Send' and the blocking guards."""
import datetime, hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import journey_engine as je
import adopting_advisor as A
import ops_guards as G
import ops_monitor as M
import ops_ledger as OL
import ops_flow as FL
CFG_AD = G.CFG["adopting"]
NORM = {"EXIT": ("Close", "Operating reached"), "STOP_REROUTE": ("Close", "no longer qualifies: reroute"), "STOP_RECOMMENDATION": ("Close", "customer declined the recommendation"), "CLOSE_MAX": ("Close", "initial and three follow-ups sent"),
        "PAUSE_OUTREACH": ("Hold", "unresolved human reply"), "WAIT_RESPECT_LATER": ("Hold", "customer asked for later"), "WAIT_MIN_GAP": ("Hold", "minimum gap between sends"), "HOLD": ("Hold", "hold or case waiting for Katalon"),
        "BLOCK_CROSS_JOURNEY_CAP": ("Hold", "cross-journey cap reached"), "HOLD_INSUFFICIENT_EVIDENCE": ("Hold", "insufficient evidence"), "REASSESS_NO_AUTO_FOLLOWUP": ("Hold", "progress observed: reassess, no automatic follow-up")}
def _days(a, b): return (OL.je.T(b + "T00:00:00" if len(b) == 10 else b) - OL.je.T(a if "T" in a else a + "T00:00:00")).days

def next_comm(st):
    c = sorted([x for x in st["comms"].values() if x["status"] in ("planned", "rendered")], key=lambda x: x["seq_no"])
    return c[0] if c else None

def decide(L, jid, now, facts, base=None, cur=None, step=0, assessment=None, mode="shadow"):
    syn = L.scope == "synthetic"; st = L.state(jid); fam = st["family"]; rec = st["recs"].get(st["active_rec"]) if st["active_rec"] else None
    aid = st["account_id"]; nxt = next_comm(st)
    mon = M.reassess(base, cur, {"gap_type": rec["gap_type"] if rec else None, "kind": rec["kind"] if rec else None}) if rec and (base or cur) else (M.reassess(None, None, {"gap_type": None}) if rec else None)
    if mon and (base or cur):
        L.append("OUTCOME_OBSERVED", jid, aid, fam, {"step": step, "class": mon["klass"], "progress": mon["progress"], "performed_action": mon["performed_action"], "gap_open": mon["gap_open"], "reached_operating": mon["reached_operating"], "relevant": mon["relevant"],
                 "intervention": mon["intervention"], "summary": mon["summary"], "causality": "not claimed", "synthetic": syn}, "outcome:%s:%d" % (jid, step), now)
    guards = None; rule = None; decision = None; intended = None; reason = None; raw = None
    sg = (cur or {})
    if st["closed"]: decision, rule, reason = "Close", "CLOSED", "journey already closed; never restarted automatically"
    elif st["unconfirmed"]: decision, rule, reason = "Hold", "UNCONFIRMED_SEND", "a send was started and not confirmed (%s): reconcile with the delivery log before anything is sent; never resent automatically" % ", ".join(st["unconfirmed"])
    elif st["suppressed"]: decision, rule, reason = "Suppress", "SUPPRESSED", "suppressed: " + st["suppressed"]
    elif fam == "adopting" and st["deadline"] and now[:10] > st["deadline"]: decision, rule, reason = "Close", "DEADLINE_28D", "28-day intervention deadline (%s) reached: the journey closes, account monitoring continues, and it is never reopened automatically" % st["deadline"]
    elif rec is None: decision, rule, reason = "Hold", "NO_RECOMMENDATION", "no recommendation record is persisted"
    elif cur and sg.get("gap_type") and sg["gap_type"] != rec["gap_type"]: decision, rule, reason = "Hold", "GAP_TYPE_CHANGED", "the gap type changed: record a superseding recommendation before the next communication"
    elif fam == "adopting":
        sent_total = (facts.get("history") or {}).get("total_sent"); last = st["counters"]["last_sent_ts"]
        s_ = {"sent": st["counters"]["sent"], "sent_total": sent_total if sent_total is not None else st["counters"]["sent"], "days_since_last": _days(last, now) if last else 99,
              "progress": mon["progress"] if mon else "Stalled", "both_conditions_met": bool(mon and mon["reached_operating"] is True), "reply": bool(st["paused"] or (facts.get("reply") or {}).get("unresolved")),
              "later": any(x["kind"] == "later" for x in st["signals"]), "declined": any(x["kind"] == "declined" for x in st["signals"]), "no_longer_qualifies": bool(cur and cur.get("lifecycle_ok") is False),
              "hold": bool((facts.get("hold") or {}).get("listed") or (facts.get("case") or {}).get("needs_katalon")), "evidence_ok": not (mon and mon["evidence"] == "insufficient" and st["counters"]["sent"] > 0)}
        raw = A.journey_step(s_); rule = raw
        if raw.startswith("SEND_"): decision, reason = "Send", "next communication is due"
        else: decision, reason = NORM[raw]
    else:
        hist_ts = list((facts.get("history") or {}).get("sent_ts") or [])   # verified earlier manual sends count toward the caps and the 7-day gap
        sent_ts = [x["sent_ts"] for x in st["comms"].values() if x["status"] == "sent"] + hist_ts
        ctx = {"family": "new_account", "counters": {"consecutive_followups": st["counters"]["consecutive_followups"], "total_proactive": st["counters"]["total_proactive"] + len(hist_ts)}, "closed": st["closed"], "deadline": st["deadline"],
               "emails": [{"ts": t, "status": "sent"} for t in sent_ts] or [{"ts": now, "status": "preview"}]}
        a = assessment or {"status": "Insufficient Evidence", "achieved_milestone": None}
        sg2 = {"suppressed": bool(st["suppressed"]), "human_reply": bool(st["paused"]), "customer_waiting": bool((facts.get("case") or {}).get("needs_katalon") or (facts.get("hold") or {}).get("listed"))}
        pr, _ = je.predicates(ctx, a, sg2, now + "T00:00" if len(now) == 10 else now)
        first = assessment is None and st["counters"]["sent"] == 0   # no assessment is possible before any email: the first email is not a matrix transition
        pre = next((x for x in je.MATRIX["rules"] if x["id"] in ("T02", "T03", "T04", "T05", "T07", "T08") and pr[x["when"]]), None)
        if first and not pre and hist_ts and pr["rate_limited"]: pre = next(x for x in je.MATRIX["rules"] if x["id"] == "T10")
        if first and not pre:
            if hist_ts: decision, rule, reason = "Hold", "HISTORY_NO_BASELINE", "earlier manual email(s) exist but what they recommended was not recorded: progress cannot be assessed and no history is inferred"
            else: decision, rule, reason, raw = "Send", "SEND_INITIAL", "no earlier email is known and the first milestone email is planned", "E1"
        else:
            r = pre or next(x for x in je.MATRIX["rules"] if x["id"] != "T17" and pr[x["when"]]); rule = r["id"]; decision = r["decision"] if r["decision"] != "Pause" else "Hold"; reason = r["reason"]
            if decision == "Send": raw = r["email"]
    arb = FL.arbitrate(L, aid, jid, (facts.get("lifecycle") or {}).get("stage")) if not st["closed"] else None
    pre = (decision, rule)
    decision, rule, reason, trace = FL.resolve(st, facts, cur, now, mon, decision, rule, reason, (facts.get("recipient") or {}).get("gap"), arb)
    if decision != pre[0] and pre[0] == "Send": intended = "Send"
    if decision == "Send":
        if not nxt: decision, rule, reason = "Hold", "NO_PLANNED_COMMUNICATION", "no planned communication is left to send"
        else:
            f = dict(facts); f["rec"] = {"persisted": True, "active_rec": st["active_rec"], "comm_rec": nxt["rec_id"]}; f["locale"] = nxt["locale"]
            guards = G.evaluate(f, now, "release"); rel = G.release(guards)
            if not rel["eligible"]: intended, decision, reason = "Send", "Hold", "release blocked by %d guard(s): %s" % (len(rel["blockers"]), ", ".join(b["guard"] for b in rel["blockers"])); rule = "RELEASE_BLOCKED"
    elif intended == "Send" and nxt:    # the flow held a due Send before release: the release guards are still evaluated so every blocker is on the record
        f = dict(facts); f["rec"] = {"persisted": True, "active_rec": st["active_rec"], "comm_rec": nxt["rec_id"]}; f["locale"] = nxt["locale"]; guards = G.evaluate(f, now, "release")
    d = {"decision": decision, "intended": intended, "trace": trace, "evidence_wm": (cur or {}).get("watermark") or (facts.get("evidence") or {}).get("watermark"),
         "signals": {"reply": bool(st["paused"] or (facts.get("reply") or {}).get("unresolved")), "case": bool((facts.get("case") or {}).get("needs_katalon")), "hold": bool((facts.get("hold") or {}).get("listed"))}, "rule": rule, "reason": reason, "comm_id": nxt["comm_id"] if (nxt and (decision == "Send" or intended)) else None, "mode": mode, "synthetic": syn,
         "guards": ({"pass": [g["id"] for g in guards if g["state"] == "pass"], "fail": [g["id"] for g in guards if g["state"] == "fail"], "unknown": [g["id"] for g in guards if g["state"] == "unknown"]} if guards else None)}
    sig = hashlib.sha256(json.dumps([d["decision"], d["rule"], d["comm_id"], (cur or {}).get("as_of"), (facts.get("evidence") or {}).get("as_of"), step, st["counters"]["sent"]], sort_keys=True).encode()).hexdigest()[:16]
    L.append("DECISION", jid, aid, fam, d, "decision:%s:%s" % (jid, sig), now)
    if decision == "Close" and not st["closed"]: L.append("JOURNEY_CLOSED", jid, aid, fam, {"reason": reason, "rule": rule, "synthetic": syn}, "close:" + jid, now)
    return dict(d, guards_detail=guards, monitor=mon)

def send(L, jid, comm_id, guards, now, mode, authorization=None, deliver=None, recipient_refs=None):
    """The only path to a send. Real ledger in shadow mode: always blocked. Needs every guard to pass, production mode in the real ledger, an authorization id, and a delivery callable."""
    syn = L.scope == "synthetic"; st = L.state(jid); first = L.ev(jid)[0]
    rel = G.release(guards); reasons = [b["guard"] + ": " + b["state"] for b in rel["blockers"]]
    if not syn and mode != "production": reasons.append("mode: shadow, production sending is not enabled")
    if not syn and not authorization: reasons.append("no production authorization")
    if reasons or deliver is None:
        L.append("SEND_BLOCKED", jid, first["account_id"], first["family"], {"comm_id": comm_id, "reasons": reasons or ["no delivery channel"], "synthetic": syn}, "blocked:%s:%s" % (comm_id, now), now); return "blocked", reasons
    L.intent(jid, comm_id, syn, now)
    ok, info = deliver(comm_id)
    if ok and first["family"] == "adopting" and st["comms"][comm_id]["seq_no"] == 1 and not st["deadline"]:
        L.append("DEADLINE_SET", jid, first["account_id"], "adopting", {"deadline": (datetime.date.fromisoformat(now[:10]) + datetime.timedelta(days=CFG_AD["deadline_days"])).isoformat(), "basis": "first confirmed Initial Email send + %d calendar days" % CFG_AD["deadline_days"], "synthetic": syn}, "dl28:" + jid, now)
    if ok: L.append("SEND_CONFIRMED", jid, first["account_id"], first["family"], {"comm_id": comm_id, "provider_ref": info, "synthetic": syn, "mode": mode if not syn else "simulated", "authorization_id": (authorization or {}).get("id"), "recipient_refs": sorted(recipient_refs or [])}, "confirm:%s:%d" % (comm_id, L.state(jid)["comms"][comm_id]["attempts"]), now); return "sent", []
    L.append("SEND_FAILED", jid, first["account_id"], first["family"], {"comm_id": comm_id, "reason": info, "synthetic": syn}, "failed:%s:%d" % (comm_id, L.state(jid)["comms"][comm_id]["attempts"]), now); return "failed", [info]

def open_adopting(L, aid, gap, trigger_key, trigger_id, synthetic, ts, now):
    """Open an Adopting journey for a trigger. A deadline-closed journey for the same account and gap is never reopened by a later scan: the refusal is recorded on the closed journey and monitoring continues there."""
    for jid in L.journeys():
        o = L.ev(jid, "JOURNEY_OPENED")
        if o and o[0]["account_id"] == aid and o[0]["family"] == "adopting" and o[0]["data"].get("gap_type") == gap and any(c["data"].get("rule") == "DEADLINE_28D" for c in L.ev(jid, "JOURNEY_CLOSED")):
            L.append("SIGNAL", jid, aid, "adopting", {"kind": "reopen_refused", "trigger_key": trigger_key, "reason": "deadline reached: no automatic reopening", "synthetic": synthetic}, "reopen:%s:%s" % (jid, trigger_key), now)
            return jid, False, "reopen_refused"
    j, new = L.open_journey(aid, "adopting", "Adopting", trigger_key, "adopting_scan", trigger_id, synthetic, ts, gap)
    return j, new, ("opened" if new else "duplicate_trigger")
