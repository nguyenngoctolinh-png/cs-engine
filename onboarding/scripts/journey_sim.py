#!/usr/bin/env python3
"""Phase 4 journey simulator (Linh, 3 Dec 2026). Data level, no browser, nothing is sent.
Runs the Phase 3 shadow engine (journey_engine.py) over named scenarios and returns, for every communication event, the internal decision record plus the
render options for the approved email layout. The renderer (build_journey_board.py) turns the options into the customer-facing email.
Real versus simulated: the first email of the CVCB (1726248) journey is the real baseline preview. Every later email, every observed change and every
reply or case state is SIMULATED and labelled. Partial progress uses an explicit assumed indicator, never production telemetry.
Import: import journey_sim as js; js.run_all()"""
import copy, datetime, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_route as mr
import journey_engine as je
R = mr.R
J_ = lambda *p: json.load(open(os.path.join(R, *p)))
model = mr.load_model(); SS = J_("out", "latest", "stage_scan.json"); SC = J_("out", "latest", "step_check.json"); ACC = J_("data", "accounts.json")
BD = {c["id"]: c for c in J_("data", "board_data.json")["cohort"]}
LET = {"done": "d", "missing": "m", "unknown": "u"}; REV = {v: k for k, v in LET.items()}
JM = model["email"]["journey"]
RT_KEYS = ("c", "t", "pk", "habit", "reopened", "setup", "cur", "omit", "empty", "later", "reached", "sentence", "evcls", "insufficient")
T0 = "2026-12-03T12:00"
mt = lambda tpl, **k: tpl.format(**k)

def flags(i, b): return {"ks": b.get("ks"), "tup": b.get("tup"), "rw": b.get("rw"), "id": i}
def base_of(i, label, real=True, name=None, lic=None):
    b = BD[i]
    return {"id": i, "label": label, "real": real, "name": name or b["n"], "ss": copy.deepcopy(SS[i]), "sc": copy.deepcopy(SC[i]), "b": b, "program": ACC[i]["program"], "lic": lic or b.get("lic") or 1}
def pick(pred):
    for i, b in BD.items():
        if b.get("rt") and b["rt"].get("evcls") != "needs_fix" and b["stg"] != "ADOPTING" and pred(i, b): return i

CV = base_of("1726248", "account 1726248 (real New Account baseline)")
SYN_TA = base_of(pick(lambda i, b: ACC[i]["program"] == "true_automation" and b["rt"]["t"] == 1 and sum(1 for x in b["rt"]["cur"] if not x["done"]) >= 2), "SYNTHETIC True Automation New Account (clone of a real M1 route)", real=False, name="Synthetic Studio Account", lic=9)
SYN_TM_C = base_of(pick(lambda i, b: ACC[i]["program"] == "true_manual" and b["rt"]["t"] == 1 and any(x["s"] == "c" and not x["done"] for x in b["rt"]["setup"])), "SYNTHETIC True Manual New Account with 'add members' open", real=False, name="Synthetic Manual Account", lic=9)
SYN_IND = base_of("1726248", "SYNTHETIC individual seat holder (synthetic person, no individual data read)", real=False, name="Synthetic Account")

def route_of(base, sc_steps=None, proof=None):
    ss = copy.deepcopy(base["ss"]); sc = copy.deepcopy(base["sc"])
    for s, v in (sc_steps or {}).items(): sc["steps"][s] = dict(sc["steps"].get(s, {}), status=REV[v] if v in REV else v)
    for k, v in (proof or {}).items(): ss["signals"]["milestones"]["m%d" % k] = v
    return mr.route(model, base["program"], ss, sc, flags(base["id"], base["b"])), sc
def statuses_of(base, sc_steps=None):
    sc = copy.deepcopy(base["sc"])
    for s, v in (sc_steps or {}).items(): sc["steps"][s] = dict(sc["steps"].get(s, {}), status=REV[v])
    return mr.statuses(model, mr.PROG[base["program"]], sc, flags(base["id"], base["b"]))
