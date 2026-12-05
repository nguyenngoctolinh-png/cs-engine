#!/usr/bin/env python3
"""Shared release guards (Linh, 4 Dec 2026): twelve mandatory conditions evaluated from a plain facts dict. Pure function, no I/O except gather_real().
Each guard returns pass, fail or unknown. Only positive evidence passes. A missing fact, a stale feed or an unreadable source is unknown and blocks release.
release(guards) is eligible only when every guard passes; production sending additionally needs mode 'production' (ops_engine.send)."""
import datetime, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import journey_engine as je
import adopting_advisor as A
CFG = json.load(open(os.path.join(je.R, "programs", "ops_guards.json")))
POL = CFG["source_policies"]; RV = CFG["revalidation"]
GUARDS = [("lifecycle", "Account lifecycle eligibility"), ("hold", "Communication hold"), ("case", "Support-case status"), ("reply", "Human replies"), ("recipient", "Recipient eligibility and privacy"),
          ("suppression", "Opt-out and bounce suppression"), ("cap", "Cross-journey communication limits"), ("freshness", "Evidence freshness"), ("entitlement", "Feature entitlement and prerequisites"),
          ("language", "Language authorization"), ("record", "Recommendation record current and persisted"), ("authorization", "Explicit production authorization")]
# which sources each guard reads (policy keys in programs/ops_guards.json)
SOURCES = {"lifecycle": ["lifecycle", "subscription"], "hold": ["hold"], "case": ["case"], "reply": ["reply"], "recipient": ["recipient_eligibility", "license_assignment"], "suppression": ["suppression"], "cap": ["send_history"],
           "freshness": ["usage_evidence", "recommendation_evidence"], "entitlement": ["entitlement"]}
def T(x):
    x = str(x); return datetime.datetime.fromisoformat(x if "T" in x else x[:10] + "T00:00:00")   # a date without a time is the start of that day
D = lambda s: datetime.date.fromisoformat(str(s)[:10])
def age_h(ts, now): return None if not ts else (T(now) - T(ts)).total_seconds() / 3600
def _src(key, fact, now, phase):
    """One source against its policy. Returns (state, why, times); state is pass, stale or unknown. The four times are never mixed: age is read from the watermark when the policy needs one."""
    p = POL[key]; obs = fact.get("as_of") or fact.get("observed_at"); wm = fact.get("watermark"); times = {"observed_at": obs, "ingested_at": fact.get("ingested_at"), "watermark": wm, "evaluated_at": str(now)}
    if "max_age_hours" in p:
        basis = wm or (None if p.get("watermark_required") else obs)
        if not basis: return "unknown", "%s: no source watermark, so freshness cannot be proven" % p["label"], times
        a = age_h(basis, now)
        return ("pass" if a <= p["max_age_hours"] else "stale"), "%s: %s %s, %.0f h old, limit %d h" % (p["label"], "watermark" if wm else "observed", basis, a, p["max_age_hours"]), times
    if phase == "release":
        ck = fact.get("checked_at"); times["checked_at"] = ck
        if not ck: return "unknown", "%s: must be re-read at release time; no check at send time" % p["label"], times
        a = age_h(ck, now)
        return ("pass" if a * 60 <= RV["release_max_minutes"] else "stale"), "%s: checked %s, %.0f min ago, limit %d min" % (p["label"], ck, a * 60, RV["release_max_minutes"]), times
    if not obs: return "unknown", "%s: no observation" % p["label"], times
    a = age_h(obs, now)
    return ("pass" if a <= RV["readiness_max_age_hours"] else "stale"), "%s: observed %s, %.0f h old; revalidate at release" % (p["label"], obs, a), times
def _r(state, why, source, asof=None, times=None, pending=False): return {"state": state, "why": why, "source": source, "as_of": asof, "times": times or {}, "revalidate_pending": pending}
def _combine(parts, source, asof, pending):
    """parts: [(state, why, times)]. Any unknown -> unknown, any stale -> fail, else pass."""
    st = "unknown" if any(p[0] == "unknown" for p in parts) else ("fail" if any(p[0] == "stale" for p in parts) else "pass")
    why = "; ".join(p[1] for p in parts if p[0] != "pass") or "; ".join(p[1] for p in parts)
    return st, why, {k: v for p in parts for k, v in p[2].items()}

