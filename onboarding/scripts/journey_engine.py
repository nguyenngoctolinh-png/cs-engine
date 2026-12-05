#!/usr/bin/env python3
"""Shadow journey context and transition engine, New Account only (Linh, 3 Dec 2026).
Answers: what did the previous email recommend, what outcome was expected, what changed since, which actions remain open, what should the next email
communicate and why. Pure functions plus a minimal JSON store outside version control (onboarding/out/shadow/, git-ignored).
Shadow mode: nothing is sent, no sending history is written. A 'sent' email in the store is always simulated (ts_kind 'simulated').
The store holds identifiers, step ids, statuses, counters and codes only: no email bodies, recipient addresses or personal names.
Import: import journey_engine as je"""
import copy, datetime, hashlib, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_route as mr
R = mr.R
MATRIX = json.load(open(os.path.join(R, "programs", "journey_transitions.json")))
LIM = MATRIX["limits"]
STORE = os.path.join(R, "out", "shadow", "journeys.json")
FORBIDDEN_KEYS = {"body", "html", "text", "to", "cc", "bcc", "email", "emails_to", "recipients", "recipient", "name", "first_name", "subject", "address"}
T = lambda s: datetime.datetime.fromisoformat(s)
ISO = lambda d: d.isoformat(timespec="minutes")

def journey_id(account_id): return "JN-" + hashlib.sha256(("new_account:%s" % account_id).encode()).hexdigest()[:12]

def deadline_for(first_ts, licences):
    for cap, weeks in LIM["deadline_weeks_by_licences"]:
        if cap is None or licences <= cap: return ISO(T(first_ts) + datetime.timedelta(weeks=weeks))

# ---------- status helpers
def step_status(model, pk, sc_steps, ss, flags):
    return mr.statuses(model, pk, {"steps": sc_steps}, flags)

def open_items(rt): return [x for x in rt["setup"] + rt["cur"] if not x["done"]]

def content_keys(rt, items):
    """Identifiers of what an email communicates (never text): step instruction, reason, outcome, video, docs link, milestone value."""
    k = set()
    for x in items:
        k.add("step:%s" % x["s"])
        if x.get("v"): k.add("video:%s" % x["v"])
        if x.get("val"): k.add("value:%s" % x["s"])
        if x.get("out"): k.add("outcome:%s" % x["s"])
        if x.get("d"): k.add("docs:%s" % x["s"])
        if x.get("w"): k.add("route:%s:%s" % (x["s"], x["w"]))
    k.add("milestone_value:%s" % rt["t"])
    return k

# ---------- journey context
def new_context(account_id, program, licences, model, rt, sc_steps, status, ts, evidence_watermark, ts_kind="actual", family="new_account", synthetic=False):
    """Context after the initial email PREVIEW (status 'preview'). ts = timestamp of the preview."""
    jid = journey_id(account_id)
    ctx = {"journey_id": jid, "family": family, "program": program, "synthetic": synthetic, "shadow": True, "licences": licences,
           "deadline": None if family == "individual" else deadline_for(ts, licences), "closed": False, "counters": {"consecutive_followups": 0, "total_proactive": 0},
           "watermark": evidence_watermark, "barrier": "unknown", "expectation": "unknown", "intent": "unknown", "next_decision": None, "emails": []}
    add_email(ctx, "E1", rt, model, program, status, ts, ts_kind, "preview", ind={})
    return ctx