def personal(rt):
    """Individual seat holder: the person's own first steps only, never the account administration steps (X07, OB-128)."""
    r = copy.deepcopy(rt); r["setup"] = [x for x in r["setup"] if not x.get("w")]; r["cur"] = [x for x in r["cur"] if not x.get("w")]; return r
def milestone_steps(base, k):
    pk = mr.PROG[base["program"]]
    return [s for s, d in model[pk].items() if not d.get("plan_only") and d.get("milestone") and d["milestone"] <= k and not d.get("manual_unobservable") and s != "s"]

class Sim:
    def __init__(self, sid, title, purpose, base, family="new_account", person=None):
        self.sid, self.title, self.purpose, self.base, self.family = sid, title, purpose, base, family
        self.person = person; self.last_rows = None; self.steps = {}; self.proof = {}; self.ind = {}; self.events = []; self.day = 0
        rt, sc = route_of(base); self.rt0 = personal(rt) if family == "individual" else rt
        self.ctx = je.new_context(base["id"], base["program"], base["lic"], model, self.rt0, sc["steps"], statuses_of(base), T0, "2026-12-02", synthetic=not base["real"], family=family)
        self.ctx["emails"][0]["baseline"]["indicators"] = {}
        e = self.ctx["emails"][0]; e["status"] = "sent"; e["ts_kind"] = "simulated"; self.ctx["counters"]["total_proactive"] = 1
        self.initial(rt)
    def prefill(self, n):
        """Synthetic precondition for boundary tests: n-1 earlier SIMULATED proactive emails (total counter n)."""
        for k in range(n - 1):
            e_ = copy.deepcopy(self.ctx["emails"][0]); e_["email_id"] += "-P%d" % k; self.ctx["emails"].insert(0, e_)
        self.ctx["counters"]["total_proactive"] = n; return self
    # ---- helpers
    def text_map(self, rt):
        m = {}
        for x in rt["setup"] + rt["cur"]: m[x["s"]] = x["t"]
        return m
    def now(self, day): return je.ISO(je.T(T0) + datetime.timedelta(days=day))
    def forecast(self, rt):
        """Dry run of the next decision if nothing changes seven days later (internal, not stored)."""
        c2 = copy.deepcopy(self.ctx); day = self.day + 7; now = self.now(day)
        st = statuses_of(self.base, self.steps)
        snap = {"now": now, "watermark": (datetime.date(2026, 12, 2) + datetime.timedelta(days=day)).isoformat(), "status": st, "ind": self.ind, "events": [], "timing": {}, "proof": self.proof, "sufficient": True}
        a = je.assess(c2, snap, model); d = je.decide(c2, a, {}, now, model, rt)
        return {"if_no_change": "%s %s%s (rule %s)" % (d["decision"], d["email"] if d["decision"] == "Send" else "", " on day %d" % day if d["decision"] == "Send" else "", d["rule"]) if d["decision"] != "Close" else "Close (rule %s): %s" % (d["rule"], d["reason"]),
                "if_progress": "Send guidance or the next milestone email (rules T11, T12); the consecutive counter resets"}
    def initial(self, rt):
        e = self.ctx["emails"][0]; txt = self.text_map(self.rt0)
        tm = model["email"]["journey"]
        ev = {"scn": self.sid, "n": 1, "day": 0, "week": 1, "kind": "email", "email_type": "individual_initial" if self.family == "individual" else "initial",
              "simulated": not self.base["real"] or self.family == "individual", "real_baseline": self.base["real"] and self.family != "individual",
              "target": e["target_milestone"], "trigger": "New %s enters onboarding; the initial email is the %s." % ("individual seat" if self.family == "individual" else "account", "synthetic preview" if self.family == "individual" else "real baseline preview"),
              "previous": [], "expected": [], "observed": [], "assessment": "n/a (first email)", "remaining": [txt[s] for s in e["recommended_steps"]],
              "reason": "First proactive email: explains the milestone value and the first actions.", "expected_outcome": self.outcome(self.rt0, e["recommended_steps"]),
              "rule": "-", "counters": dict(self.ctx["counters"]), "forecast": self.forecast(self.rt0), "rt": self.rt0, "render": self.jopts("initial", None, None, self.rt0, rt)}
        self.events.append(ev)
    def outcome(self, rt, steps):
        o = []
        for x in rt["setup"] + rt["cur"]:
            if x["s"] in steps: o.append(x.get("out") or x.get("cl"))
        return [x for x in o if x]
    def mrec(self, k):
        return model["milestones"][mr.PROG[self.base["program"]]].get(str(k), {})
    def jopts(self, typ, plan, d, rt_view, rt_full):
        """Render options for the approved layout (see board_template.html emHTML). None for the real baseline email."""
        name = self.base["name"]; sub = JM["subjects"]; n = rt_view["t"]
        if self.family == "individual":
            # Personalised for a newly assigned individual: own first action only, no account setup, no account usage, no tiles (OB-105, OB-123, OB-128).
            J = {"greeting": "Hi %s," % self.person, "subject": mt(sub["individual"] if typ == "initial" else sub[typ if typ in sub else "FU1"], account=name, n=n), "noTiles": True, "noBar": True, "t": n, "c": rt_view["c"], "show": "open", "pkk": mr.PROG[self.base["program"]],
                 "pre": {x["s"]: model[mr.PROG[self.base["program"]]][x["s"]].get("prereq") for x in rt_view["setup"] + rt_view["cur"] if model[mr.PROG[self.base["program"]]][x["s"]].get("prereq")}}
            if typ == "initial": J.update(lead=JM["individual_lead"], roadmap=True, slim=True, showVal=True, enable=["individual_account_note"])
            else:
                J.update(plan_render(typ, plan, rt_view, self)); J.pop("subject_n", None)
                if typ == "FU1": J.update(lead=JM["fu1_lead_individual"], enable=["enable_start", "individual_account_note"])
                if typ == "FU2": J.update(question=["fu2_question_individual", "fu2_intent_individual"], subject=mt(sub["FU2"], account=name, n=n + 1))
            return J
        if typ == "initial": return None
        J = plan_render(typ, plan, rt_view, self); J["subject"] = mt(sub[typ], account=name, n=J.pop("subject_n", n)); J["noTiles"] = True; return J
    # ---- one simulated transition
    def tick(self, day, label, steps=None, proof=None, ind=None, events=None, timing=None, sg=None, wm=None, sufficient=True, note=""):
        self.day = day; now = self.now(day)
        for s, v in (steps or {}).items(): self.steps[s] = v
        for k, v in (proof or {}).items(): self.proof[k] = v
        if ind is not None: self.ind = ind
        st = statuses_of(self.base, self.steps); rt_full, _ = route_of(self.base, self.steps, self.proof)
        rt = personal(rt_full) if self.family == "individual" else rt_full
        snap = {"now": now, "watermark": wm or (datetime.date(2026, 12, 2) + datetime.timedelta(days=day)).isoformat(), "status": st, "ind": self.ind, "events": events or [], "timing": timing or {}, "proof": self.proof, "sufficient": sufficient}
        prev = je.anchor(self.ctx); txt0 = self.text_map(self.rt_of_prev(prev))
        a = je.assess(self.ctx, snap, model); d = je.decide(self.ctx, a, sg or {}, now, model, rt); self.last_rows = a["rows"]
        txt = self.text_map(rt_full); txt.update({k: v for k, v in txt0.items() if k not in txt})
        obs = [{"step": r["step"], "text": txt.get(r["step"]) or model[mr.PROG[self.base["program"]]][r["step"]].get("first") or r["step"], "baseline": r["baseline"], "now": r["now"], "class": r["class"], "progress": r["counts_as_progress"], "why": r["why"]} for r in a["rows"]]
        je.record_decision(self.ctx, d, a)
        plan = d.get("plan")
        ev = {"scn": self.sid, "day": day, "week": day // 7 + 1, "kind": "email" if d["decision"] == "Send" else "decision", "simulated": True, "real_baseline": False, "label": label, "note": note,
              "decision": d["decision"], "email_type": d["email"] if d["decision"] == "Send" else None, "rule": d["rule"], "target": d.get("target_milestone"),
              "trigger": "%s: %s" % (d["rule"], [r for r in je.MATRIX["rules"] if r["id"] == d["rule"]][0]["when"].replace("_", " ")),
              "previous": [txt0.get(s) or model[mr.PROG[self.base["program"]]][s].get("first") or s for s in prev["recommended_steps"]], "previous_email": prev["email_id"].split("-")[-1],
              "expected": [{"step": x["step"], "text": txt0.get(x["step"]) or model[mr.PROG[self.base["program"]]][x["step"]].get("first") or x["step"], "criterion": x["criterion"], "source": x["source"]} for x in prev["expected_evidence"]],
              "observed": obs, "assessment": a["status"], "assessment_why": a.get("why") or a.get("reason") or "", "remaining": [x["t"] for x in rt["setup"] + rt["cur"] if not x["done"]],
              "reason": d["reason"], "hold_until": d.get("hold_until"), "signals": sg or {}, "ind": self.ind, "watermark": snap["watermark"]}
        if d["decision"] == "Send":
            e = je.apply_send(self.ctx, d, rt, model, st, now, snap["ind"])
            ev["n"] = len(self.ctx["emails"]); ev["plan"] = plan
            ev["expected_outcome"] = self.outcome(rt_full, plan["open_steps_communicated"]) or ([self.mrec(plan["target_milestone"] + 1).get("value")] if plan["type"] == "FU2" else [])
            ev["render"] = self.jopts(plan["type"], plan, d, rt, rt_full); ev["rt"] = rt
        else: ev["rt"] = None
        ev["counters"] = dict(self.ctx["counters"]); ev["closed"] = self.ctx["closed"]
        ev["forecast"] = None if self.ctx["closed"] or d["decision"] in ("Suppress", "Pause") else self.forecast(rt)
        self.events.append(ev); return ev
    def rt_of_prev(self, prev):
        """Route used to word the previous email: rebuilt from its recorded statuses."""
        steps = {s: v for s, v in prev["baseline"]["statuses"].items() if v}
        return route_of(self.base, {s: v for s, v in steps.items() if v in ("d", "m", "u")}, {})[0]
    def record(self):
        e = [x for x in self.events if x["kind"] == "email"]
        return {"id": self.sid, "title": self.title, "purpose": self.purpose, "family": self.family, "base": self.base["label"], "real_baseline": self.base["real"] and self.family != "individual",
                "licences": self.base["lic"], "deadline": self.ctx["deadline"], "events": self.events, "emails": len(e), "closed": self.ctx["closed"], "final_counters": self.ctx["counters"]}