def evaluate(f, now, phase="readiness"):
    """f: facts dict. phase 'readiness' accepts recent observations of revalidate-class sources and flags them pending; phase 'release' needs a check at send time. Returns twelve guard results."""
    out = {}
    def src(gid, keys, facts_, ok_fn=None):
        return [_src(k, fa, now, phase) for k, fa in zip(keys, facts_)]
    lc = f.get("lifecycle") or {}
    if lc.get("eligible") is None: out["lifecycle"] = _r("unknown", "stage or subscription not read", "scope file")
    else:
        parts = [_src("lifecycle", lc, now, phase), _src("subscription", dict(lc, watermark=lc.get("subscription_watermark", lc.get("watermark"))), now, phase)]
        st, why, tm = _combine(parts, "scope file", lc.get("as_of"), False)
        if st == "pass" and not lc["eligible"]: st, why = "fail", lc.get("why", "")
        out["lifecycle"] = _r(st, why if st != "pass" else lc.get("why", why), "scope file", lc.get("as_of"), tm)
    def rv(gid, key, fact, label, fail_if=None, fail_why="", pass_why=""):
        st, why, tm = _src(key, fact, now, phase); pend = phase == "readiness"
        if fail_if: return _r("fail", fail_why, label, fact.get("as_of"), tm)
        return _r(st if st != "stale" else "unknown", why if st != "pass" else (pass_why + " (" + why + ")"), label, fact.get("as_of"), tm, pend and st == "pass")
    h = f.get("hold") or {}
    out["hold"] = _r("unknown", "hold list not read", "email_holds.json") if h.get("listed") is None else rv("hold", "hold", h, "email_holds.json", h["listed"], "account is on the hold list", "not on the hold list")
    c = f.get("case") or {}
    if c.get("as_of") is None or c.get("open") is None: out["case"] = _r("unknown", "no support-case feed", "SFDC open cases")
    elif c.get("needs_katalon"): out["case"] = _r("fail", "an open case waits for Katalon: answer it before any proactive email", "SFDC open cases", c["as_of"], _src("case", c, now, phase)[2])
    elif c["open"] and c.get("needs_katalon") is None: out["case"] = _r("unknown", "%d open case(s): the feed has no status or owner, so it cannot say whether Katalon must act" % c["open"], "SFDC open cases", c["as_of"], _src("case", c, now, phase)[2])
    else: out["case"] = rv("case", "case", c, "SFDC open cases", False, "", "no open case waiting for Katalon")
    r = f.get("reply") or {}
    out["reply"] = _r("unknown", "no reply feed", "reply feed") if (r.get("unresolved") is None or r.get("as_of") is None) else rv("reply", "reply", r, "reply feed", r["unresolved"], "an unresolved human reply pauses outreach", "no unresolved reply")
    rc = f.get("recipient") or {}
    if rc.get("status") is None: out["recipient"] = _r("unknown", "no recipient plan for this account", "recipient plan")
    else:
        parts = [_src("recipient_eligibility", rc, now, phase), _src("license_assignment", dict(rc, watermark=rc.get("license_watermark"), as_of=rc.get("license_observed_at") or rc.get("as_of")), now, phase)]
        st, why, tm = _combine(parts, "recipient plan", rc.get("as_of"), False)
        if rc["status"] != "eligible": st, why = "fail", "no eligible recipient (%s)" % rc["status"]
        out["recipient"] = _r(st, why, "recipient plan", rc.get("as_of"), tm, phase == "readiness" and st == "pass")
    sp = f.get("suppression") or {}
    out["suppression"] = _r("unknown", "opt-out or bounce not checked (a send-time check against the live source is required)", "SFDC opt-out and Gmail bounces") if (sp.get("opted_out") is None or sp.get("bounced") is None) else rv("suppression", "suppression", sp, "SFDC opt-out and Gmail bounces", sp["opted_out"] or sp["bounced"], "opted out or bounced", "not opted out, no bounce")
    hs = f.get("history") or {}; L = A.limits()
    if hs.get("complete_through") is None or hs.get("total_sent") is None: out["cap"] = _r("unknown", "no complete send history: %s" % (hs.get("gap") or "before the ledger existed, sends were made by hand"), "send history")
    else:
        gap = None if not hs.get("last_sent") else (D(now) - D(hs["last_sent"])).days
        fh = dict(hs, as_of=hs["complete_through"])
        ub = hs.get("total_is_upper_bound")
        if ub and hs["total_sent"] >= L["total_proactive"]: out["cap"] = _r("unknown", "the mailbox shows %d mails to this account (type of each not read, so an upper bound); the cap of %d cannot be called reached or clear" % (hs["total_sent"], L["total_proactive"]), "send history", hs["complete_through"])
        elif ub and gap is not None and gap < L["min_gap_days"]: out["cap"] = _r("unknown", "the latest mailbox mail was %d day(s) ago; its type is not read, so the %d-day gap cannot be called clear" % (gap, L["min_gap_days"]), "send history", hs["complete_through"])
        elif hs["total_sent"] >= L["total_proactive"]: out["cap"] = _r("fail", "cross-journey cap reached: %d of %d" % (hs["total_sent"], L["total_proactive"]), "send history", hs["complete_through"])
        elif gap is not None and gap < L["min_gap_days"]: out["cap"] = _r("fail", "last proactive email %d day(s) ago; minimum gap %d" % (gap, L["min_gap_days"]), "send history", hs["complete_through"])
        else: out["cap"] = rv("cap", "send_history", fh, "send history", False, "", "under the caps")
    ev = f.get("evidence") or {}
    if not ev.get("as_of") and not ev.get("watermark"): out["freshness"] = _r("unknown", "no evidence observation", "scan_adopting and step_check")
    else:
        parts = [_src("usage_evidence", ev, now, phase), _src("recommendation_evidence", dict(ev, watermark=ev.get("rec_watermark", ev.get("watermark"))), now, phase)]
        st, why, tm = _combine(parts, "scan_adopting and step_check", ev.get("as_of"), False)
        out["freshness"] = _r(st, why, "scan_adopting and step_check", ev.get("as_of"), tm)
    en = f.get("entitlement") or {}; st = en.get("state")
    if st in ("not_needed", "verified"): out["entitlement"] = _r("pass", en.get("why", ""), "feature entitlement review", en.get("as_of"), None, phase == "readiness" and st == "verified")
    elif st in ("held", "prereq_missing"): out["entitlement"] = _r("fail", en.get("why", ""), "feature entitlement review")
    else: out["entitlement"] = _r("unknown", en.get("why") or "entitlement not verified on the admin page", "feature entitlement review")
    loc = f.get("locale")
    if loc is None: out["language"] = _r("unknown", "no locale", "localization packs")
    else: out["language"] = _r("pass" if loc in CFG["languages_authorized"] else "fail", "English" if loc in CFG["languages_authorized"] else "%s is machine-drafted and awaits qualified linguistic review" % loc, "localization packs")
    rr = f.get("rec") or {}
    if rr.get("persisted") is None: out["record"] = _r("unknown", "recommendation record not looked up in the ledger", "ledger")
    elif not rr["persisted"]: out["record"] = _r("fail", "the record is not persisted in the ledger", "ledger")
    elif rr.get("comm_rec") != rr.get("active_rec"): out["record"] = _r("fail", "the planned communication belongs to a superseded record", "ledger")
    else: out["record"] = _r("pass", "active record %s is persisted" % rr["active_rec"], "ledger")
    au = f.get("authorization") or {}
    out["authorization"] = _r("pass", "authorization %s" % au["id"], "authorization record") if au.get("granted") and au.get("id") else _r("fail", "explicit authorization from Linh not given", "authorization record")
    return [dict(id=g, name=n, **out[g]) for g, n in GUARDS]

def readiness(guards):
    """Operationally ready, excluding authorization: every other guard passes (observations of revalidate-class sources may be 'pending revalidation'). This is never production eligibility."""
    b = [g for g in guards if g["id"] != "authorization" and g["state"] != "pass"]
    return {"ready_excluding_authorization": not b, "blockers": [{"guard": g["id"], "state": g["state"], "why": g["why"]} for g in b], "revalidate_at_release": [g["id"] for g in guards if g.get("revalidate_pending")]}

def release(guards):
    """Production eligibility: every guard passes, no observation is still pending revalidation, and authorization is granted."""
    b = [{"guard": g["id"], "name": g["name"], "state": g["state"], "why": g["why"]} for g in guards if g["state"] != "pass"] + [{"guard": g["id"], "name": g["name"], "state": "unknown", "why": "pending revalidation at release"} for g in guards if g["state"] == "pass" and g.get("revalidate_pending")]
    return {"eligible": not b, "blockers": b, "pass": [g["id"] for g in guards if g["state"] == "pass"], "fail": [g["id"] for g in guards if g["state"] == "fail"], "unknown": [g["id"] for g in guards if g["state"] == "unknown"]}