def add_email(ctx, etype, rt, model, program, status, ts, ts_kind, state, ind, items=None):
    pk = mr.PROG[program]
    items = items if items is not None else open_items(rt)
    steps = model[pk]
    exp = []
    for x in items:
        d = steps[x["s"]]
        exp.append({"step": x["s"], "source": d.get("evidence_source", ""), "criterion": d.get("done_text", "")})
    e = {"email_id": "%s-E%d" % (ctx["journey_id"], len(ctx["emails"]) + 1), "type": etype, "status": state, "ts": ts, "ts_kind": ts_kind,
         "target_milestone": rt["t"], "recommended_steps": [x["s"] for x in items], "expected_evidence": exp,
         "baseline": {"statuses": {s: status.get(s) for s in steps if not steps[s].get("plan_only")}, "indicators": copy.deepcopy(ind), "watermark": ctx["watermark"]},
         "content_keys": sorted(content_keys(rt, items)), "observed_changes": []}
    ctx["emails"].append(e); return e

# ---------- expected versus observed
def anchor(ctx):
    """The latest email that recommended steps: the baseline progress is measured against it (an FU3 recommends none)."""
    for e in reversed(ctx["emails"]):
        if e["recommended_steps"]: return e
    return ctx["emails"][-1]

def assess(ctx, snap, model):
    """snap: now, watermark, status {step: d|m|u}, ind {step: {v, t}}, events [{type: relevant|unrelated, step?, ts}], timing {step: ts}, proof {milestone: bool}, sufficient (bool)."""
    e = anchor(ctx); steps = model[mr.PROG[ctx["program"]]]
    rows = []; progress = False; relevant = False
    wm_adv = snap["watermark"] > e["baseline"]["watermark"]
    for s in e["recommended_steps"]:
        b = e["baseline"]["statuses"].get(s); c = snap["status"].get(s); bi = (e["baseline"]["indicators"] or {}).get(s); ci = (snap.get("ind") or {}).get(s)
        tm = (snap.get("timing") or {}).get(s)
        if b == "d": cls, prog, why = "already_done", False, "done at baseline"
        elif b == "m" and c == "d": cls, prog, why = ("completed", wm_adv, "missing at baseline, done now; reliable watermark advanced" if wm_adv else "watermark did not advance: timing unreliable")
        elif b == "m" and c == "m":
            if ci and bi and ci["v"] > bi["v"] and ci["v"] < ci["t"]: cls, prog, why = "partial", wm_adv, "measurable progress %s to %s of %s" % (bi["v"], ci["v"], ci["t"])
            else: cls, prog, why = "no_change", False, "still missing, no measurable change"
        elif b == "u" and c == "d":
            ok = bool(tm) and T(tm) > T(e["ts"])
            cls, prog, why = ("unknown_to_done_timed", ok, "reliable event time after the baseline") if ok else ("unknown_to_done_untimed", False, "Unknown became Done without reliable event timing: not new progress")
        elif b == "u" and c == "u": cls, prog, why = "unobservable", False, "cannot be observed (missing evidence is not inactivity)"
        elif b == "u" and c == "m": cls, prog, why = "now_observable_missing", False, "now observable and missing"
        else: cls, prog, why = "regressed_or_other", False, "baseline %s, now %s" % (b, c)
        progress = progress or prog
        rows.append({"step": s, "expected": steps[s].get("done_text", ""), "evidence_source": steps[s].get("evidence_source", ""), "baseline": b, "now": c, "class": cls, "counts_as_progress": prog, "why": why})
    for ev in snap.get("events") or []:
        if ev.get("type") == "relevant" and T(ev["ts"]) > T(e["ts"]) and (ev.get("step") in e["recommended_steps"] or ev.get("step") is None): relevant = True
    reached = (snap.get("proof") or {}).get(e["target_milestone"]) is True
    observable = [r for r in rows if r["now"] != "u" and r["baseline"] != "u" or r["class"] in ("unknown_to_done_timed", "now_observable_missing")]
    reliable = wm_adv and snap.get("sufficient", True)
    if reached: st = "Achieved"
    elif progress: st = "Progressing"
    elif not reliable: st = "Insufficient Evidence"
    elif not rows or all(r["now"] == "u" for r in rows): st = "Insufficient Evidence"
    elif relevant: st = "Stalled"
    elif all(r["now"] in ("d", "m") and r["baseline"] != "u" for r in rows): st = "Not Engaged"
    else: st = "Insufficient Evidence"
    return {"status": st, "rows": rows, "reliable_window": reliable, "relevant_activity": relevant, "watermark": snap["watermark"], "achieved_milestone": e["target_milestone"] if reached else None}