def plan_render(typ, plan, rt, sim):
    """Render options by email type. Instruction text stays in the model (email.journey); the engine only supplies which steps and keys."""
    n = plan["target_milestone"] if plan else rt["t"]; carry = plan["open_steps_communicated"] if plan else None; adm = plan and "enable:route_to_admin" in plan["content_keys"]
    if typ == "milestone": return {"lead": mt(JM["milestone_lead"], prev=n - 1, n=n), "show": "open", "t": rt["t"], "c": rt["c"]}
    if typ == "milestone_guidance":
        part = [r_ for r_ in (sim.last_rows or []) if r_["class"] == "partial"]
        lead = mt(JM["guidance_lead"], n=n) + ("" if not part else " " + mt(JM["partial_line"], v=sim.ind[part[0]["step"]]["v"], t=sim.ind[part[0]["step"]]["t"]))
        return {"lead": lead, "show": "ack", "acked": plan["acknowledged_progress"], "carry": carry, "slim": True}
    if typ == "FU1": return {"lead": mt(JM["fu1_lead"], n=n), "show": "open", "carry": carry, "slim": True, "enable": ["enable_admin" if adm else "enable_start"]}
    if typ == "FU2":
        mm = sim.mrec(n + 1); nx = None
        for s_, d_ in model[mr.PROG[sim.base["program"]]].items():
            if "outcome:%s" % s_ in plan["content_keys"]: nx = d_.get("outcome")
        return {"subject_n": n + 1, "lead": mt(JM["fu2_lead_individual" if sim.family == "individual" else "fu2_lead"], n=n + 1), "show": "open", "carry": carry, "slim": True, "next": {"n": n + 1, "name": mm.get("name", ""), "value": mm.get("value", ""), "out": nx}, "question": "fu2_question"}
    if typ == "FU3": return {"lead": mt(JM["fu3_lead"], n=n), "hideRoute": True, "slim": True, "question": "fu3_question"}
    raise ValueError(typ)

