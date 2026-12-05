#!/usr/bin/env python3
"""Progressive journey engine (Playbook section 8). Strategy progression and communication progression are separate: S1-S4 are positions in a strategy, never email numbers.
progression() is a pure function. persist() writes one STRATEGY_DECISION event per decision to the shared ledger (idempotent, replayable), keeps the journey id on replacement, and never sends.
The legacy advisor record (AR-...) and its planned emails are left untouched; the strategy record (SR-...) is versioned on its own and is the candidate to replace the advisor record after an owner decision."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strategy_engine as S, ops_ledger as OL, ops_engine as E

COMM = {"initial": "Initial Recommendation", "progressive": "Progressive Recommendation", "fu1": "FU1 Barrier Discovery", "fu2": "FU2 Value Discovery", "fu3": "FU3 Intent Clarification", "recovery": "Recovery Guidance"}
ACTIONS = ("Advance", "Skip", "Continue", "Follow-up", "Reassess", "Hold", "Defer", "Close", "Initial")

def _idx(strat, step): return int(step[1:]) if step else 99
def _selected_states(cur):
    s = (cur.get("selected") or {}).get("strategy")
    for c in cur.get("candidates") or []:
        if c["strategy"] == s: return c.get("step_states") or {}
    return {}
def _limits(family):
    cfg = S.ctx()["cfg"]
    if family == "operating": return {"max": cfg["operating"]["max_proactive"], "followups": cfg["operating"]["followups"], "approved": False}
    g = S.J("programs", "ops_guards.json")["adopting"]; return {"max": g["max_proactive_per_journey"], "followups": ["FU1", "FU2", "FU3"], "approved": True}

def progression(prior, cur, hist):
    """prior: the last strategy record of this journey or None. cur: the new decision. hist: sent counters of the journey. Returns the strategy action and, separately, the communication type (None when nothing is due)."""
    fam = hist.get("family") or cur.get("stage", "").lower(); lim = _limits(fam); sent = hist.get("sent", 0); fu = hist.get("consecutive_followups", 0)
    out = lambda a, why, rule, comm=None: {"action": a, "comm_type": COMM.get(comm) if comm else None, "reason": why, "rule": rule, "strategy_position": (cur.get("selected") or {}).get("entry_step"), "communication_position": sent + (1 if comm else 0)}
    if hist.get("closed"): return out("Close", "journey already closed: never reopened automatically", "CLOSED")
    if hist.get("paused"): return out("Hold", "a customer reply or open case is unresolved: no outreach until it is handled", "REPLY_HOLD")
    if hist.get("suppressed"): return out("Hold", "suppressed: %s" % hist["suppressed"], "SUPPRESSED")
    if hist.get("stale"): return out("Hold", "evidence is older than the freshness limit: refresh before any decision", "EVIDENCE_STALE")
    if hist.get("deferred"): return out("Hold", "customer asked for later or no need: deferred, silence is unknown", "DEFERRED")
    if fam == "adopting" and cur.get("reached_operating"): return out("Close", "Operating reached: the Adopting journey closes and monitoring continues", "OPERATING_REACHED")
    sel = cur.get("selected"); vers = cur.get("versions")
    if prior and prior.get("versions") != vers:
        chg = (not sel) or prior.get("strategy") != sel["strategy"] or prior.get("entry_step") != sel["entry_step"]
        r = out("Reassess", ("relevant change: versioned replacement recorded" if chg else "no relevant change: recommendation kept") + "; keep the journey, counters and deadline; a release never triggers an email by itself", "VERSION_CHANGED"); r["replacement"] = chg; return r
    if prior and prior.get("strategy") == "PT" and not hist.get("closed"):
        # Participation-to-Capability continuity: the same journey, counters and deadline carry on. Participation is complete when its opportunity is no longer present in the assessment.
        pa = cur.get("participation") or {}; kinds = {x["kind"] for x in pa.get("assessed") or []}; done = bool(prior.get("participation_kind")) and prior["participation_kind"] not in kinds and pa.get("state") != "not_applicable"
        capr = (cur.get("capability_outcome") == "Recommend") and bool(cur.get("capability_selected")); ppr = pa.get("state") == "ready"
        if done and capr: return out("Advance", "participation opportunity (%s) is no longer present: the workflow was reassessed and a capability opportunity exists, so the same journey moves to it; counters and deadline are kept" % prior["participation_kind"], "PARTICIPATION_TO_CAPABILITY", "progressive" if sent < lim["max"] else None) if sent < lim["max"] else out("Close", "proactive cap reached; participation progress is recorded", "CAP")
        if done and ppr: return out("Continue", "the earlier participation opportunity is resolved and another is supported: continue participation guidance in the same journey", "PARTICIPATION_NEXT", "progressive" if sent < lim["max"] else None) if sent < lim["max"] else out("Close", "proactive cap reached", "CAP")
        if done: return out("Close", "participation opportunity is resolved and no capability opportunity exists: close and monitor; no new intervention is started to reset the email allowance", "PARTICIPATION_RESOLVED")
    if prior and prior.get("unsent_replacement") and sel and sent < lim["max"]: return out("Reassess", "the replacement recommendation from the release review is now due", "REPLACEMENT_DUE", "progressive")
    if cur.get("mode") == "Recover" and not sel: return out("Hold", "colour change is an investigation trigger: check cases and replies first; no email until the investigation names a barrier", "RECOVER_INVESTIGATE")
    if not sel:
        if any(c.get("status") == "complete" for c in cur.get("candidates") or []) and prior and prior.get("strategy"):
            if fam == "operating": r = out("Defer", "Operating intervention complete: proposed 30-day development cooldown, shadow only and not approved", "COOLDOWN_PROPOSED"); r["cooldown_days"] = S.ctx()["cfg"]["operating"]["development_cooldown_days"]; r["approved"] = False; return r
            return out("Reassess", "strategy completed but the gap remains: reassess; no automatic new intervention and no reopening", "STRATEGY_COMPLETE")
        if prior and prior.get("outcome") == "Recommend": return out("Hold", "the earlier recommendation no longer has verified evidence: hold and verify; no recommendation is better than a wrong one", "EVIDENCE_LOST")
        return out("Hold", cur.get("outcome_reason") or "no recommendation", "NO_RECOMMENDATION")
    if not prior or not prior.get("strategy"):
        return out("Initial", "first recommendation for this journey", "FIRST", "initial") if lim["max"] > sent else out("Close", "proactive cap reached", "CAP")
    if prior.get("gap_type") != cur.get("gap_type") and cur.get("gap_type"): return out("Reassess", "gap type changed: replace the recommendation, keep the journey id and counters", "GAP_CHANGED", "progressive" if sent < lim["max"] else None)
    if prior["strategy"] != sel["strategy"]: return out("Reassess", "a different strategy is now the only eligible choice: replace the record, keep counters and deadline", "STRATEGY_CHANGED", "progressive" if sent < lim["max"] else None)
    pi, ci = _idx(prior["strategy"], prior["entry_step"]), _idx(sel["strategy"], sel["entry_step"]); st = _selected_states(cur).get(sel["entry_step"])
    if ci > pi:
        skipped = [k for k, v in _selected_states(cur).items() if pi <= _idx(None, k) < ci and v == "completed"]
        a = "Skip" if ci - pi > 1 else "Advance"
        return out(a, "completion evidence for %s; next step is %s" % (prior["entry_step"], sel["entry_step"]) + ("; steps passed on evidence: " + ", ".join(skipped) if len(skipped) > 1 else ""), a.upper(), "progressive" if sent < lim["max"] else None) if sent < lim["max"] else out("Close", "proactive cap reached; progress is recorded", "CAP")
    if st == "partial": return out("Continue", "partial progress on %s: continue the same step, do not repeat the first ask" % sel["entry_step"], "CONTINUE", "progressive") if sent < lim["max"] else out("Close", "proactive cap reached", "CAP")
    if st == "not_started":
        if sent == 0: return out("Initial", "the first recommendation is still unsent: nothing to follow up yet", "FIRST_PENDING", "initial") if lim["max"] > 0 else out("Close", "proactive cap reached", "CAP")
        nxt = ("fu1", "fu2", "fu3")[min(fu, 2)] if fu < 3 else None
        if nxt is None or sent >= lim["max"] or COMM[nxt][:3].upper() not in lim["followups"]:
            return out("Close", "follow-up sequence exhausted or not allowed (limit %d proactive; follow-ups %s%s)" % (lim["max"], "/".join(lim["followups"]), "" if lim["approved"] else ", proposed policy"), "FOLLOWUP_LIMIT")
        return out("Follow-up", "reliable evidence of no progress on %s: %s" % (sel["entry_step"], {"fu1": "learn the barrier", "fu2": "restate the value", "fu3": "clarify intent if allowed"}[nxt]), nxt.upper(), nxt)
    return out("Hold", "evidence for %s is unknown or stale: verify before any communication" % sel["entry_step"], "EVIDENCE_UNKNOWN")

def snapshot(out):
    """Ledger-safe snapshot: no 'name' keys (privacy lint), selected and rejected candidates, gates, scores, exclusions, rationale, targets, entry step, expected behaviour."""
    def clean(o):
        if isinstance(o, dict): return {{"name": "label", "to": "colour_to", "from": "colour_from"}.get(k, k): clean(v) for k, v in o.items()}
        if isinstance(o, list): return [clean(x) for x in o]
        return o
    keep = ("stage", "gap_type", "mode", "need", "need_reason", "outcome", "outcome_reason", "selected", "candidates", "missing_evidence", "workflows", "versions", "operating_flags", "limitations", "participation", "intervention", "overall_outcome", "capability_outcome", "capability_selected")
    return clean({k: out[k] for k in keep if k in out})

def persist(L, out, now, scan_date, synthetic=False, trigger_key=None, jid=None, stale=False, deferred=False):
    """One idempotent write. The digest covers the decision content, not the time, so the same inputs replay to the same record."""
    aid = out["account_id"]; fam = "adopting" if out["stage"] == "Adopting" else "operating"
    if jid is None:
        if fam == "adopting":
            tk = trigger_key or "adopting:%s:%s:%s" % (aid, out["gap_type"], scan_date); jid = L.find_trigger(tk) or E.open_adopting(L, aid, out["gap_type"], tk, scan_date, synthetic, now, now)[0]
        else:
            tk = trigger_key or "operating:%s:%s" % (aid, scan_date); jid = L.find_trigger(tk) or L.open_journey(aid, "operating", "Operating", tk, "operating_scan", scan_date, synthetic, now, None)[0]
    st = L.state(jid); prior_ev = st["strategy"][-1] if st["strategy"] else None
    prior = None
    if prior_ev:
        pe = [e for e in L.ev(jid, "STRATEGY_DECISION")][-1]["data"]; prior = {"strategy": pe.get("strategy"), "entry_step": pe.get("entry_step"), "outcome": pe["outcome"], "gap_type": pe.get("gap_type"), "versions": pe.get("versions"), "unsent_replacement": pe.get("unsent_replacement"), "participation_kind": (((pe.get("snapshot") or {}).get("selected")) or {}).get("participation_kind")}
    sel = out.get("selected"); core = {"strategy": sel and sel["strategy"], "entry": sel and sel["entry_step"], "outcome": out["outcome"], "mode": out.get("mode"), "gap": out.get("gap_type"), "versions": out["versions"], "states": _selected_states(out), "wm": scan_date}
    dg = S.digest(core); hist = {"family": fam, "sent": st["counters"]["sent"], "consecutive_followups": st["counters"]["consecutive_followups"], "closed": st["closed"], "paused": st["paused"], "suppressed": st["suppressed"], "stale": stale, "deferred": deferred or any(x["kind"] in ("later", "declined") for x in st["signals"])}
    prog = progression(prior, out, hist)
    ver = (prior_ev["version"] + 1) if (prior_ev and prior_ev["digest"] != dg) else (prior_ev["version"] if prior_ev else 1)
    rec_id = ("SR-" + dg[:10]) if sel else None; sup = prior_ev["rec_id"] if (prior_ev and prior_ev.get("rec_id") and rec_id and prior_ev["rec_id"] != rec_id) else None
    data = {"rec_id": rec_id, "version": ver, "supersedes": sup, "digest": dg, "strategy": core["strategy"], "entry_step": core["entry"], "outcome": out["outcome"], "mode": out.get("mode"), "gap_type": out.get("gap_type"), "versions": out["versions"],
            "progression": {k: prog[k] for k in ("action", "comm_type", "rule", "reason", "strategy_position", "communication_position")}, "unsent_replacement": bool(prog.get("replacement")), "snapshot": snapshot(out), "causality": "not claimed", "synthetic": synthetic}
    e, dup = L.append("STRATEGY_DECISION", jid, aid, fam, data, "strat:%s:%s" % (jid, dg), now)
    if dup: prog = dict(prog, **{k: e["data"]["progression"][k] for k in ("action", "rule", "reason")}, comm_type=e["data"]["progression"]["comm_type"])   # an idempotent replay reports what was recorded
    return {"journey_id": jid, "duplicate": dup, "progression": prog, "rec_id": rec_id, "version": ver, "supersedes": sup, "digest": dg}

def close_on_operating(L, aid, now, scan_date, synthetic=False):
    """Operating reached: every open Adopting journey of the account closes with rule OPERATING_REACHED; monitoring continues; never reopened automatically."""
    closed = []
    for j in L.journeys():
        o = L.ev(j, "JOURNEY_OPENED")
        if o and o[0]["account_id"] == aid and o[0]["family"] == "adopting" and not L.ev(j, "JOURNEY_CLOSED"):
            L.append("JOURNEY_CLOSED", j, aid, "adopting", {"reason": "Operating reached: Adopting closes, stability is monitored", "rule": "OPERATING_REACHED", "synthetic": synthetic}, "close:" + j, now); closed.append(j)
    return closed