# ---------- predicates and decision
def predicates(ctx, a, sg, now):
    c = ctx["counters"]; last = ctx["emails"][-1]
    sent = [x for x in ctx["emails"] if x["status"] == "sent"]
    lasts = [T(sent[-1]["ts"])] if sent else []
    if sg.get("recipient_last_proactive"): lasts.append(T(sg["recipient_last_proactive"]))   # last proactive email to the same recipient in ANY journey (OB-106): an input, never stored
    gap = (T(now) - max(lasts)).days if lasts else 10 ** 6
    discovery = a["status"] in ("Stalled", "Not Engaged")
    return {
        "unsupported_family": ctx["family"] not in ("new_account", "individual"),
        "individual_cap_reached": ctx["family"] == "individual" and c["total_proactive"] >= LIM["individual"]["total_proactive"],
        "individual_progress_undefined": ctx["family"] == "individual" and a["status"] in ("Achieved", "Progressing"),
        "suppressed": bool(sg.get("suppressed")),
        "human_reply": bool(sg.get("human_reply")),
        "customer_waiting": bool(sg.get("customer_waiting")),
        "journey_closed": ctx["closed"],
        "completed": a["status"] == "Achieved" and a["achieved_milestone"] == 4,
        "deadline_reached": bool(ctx["deadline"]) and T(now) >= T(ctx["deadline"]),
        "total_cap_reached": c["total_proactive"] >= LIM["total_proactive"],
        "insufficient_evidence": a["status"] == "Insufficient Evidence",
        "rate_limited": gap < LIM["recipient_gap_days"],
        "achieved": a["status"] == "Achieved",
        "progressing": a["status"] == "Progressing",
        "discovery_exhausted": discovery and c["consecutive_followups"] >= LIM["consecutive_followups"],
        "stalled_or_not_engaged_fu1": discovery and c["consecutive_followups"] == 0,
        "stalled_or_not_engaged_fu2": discovery and c["consecutive_followups"] == 1,
        "stalled_or_not_engaged_fu3": discovery and c["consecutive_followups"] == 2,
        "no_new_value": False}, gap

def decide(ctx, a, sg, now, model, route_now, flags=None):
    """Return the next decision. route_now = model_route.route() result for the current (simulated or real) state."""
    pr, gap = predicates(ctx, a, sg, now)
    rule = None
    for r in MATRIX["rules"]:
        if r["id"] == "T17": continue
        if pr[r["when"]]: rule = r; break
    if rule is None: raise RuntimeError("no transition rule matched: %s" % a["status"])
    d = {"rule": rule["id"], "decision": rule["decision"], "email": rule["email"], "reason": rule["reason"], "assessment": a["status"], "decided_at": now,
         "target_milestone": None, "plan": None, "hold_until": None}
    if rule["id"] == "T10":
        lasts = [T(x["ts"]) for x in ctx["emails"] if x["status"] == "sent"] + ([T(sg["recipient_last_proactive"])] if sg.get("recipient_last_proactive") else [])
        d["hold_until"] = ISO(max(lasts) + datetime.timedelta(days=LIM["recipient_gap_days"]))
    if rule["id"] in ("T09", "T04", "T03"): d["hold_until"] = None
    if rule["decision"] == "Send":
        plan = content_plan(ctx, a, rule, route_now, model)
        if not plan["new_keys"]:
            r17 = [r for r in MATRIX["rules"] if r["id"] == "T17"][0]
            d.update(rule="T17", decision="Hold", email="none", reason=r17["reason"], plan=plan)
        else:
            d["plan"] = plan; d["target_milestone"] = plan["target_milestone"]
    if d["rule"] == "T13": ctx["intent"] = "unknown_after_limit"
    return d