# ---------- scenarios
def all_done_for(sim, k): return {s: "d" for s in milestone_steps(sim.base, k)}
def sc1():
    s = Sim("S1", "Happy path: milestones 1 to 4", "Progress is verified every week; each email moves the customer to the next milestone within four weeks.", CV)
    for k in (1, 2, 3):
        s.tick(7 * k, "Week %d: milestone %d verified" % (k + 1, k), steps=all_done_for(s, k), proof={j: True for j in range(1, k + 1)}, wm=None)
    s.tick(28, "Week 5: milestone 4 verified", steps=all_done_for(s, 4), proof={j: True for j in range(1, 5)})
    return s
def sc2():
    s = Sim("S2", "Initial adoption failure", "No relevant activity after the initial email: FU1 enables, FU2 adds product value, FU3 clarifies intent, then the journey closes.", CV)
    for d, l in ((7, "Week 2: nothing observable has changed"), (14, "Week 3: still no change"), (21, "Week 4: still no change"), (28, "Week 5: discovery exhausted")): s.tick(d, l)
    return s
def sc3():
    s = Sim("S3", "Milestone progression failure", "Milestone 1 is achieved, then the team stalls on milestone 2: relevant activity without progress.", CV)
    s.tick(8, "Week 2: milestone 1 verified", steps=all_done_for(s, 1), proof={1: True})
    rel = lambda d: [{"type": "relevant", "ts": (je.T(T0) + datetime.timedelta(days=d - 2)).isoformat(timespec="minutes")}]
    s.tick(15, "Week 3: activity on milestone 2 but no progress", events=rel(15))
    s.tick(22, "Week 4: still stalled", events=rel(22)); s.tick(29, "Week 5: still stalled", events=rel(29)); s.tick(36, "Week 6: deadline reached")
    return s