# ---------- content continuity
def barrier_code(items, a=None, pk=None, model=None, confirmed=None):
    """Observed incomplete action versus confirmed barrier (Linh, 4 Dec 2026). A missing step is only an observation: the data shows what is not in place, never why.
    'confirmed:<s>' needs explicit evidence for that step in ctx['confirmed_barriers'] (a customer reply, a support case or a verified access or licence signal) and a barrier question in the model.
    'observed_incomplete' = the carried step is verified missing; 'none_established' = status unknown. Both ask an open question and imply no cause."""
    if not items: return "none"
    s_ = items[0]["s"]; st = {r["step"]: r["now"] for r in (a or {}).get("rows", [])}
    spec = ((model or {}).get("email", {}).get("journey", {}).get("steps", {}).get(pk or "", {}) or {}).get(s_, {})
    if (confirmed or {}).get(s_) and spec.get("bq"): return "confirmed:%s" % s_
    return "observed_incomplete" if st.get(s_) == "m" else "none_established"

def milestone_base_steps(ctx, target):
    """Steps recommended by the milestone-level emails (initial, milestone, guidance) for this target; follow-ups carry one action only."""
    b = set()
    for e in ctx["emails"]:
        if e["target_milestone"] == target and not e["type"].startswith("FU"): b |= set(e["recommended_steps"])
    return b

def content_plan(ctx, a, rule, rt, model):
    prev = anchor(ctx); used = set(k for e in ctx["emails"] for k in e["content_keys"])
    typ = rule["email"]; open_ = open_items(rt)
    acknowledged = [r["step"] for r in a["rows"] if r["counts_as_progress"]]
    prev_steps = prev["recommended_steps"]
    if typ == "milestone":
        items = open_; target = rt["t"]; inherits = []; why = "next eligible milestone after the achieved one"
    elif typ == "milestone_guidance":
        target = prev["target_milestone"]; base = milestone_base_steps(ctx, target)   # the whole open list of the milestone, not only the single action an FU carried
        items = [x for x in open_ if x["s"] in base]; inherits = [x["s"] for x in items]
        why = "recognise the observed progress and guide only the actions that remain open"
    else:
        target = prev["target_milestone"]; first = [x for x in open_ if x["s"] in prev_steps][:1]
        inherits = [x["s"] for x in first]; items = first if typ != "FU3" else []
        if typ == "FU3": inherits = []
        why = rule["reason"]
    keys = content_keys(rt, items) if items else set()
    extra = set()
    if typ == "FU1":
        ctx["barrier"] = barrier_code(items, a, mr.PROG[ctx["program"]], model, ctx.get("confirmed_barriers"))
        extra.add("enable:barrier:%s" % ctx["barrier"])
        if items: extra.add("enable:ask:%s" % items[0]["s"])   # the discovery question is about this action: a different action is new content, the same action again is not
        if items and items[0].get("w") == "Account Admin": extra.add("enable:route_to_admin")
        extra.add("enable:reply_if_blocked")
        keys = {k for k in keys if k.startswith("step:") or k.startswith("video:")}   # one open action, no repeated reason or outcome text
    elif typ == "FU2":
        focus = items[0]["s"] if items else (open_[0]["s"] if open_ else None)   # the value most relevant to the carried action, never automatically the next milestone's (Linh, 4 Dec 2026)
        extra.add("question:expectation_individual" if ctx["family"] == "individual" else "question:expectation")
        if ctx["family"] == "individual": extra.add("question:intent_individual")   # FU2 also clarifies personal adoption intent; an individual gets no FU3 (OB-123)
        if focus: extra.add("outcome:%s" % focus); extra.add("value:%s" % focus)
        keys = {k for k in keys if k.startswith("step:")}
    elif typ == "FU3":
        focus = ([x for x in open_ if x["s"] in prev_steps] or open_)[:1]
        extra.add("question:intent")
        if focus: extra.add("topic:%s" % focus[0]["s"])
        keys = set()
    if typ in ("milestone", "milestone_guidance"):
        extra |= {"ack:%s" % x for x in acknowledged}   # recognising observed progress is new content for the customer
    keys |= extra
    new = sorted(keys - used)
    out = {"type": typ, "target_milestone": target, "inherits_from_previous": inherits, "acknowledged_progress": acknowledged,
           "open_steps_communicated": [x["s"] for x in items], "dropped_done_steps": [r["step"] for r in a["rows"] if r["now"] == "d"],
           "content_keys": sorted(keys), "new_keys": new, "why": why, "goal": MATRIX["followups"].get(typ, {}).get("goal"),
           "personalisation": MATRIX["personalisation"].get(a["status"]) if typ.startswith("FU") else None}
    return out

# ---------- simulated sending (shadow only)
def apply_send(ctx, d, rt, model, status, ts, ind):
    """Record a SIMULATED sent email and update counters. Never touches a real send log."""
    assert d["decision"] == "Send"
    rule = [r for r in MATRIX["rules"] if r["id"] == d["rule"]][0]
    plan = d["plan"]
    items = [x for x in rt["setup"] + rt["cur"] if x["s"] in plan["open_steps_communicated"]]
    e = add_email(ctx, plan["type"], rt, model, ctx["program"], status, ts, "simulated", "sent", ind, items=items)
    e["content_keys"] = plan["content_keys"]
    e["target_milestone"] = plan["target_milestone"]
    c = ctx["counters"]
    if rule["fu"] == "reset": c["consecutive_followups"] = 0
    elif rule["fu"] == "increment": c["consecutive_followups"] += 1
    if rule["total"] == "increment": c["total_proactive"] += 1
    return e

def record_decision(ctx, d, a):
    ctx["next_decision"] = {"rule": d["rule"], "decision": d["decision"], "email_type": d["email"], "assessment": d["assessment"], "decided_at": d["decided_at"], "hold_until": d.get("hold_until")}
    ctx["emails"][-1]["observed_changes"] = [{"step": r["step"], "class": r["class"], "progress": r["counts_as_progress"]} for r in a["rows"] if r["class"] != "already_done"]
    if d["decision"] == "Close": ctx["closed"] = True

# ---------- store and privacy
def lint(rec, path="rec"):
    bad = []
    if isinstance(rec, dict):
        for k, v in rec.items():
            if k.lower() in FORBIDDEN_KEYS: bad.append("%s.%s" % (path, k))
            bad += lint(v, "%s.%s" % (path, k))
    elif isinstance(rec, list):
        for i, v in enumerate(rec): bad += lint(v, "%s[%d]" % (path, i))
    elif isinstance(rec, str) and re.search(r"\S+@\S+\.\S+", rec): bad.append("%s holds an address-like string" % path)
    return bad

def shadow_invariants(ctx):
    bad = lint(ctx)
    for e in ctx["emails"]:
        if e["status"] == "sent" and e["ts_kind"] != "simulated": bad.append("%s: a sent email must be simulated in shadow mode" % e["email_id"])
        if e["status"] not in ("preview", "sent"): bad.append("%s: bad status" % e["email_id"])
    if ctx["counters"]["total_proactive"] != sum(1 for e in ctx["emails"] if e["status"] == "sent"): bad.append("total counter differs from simulated sent emails")
    return bad

def save(contexts, path=STORE):
    for c in contexts:
        b = shadow_invariants(c)
        if b: raise ValueError("refusing to store: %s" % b[:3])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump({"_meta": {"mode": "shadow", "note": "simulated journeys; no email was sent; git-ignored"}, "journeys": contexts}, open(path, "w"), indent=1)