def sc4():
    s = Sim("S4", "Recovery after FU1", "The team acts after the first follow-up: discovery stops, the email acknowledges the verified progress and keeps only what is open.", CV)
    s.tick(7, "Week 2: nothing observable has changed"); s.tick(15, "Week 3: project created after FU1", steps={"a": "d"})
    s.tick(22, "Week 4: milestone 1 verified", steps={"a": "d", "q": "d"}, proof={1: True})
    return s
def sc5():
    s = Sim("S5", "Partial progress without milestone completion", "Assumed indicator (simulated, not production telemetry): licensed users added to the project, 0 of 2 at the initial email, 1 of 2 a week later.", SYN_TM_C)
    s.ctx["emails"][0]["baseline"]["indicators"] = {"c": {"v": 0, "t": 2}}
    s.tick(8, "Week 2: assumed indicator moves from 0 to 1 of 2 users added", ind={"c": {"v": 1, "t": 2}}, note="Assumed indicator: users added to the project, 1 of 2 (simulated).")
    s.tick(15, "Week 3: the assumed indicator has not moved", ind={"c": {"v": 1, "t": 2}})
    return s
def sc6():
    s = Sim("S6", "Multiple stalling points with counter resets", "Two stalls with progress in between: the consecutive counter resets on progress, the total counter never resets.", SYN_TM_C)
    s.tick(7, "Week 2: nothing observable has changed")
    s.tick(14, "Week 3: users added to the project", steps={"c": "d"})
    s.tick(21, "Week 4: stalled again on the next action", events=[{"type": "relevant", "ts": "2026-12-20T09:00"}])
    s.tick(28, "Week 5: milestone 1 verified", steps={"c": "d", "q": "d"}, proof={1: True})
    return s
def sc7():
    s = Sim("S7", "Individual onboarding", "A synthetic seat holder: initial, FU1 (barrier and enablement), FU2 (product value and personal intent). Never asked to decide for the organisation.", SYN_IND, family="individual", person="Sam")
    s.tick(8, "Week 2: nothing observable has changed"); s.tick(16, "Week 3: nothing observable has changed"); s.tick(24, "Week 4: three emails sent")
    return s
def sc8():
    out = []
    spec = [("T10", "Recipient rate limit", 3, {}), ("T09", "Insufficient evidence", 7, {"_wm": "2026-12-02"}), ("T04", "Customer waiting for Katalon", 7, {"sg": {"customer_waiting": True}}),
            ("T03", "Human reply", 7, {"sg": {"human_reply": True}}), ("T02", "Suppressed recipient", 7, {"sg": {"suppressed": True}}), ("T07", "Journey deadline", 36, {})]
    s0 = Sim("S8", "Hold, Pause, Suppress and Close decisions", "Control decisions that produce no email. Reply and case inputs are simulated.", CV)
    for rid, label, day, kw in spec:
        s = Sim("S8", "", "", CV)
        ev = s.tick(day, label, sg=kw.get("sg"), wm=kw.get("_wm"), note="Reply and case state are SIMULATED inputs.")
        s0.events.append(dict(ev, n=None, label=label, group=rid))
    return s0

def sc9():
    """Maximum-limit boundary tests (OB-104, OB-105, OB-106, deadline). Earlier emails before the boundary are synthetic placeholders."""
    s0 = Sim("S9", "Limit boundary tests", "Email 6 is allowed, email 7 is prevented, progress after the limit does not reopen outreach, an individual never gets email 4, recipient spacing holds, the deadline can close first.", CV)
    def case(label, group, mk, day, **kw):
        s = mk(); ev = s.tick(day, label, note=kw.pop("note", "Earlier emails are SIMULATED placeholders to reach the boundary."), **kw); s0.events.append(dict(ev, group=group))
    case("Email 6 is allowed when otherwise eligible", "OB-104", lambda: Sim("S9", "", "", CV).prefill(5), 8, steps={"a": "d"})
    case("Email 7 is prevented", "OB-104", lambda: Sim("S9", "", "", CV).prefill(6), 8)
    case("Meaningful progress after the total limit does not allow email 7", "OB-104", lambda: Sim("S9", "", "", CV).prefill(6), 8, steps={"a": "d"})
    case("Individual email 4 is prevented", "OB-105", lambda: Sim("S9", "", "", SYN_IND, family="individual", person="Sam").prefill(3), 8)
    case("Recipient spacing: another journey emailed this person 3 days earlier", "OB-106", lambda: Sim("S9", "", "", CV), 8, sg={"recipient_last_proactive": "2026-12-08T12:00"}, note="The other journey's last send time is a SIMULATED input.")
    case("Recipient spacing: exactly 7 days since another journey's email", "OB-106", lambda: Sim("S9", "", "", CV), 8, sg={"recipient_last_proactive": "2026-12-04T12:00"}, note="The other journey's last send time is a SIMULATED input.")
    s = Sim("S9", "", "", CV); ev = s.tick(7, "Deadline case: follow-up 1 on day 7"); s0.events.append(dict(ev, group="Deadline"))
    ev = s.tick(36, "Deadline reached with 2 of 6 emails sent", note="The deadline closes the journey before the email limit."); s0.events.append(dict(ev, group="Deadline"))
    s0.ctx["counters"] = dict(ev["counters"]); return s0

def run_all(): return [f() for f in (sc1, sc2, sc3, sc4, sc5, sc6, sc7)] + [sc8(), sc9()]
if __name__ == "__main__":
    for sc in run_all():
        print(sc.sid, sc.title, "emails", sum(1 for e in sc.events if e["kind"] == "email"), [(e.get("email_type") or e.get("decision"), e["rule"], e["counters"]) for e in sc.events][:8])
