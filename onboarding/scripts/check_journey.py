#!/usr/bin/env python3
"""Transition tests for the shadow New Account journey (Linh, 3 Dec 2026). Data level, no browser, no network, nothing is sent.
Baseline: account 1726248, the real New Account preview. Every later event is SIMULATED and labelled; scenarios the data cannot
supply use SYNTHETIC fixtures cloned from real routes (never relabelled real accounts; Account 18314 is not a New Account and is not used).
Checks: decision continuity (the matrix selects the expected email) and content continuity (inherits, acknowledges, new value, no repeated instructions),
matrix coverage (every rule and status and email type exercised), privacy and shadow invariants of the store, generated matrix document in sync.
  python3 onboarding/scripts/check_journey.py           run all checks; exit 1 on a failure
  python3 onboarding/scripts/check_journey.py --write   also rewrite definitions/journey_matrix.md and out/latest/journey_assessment.md
Writes out/latest/journey_check.json and the git-ignored shadow store out/shadow/journeys.json."""
import copy, json, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_route as mr
import journey_engine as je
R = mr.R
J = lambda *p: json.load(open(os.path.join(R, *p)))
model = mr.load_model(); SS = J("out", "latest", "stage_scan.json"); SC = J("out", "latest", "step_check.json"); ACC = J("data", "accounts.json")
BD = {c["id"]: c for c in J("data", "board_data.json")["cohort"]}
LET = {"done": "d", "missing": "m", "unknown": "u"}; REV = {v: k for k, v in LET.items()}
fails = []; log = []; cover = collections.Counter(); stores = []; assess_rows = []

def flags(i, b, lic=None): return {"ks": b.get("ks"), "tup": b.get("tup"), "rw": b.get("rw"), "id": i}
def base_of(i, label, real=True, lic=None, program=None):
    b = BD[i]; return {"id": i, "label": label, "real": real, "ss": copy.deepcopy(SS[i]), "sc": copy.deepcopy(SC[i]), "b": b, "program": ACC[i]["program"], "lic": lic or b.get("lic") or 1}
def route_of(base, sc_steps=None, proof=None):
    ss = copy.deepcopy(base["ss"]); sc = copy.deepcopy(base["sc"])
    for s, v in (sc_steps or {}).items(): sc["steps"][s] = dict(sc["steps"].get(s, {}), status=REV[v] if v in REV else v)
    for k, v in (proof or {}).items(): ss["signals"]["milestones"]["m%d" % k] = v
    return mr.route(model, base["program"], ss, sc, flags(base["id"], base["b"])), sc
def statuses_of(base, sc_steps=None):
    sc = copy.deepcopy(base["sc"])
    for s, v in (sc_steps or {}).items(): sc["steps"][s] = dict(sc["steps"].get(s, {}), status=REV[v])
    return mr.statuses(model, mr.PROG[base["program"]], sc, flags(base["id"], base["b"]))

def start(base, ts="2026-12-03T12:00", wm="2026-12-02", sent=True, ind=None):
    rt, sc = route_of(base); st = statuses_of(base)
    assert rt and not rt["fx"], "baseline must be a ready route"
    ctx = je.new_context(base["id"], base["program"], base["lic"], model, rt, sc["steps"], st, ts, wm, synthetic=not base["real"])
    ctx["emails"][0]["baseline"]["indicators"] = ind or {}
    if sent:   # the previewed baseline email is simulated as sent
        e = ctx["emails"][0]; e["status"] = "sent"; e["ts_kind"] = "simulated"; ctx["counters"]["total_proactive"] = 1
    return ctx, rt

def check(cond, msg):
    if not cond: fails.append(msg)

def content_checks(sid, ctx, d, a, prev):
    if d["decision"] != "Send": return
    p = d["plan"]; pr = prev["recommended_steps"]; typ = p["type"]
    allowed = set(pr) | (je.milestone_base_steps(ctx, prev["target_milestone"]) if typ == "milestone_guidance" else set())
    check(set(p["inherits_from_previous"]) <= allowed, "%s: inherits steps the previous email did not recommend" % sid)
    check(set(p["acknowledged_progress"]) <= set(pr) and all(r["counts_as_progress"] for r in a["rows"] if r["step"] in p["acknowledged_progress"]), "%s: acknowledges progress that is not reliable" % sid)
    check(not (set(p["open_steps_communicated"]) & set(p["dropped_done_steps"])), "%s: an instruction for a step that is already done" % sid)
    check(bool(p["new_keys"]), "%s: the email adds no new value" % sid)
    pk_ = mr.PROG[ctx["program"]]; K = p["content_keys"]
    if typ == "FU1": check(len(p["open_steps_communicated"]) <= 1 and any(k.startswith("enable:barrier:") for k in K) and ctx.get("barrier", "").split(":")[0] in ("confirmed", "observed_incomplete", "none_established"), "%s: FU1 must carry one action and a barrier item (confirmed, observed incomplete or none established)" % sid)
    if typ == "FU2":
        vs = [k.split(":")[1] for k in K if k.startswith("value:")]
        check(("question:expectation" in K or "question:expectation_individual" in K) and len(p["open_steps_communicated"]) <= 1, "%s: FU2 must ask the expectation question" % sid)
        check(len(vs) == 1 and (model[pk_].get(vs[0], {}).get("milestone") or 9) <= p["target_milestone"], "%s: FU2 must select the value of the current situation, not the next milestone" % sid)
    if typ == "FU3":
        tp = [k for k in K if k.startswith("topic:")]
        check("question:intent" in K and len(tp) == 1 and len(K) == 2 and not p["open_steps_communicated"], "%s: FU3 must name one capability and ask only the intent question" % sid)
    if typ == "milestone_guidance": check(set(p["open_steps_communicated"]) <= allowed and bool(p["acknowledged_progress"]), "%s: guidance must acknowledge progress and keep only open steps" % sid)
    if typ == "milestone": check(p["target_milestone"] == prev["target_milestone"] + 1, "%s: milestone email must target the next milestone" % sid)
    if typ.startswith("FU"): check(p["personalisation"] in ("initial_adoption_failure", "milestone_progression_failure"), "%s: follow-up is not personalised by situation" % sid)

def step(sid, ctx, base, day, sc_steps=None, proof=None, wm=None, ind=None, events=None, timing=None, sufficient=True, sg=None, expect=None, hours=0, count=True):
    """One simulated transition from the last email: assess, decide, apply a SIMULATED send."""
    t0 = je.T(ctx["emails"][0]["ts"]); now = je.ISO(t0 + je.datetime.timedelta(days=day, hours=hours))
    st = statuses_of(base, sc_steps)
    rt, _ = route_of(base, sc_steps, proof)
    snap = {"now": now, "watermark": wm or (je.datetime.date(2026, 12, 2) + je.datetime.timedelta(days=day)).isoformat(), "status": st, "ind": ind or {}, "events": events or [], "timing": timing or {}, "proof": proof or {}, "sufficient": sufficient}
    a = je.assess(ctx, snap, model); prev = je.anchor(ctx)
    d = je.decide(ctx, a, sg or {}, now, model, rt)
    exp = expect or {}
    for k, v in exp.items():
        got = {"rule": d["rule"], "decision": d["decision"], "email": d["email"], "assessment": a["status"], "target": d.get("target_milestone")}.get(k)
        if k in ("acknowledged", "open", "inherits", "hold_until"):
            got = {"acknowledged": (d.get("plan") or {}).get("acknowledged_progress"), "open": (d.get("plan") or {}).get("open_steps_communicated"), "inherits": (d.get("plan") or {}).get("inherits_from_previous"), "hold_until": d.get("hold_until")}[k]
        check(got == v, "%s: %s expected %r, got %r" % (sid, k, v, got))
    content_checks(sid, ctx, d, a, prev)
    cover[d["rule"]] += 1; cover["status:" + a["status"]] += 1
    if d["decision"] == "Send": cover["email:" + d["email"]] += 1
    je.record_decision(ctx, d, a)
    if d["decision"] == "Send": je.apply_send(ctx, d, rt, model, st, now, snap["ind"])
    log.append(dict(scenario=sid, base=base["label"], real_baseline=base["real"], simulated=True, day=day, assessment=a["status"], rule=d["rule"], decision=d["decision"], email=d["email"],
                    target=d.get("target_milestone"), acknowledged=(d.get("plan") or {}).get("acknowledged_progress"), open=(d.get("plan") or {}).get("open_steps_communicated"),
                    new_keys=(d.get("plan") or {}).get("new_keys"), consecutive=ctx["counters"]["consecutive_followups"], total=ctx["counters"]["total_proactive"], hold_until=d.get("hold_until")))
    assess_rows.append(dict(scenario=sid, base=base["label"], real=base["real"], day=day, status=a["status"], rows=a["rows"]))
    return d, a

# ---------- bases
CV = base_of("1726248", "account 1726248 (real New Account baseline)")
check(SS["1726248"].get("group") == "Onboarding" and BD["1726248"]["rt"]["t"] == 1, "baseline account is not a New Account in milestone 1")
def pick(pred):
    for i, b in BD.items():
        if b.get("rt") and not b["rt"].get("evcls") == "needs_fix" and b["stg"] != "ADOPTING" and pred(i, b): return i
SYN_TA = base_of(pick(lambda i, b: ACC[i]["program"] == "true_automation" and b["rt"]["t"] == 1 and any(not x["done"] for x in b["rt"]["cur"])), "SYNTHETIC True Automation New Account (clone of a real M1 route)", real=False)
SYN_TM_C = base_of(pick(lambda i, b: ACC[i]["program"] == "true_manual" and b["rt"]["t"] == 1 and any(x["s"] == "c" and not x["done"] for x in b["rt"]["setup"])), "SYNTHETIC True Manual New Account with 'add members' open", real=False)
SYN_M4 = base_of(pick(lambda i, b: ACC[i]["program"] == "true_manual" and b["rt"]["t"] == 4), "SYNTHETIC True Manual New Account at milestone 4", real=False)
SYN_D = base_of(pick(lambda i, b: b["rt"].get("empty") and ACC[i]["program"] == "true_manual"), "SYNTHETIC True Manual New Account whose milestone has no measurable step (clone of a real empty route)", real=False)
SYN_30 = base_of("1726248", "SYNTHETIC 30-licence New Account", real=False, lic=30)
_rt0, _ = route_of(SYN_D); SYN_D_S = [x["s"] for x in _rt0["cur"] if not x["done"]][0]
IND_C = {"c": {"v": 0, "t": 2}}
UNOBS = {"a": "u", "q": "u"}

# ---------- scenarios (decision continuity)
def S(name): return name
c, _ = start(CV); step("S01 progressing: project created", c, CV, 8, {"a": "d"}, expect=dict(assessment="Progressing", rule="T12", email="milestone_guidance", acknowledged=["a"], open=["q"])); stores.append(c)
c, _ = start(CV); step("S02 achieved: milestone 1", c, CV, 8, {"a": "d", "q": "d"}, proof={1: True}, expect=dict(assessment="Achieved", rule="T11", email="milestone", target=2)); stores.append(c)
c, _ = start(CV); step("S03 not engaged", c, CV, 7, expect=dict(assessment="Not Engaged", rule="T14", email="FU1")); stores.append(c)
c, _ = start(CV); step("S04 stalled: relevant activity, no progress", c, CV, 7, events=[{"type": "relevant", "step": "a", "ts": "2026-12-05T09:00"}], expect=dict(assessment="Stalled", rule="T14", email="FU1")); stores.append(c)
c, _ = start(CV); step("S05 unrelated activity is not progress", c, CV, 7, events=[{"type": "unrelated", "ts": "2026-12-05T09:00"}], expect=dict(assessment="Not Engaged", rule="T14", email="FU1")); stores.append(c)
c, _ = start(CV)
for k, (day, exp) in enumerate([(7, dict(rule="T14", email="FU1")), (14, dict(rule="T15", email="FU2")), (21, dict(rule="T16", email="FU3")), (28, dict(rule="T13", decision="Close"))]):
    step("S06 discovery sequence FU%d" % (k + 1), c, CV, day, expect=exp)
check(c["counters"] == {"consecutive_followups": 3, "total_proactive": 4}, "S06: counters after FU1, FU2, FU3 and Close are %s" % c["counters"]); check(c["closed"] and c["intent"] == "unknown_after_limit", "S06: journey must close with intent unknown after the limit"); stores.append(c)
c, _ = start(CV); step("S07 FU1", c, CV, 7, expect=dict(email="FU1")); step("S07 FU2", c, CV, 14, expect=dict(email="FU2"))
step("S07 progress after FU2 stops discovery", c, CV, 21, {"a": "d"}, expect=dict(assessment="Progressing", rule="T12", email="milestone_guidance", acknowledged=["a"]))
check(c["counters"] == {"consecutive_followups": 0, "total_proactive": 4}, "S07: progress must reset only the consecutive counter, got %s" % c["counters"]); stores.append(c)
c, _ = start(CV); step("S08 insufficient evidence: watermark did not advance", c, CV, 7, wm="2026-12-02", expect=dict(assessment="Insufficient Evidence", rule="T09", decision="Hold")); stores.append(c)
c, _ = start(SYN_D); step("S09 Unknown to Done without timing is not progress", c, SYN_D, 7, {SYN_D_S: "d"}, expect=dict(assessment="Insufficient Evidence", rule="T09")); stores.append(c)
c, _ = start(CV); step("S10 missing evidence is not inactivity", c, CV, 7, {"a": "u", "q": "u"}, expect=dict(assessment="Insufficient Evidence", rule="T09")); stores.append(c)
c, _ = start(SYN_D); step("S10b Unknown to Done with reliable timing is progress", c, SYN_D, 8, {SYN_D_S: "d"}, timing={SYN_D_S: "2026-12-06T10:00"}, expect=dict(assessment="Progressing", rule="T12", acknowledged=[SYN_D_S])); stores.append(c)
c, _ = start(CV); step("S11 human reply pauses", c, CV, 7, sg={"human_reply": True}, expect=dict(rule="T03", decision="Pause")); stores.append(c)
c, _ = start(CV); step("S12 customer waiting for Katalon", c, CV, 7, sg={"customer_waiting": True}, expect=dict(rule="T04", decision="Hold")); stores.append(c)
c, _ = start(CV); step("S13 suppressed address", c, CV, 7, sg={"suppressed": True}, expect=dict(rule="T02", decision="Suppress")); stores.append(c)
c, _ = start(CV); step("S14 recipient rate limit holds 7 days", c, CV, 3, expect=dict(rule="T10", decision="Hold", hold_until="2026-12-10T12:00")); stores.append(c)
c, _ = start(CV); step("S15 deadline closes (9 licences = 5 weeks)", c, CV, 36, expect=dict(rule="T07", decision="Close")); stores.append(c)
check(c["deadline"] == "2026-01-07T12:00".replace("2026-01", "2027-01") if False else c["deadline"].startswith("2027-01-07") , "S15: 9 licences must give a 5 week deadline, got %s" % c["deadline"])
def with_total(base, n, family="new_account"):
    """Synthetic precondition: n-1 earlier SIMULATED proactive emails, so the next email would be number n+1."""
    c, _ = start(base)
    if family == "individual": c["family"] = "individual"; c["deadline"] = None
    for k_ in range(n - 1):
        e_ = copy.deepcopy(c["emails"][0]); e_["email_id"] += "-P%d" % k_; c["emails"].insert(0, e_)
    c["counters"]["total_proactive"] = n; return c
LIMIT = je.LIM["total_proactive"]; check(LIMIT == 6, "the account limit must be 6 (OB-104), got %s" % LIMIT)
c = with_total(CV, LIMIT - 1); d_, _ = step("S27 account email 6 is allowed when otherwise eligible", c, CV, 8, {"a": "d"}, expect=dict(rule="T12", decision="Send", email="milestone_guidance")); stores.append(c)
check(c["counters"]["total_proactive"] == 6, "S27: the sixth email must be recorded, total %s" % c["counters"])
d_, _ = step("S28 email 7 is prevented after the sixth", c, CV, 16, expect=dict(rule="T08", decision="Close")); check(c["counters"]["total_proactive"] == 6 and c["closed"], "S28: no seventh email, journey closed")
c = with_total(CV, LIMIT); step("S28b stall after the limit: no email 7", c, CV, 8, expect=dict(rule="T08", decision="Close")); stores.append(c)
c = with_total(CV, LIMIT); step("S29 meaningful progress after the total limit does not allow email 7", c, CV, 8, {"a": "d"}, expect=dict(assessment="Progressing", rule="T08", decision="Close")); check(c["counters"]["total_proactive"] == 6, "S29: total counter must stay 6"); stores.append(c)
c = with_total(CV, 5, "individual"); check(je.LIM["individual"]["total_proactive"] == 3, "individual limit must be 3")
c = with_total(CV, 3, "individual"); step("S30 individual email 4 is prevented (no progress)", c, CV, 8, expect=dict(rule="T18", decision="Close")); stores.append(c)
c = with_total(CV, 3, "individual"); step("S30b individual email 4 is prevented (progress)", c, CV, 8, {"a": "d"}, expect=dict(assessment="Progressing", rule="T18", decision="Close")); stores.append(c)
c, _ = start(CV); step("S31 recipient frequency across journeys: 3 days since another journey's email", c, CV, 8, sg={"recipient_last_proactive": "2026-12-08T12:00"}, expect=dict(rule="T10", decision="Hold", hold_until="2026-12-15T12:00")); stores.append(c)
c, _ = start(CV); step("S32 recipient frequency boundary: exactly 7 days since another journey's email", c, CV, 8, sg={"recipient_last_proactive": "2026-12-04T12:00"}, expect=dict(rule="T14", decision="Send", email="FU1")); stores.append(c)
c, _ = start(CV); step("S33 deadline before the email limit (2 emails sent)", c, CV, 7, expect=dict(rule="T14", email="FU1")); step("S33 deadline reached with 2 of 6 emails", c, CV, 36, expect=dict(rule="T07", decision="Close"))
check(c["counters"]["total_proactive"] == 2 and c["counters"]["total_proactive"] < LIMIT, "S33: deadline must close before the limit"); stores.append(c)
c, _ = start(SYN_M4); step("S17 all four milestones achieved closes", c, SYN_M4, 7, proof={4: True}, expect=dict(assessment="Achieved", rule="T06", decision="Close")); stores.append(c)
c, _ = start(CV); c["family"] = "renewal"; step("S18 an unsupported family is out of scope", c, CV, 7, expect=dict(rule="T01", decision="Hold")); stores.append(c)
c, _ = start(CV); c["closed"] = True; step("S19 a closed journey never restarts", c, CV, 7, expect=dict(rule="T05", decision="Close")); stores.append(c)
c, _ = start(CV); step("S20 FU1", c, CV, 7, expect=dict(email="FU1")); step("S20 FU2", c, CV, 14, expect=dict(email="FU2"))
c["emails"][0]["content_keys"] = sorted(set(c["emails"][0]["content_keys"]) | {"question:intent"} | {"topic:%s" % x for x in je.anchor(c)["recommended_steps"]})   # FU3 content is the intent question plus the capability it names
step("S20 no new value holds", c, CV, 21, expect=dict(rule="T17", decision="Hold")); stores.append(c)
c, _ = start(SYN_TM_C, ind=IND_C); step("S21 measurable partial progress", c, SYN_TM_C, 8, ind={"c": {"v": 1, "t": 2}}, expect=dict(assessment="Progressing", rule="T12", acknowledged=["c"])); stores.append(c)
c, _ = start(SYN_TM_C, ind=IND_C); step("S21b indicator unchanged is not progress", c, SYN_TM_C, 7, ind={"c": {"v": 0, "t": 2}}, expect=dict(assessment="Not Engaged", rule="T14", email="FU1")); stores.append(c)
c, _ = start(SYN_TA); open_ta = c["emails"][0]["recommended_steps"]
step("S22 synthetic Studio account: first test created", c, SYN_TA, 8, {s: "d" for s in ("e", "e2", "e3") if s in open_ta}, proof={1: True}, expect=dict(assessment="Achieved", rule="T11", email="milestone", target=2)); stores.append(c)
c, _ = start(SYN_TA); step("S22b synthetic Studio account: stalled", c, SYN_TA, 7, events=[{"type": "relevant", "ts": "2026-12-06T09:00"}], expect=dict(assessment="Stalled", email="FU1")); stores.append(c)
c, _ = start(CV); step("S23 one step unobservable and no activity is not Not Engaged", c, CV, 7, {"q": "u"}, expect=dict(assessment="Insufficient Evidence", rule="T09")); stores.append(c)
def indiv(base):
    c, _ = start(base); c["family"] = "individual"; c["deadline"] = None; return c, _
c, _ = indiv(CV); step("S25 individual: no change after the initial email", c, CV, 8, expect=dict(rule="T14", email="FU1")); stores.append(c)
step("S25 individual: still no change", c, CV, 16, expect=dict(rule="T15", email="FU2"))
step("S25 individual: limit of three emails reached", c, CV, 24, expect=dict(rule="T18", decision="Close"))
check(c["counters"]["total_proactive"] == 3, "S25: an individual journey must stop at three emails"); check(not any(e["type"] == "FU3" for e in c["emails"]), "S25: no FU3 for an individual journey")
c, _ = indiv(CV); step("S26 individual: progress is held, never escalated to the organisation", c, CV, 8, {"b": "d", "c": "d"} if False else {s_: "d" for s_ in [x["s"] for x in route_of(CV)[0]["setup"] if not x["done"]][:1]}, expect=dict(rule="T20", decision="Hold")); stores.append(c)
c, _ = start(CV); step("S24 precedence: human reply before waiting", c, CV, 7, sg={"human_reply": True, "customer_waiting": True}, expect=dict(rule="T03")); stores.append(c)
c, _ = start(CV); step("S24 precedence: waiting before deadline", c, CV, 40, sg={"customer_waiting": True}, expect=dict(rule="T04")); stores.append(c)
c, _ = start(CV); step("S24 precedence: suppression first", c, CV, 7, sg={"suppressed": True, "human_reply": True}, expect=dict(rule="T02")); stores.append(c)
check(je.deadline_for("2026-12-03T12:00", 30).startswith("2027-01-14"), "deadline for 30 licences must be six weeks"); check(je.deadline_for("2026-12-03T12:00", 3).startswith("2026-12-31"), "deadline for 3 licences must be four weeks")

# ---------- coverage
rule_ids = [r["id"] for r in je.MATRIX["rules"]]
for r in rule_ids: check(cover[r] > 0, "matrix rule %s is not exercised by any scenario" % r)
for s in je.MATRIX["statuses"]: check(cover["status:" + s] > 0, "assessment status %s is not exercised" % s)
for e in ("milestone", "milestone_guidance", "FU1", "FU2", "FU3"): check(cover["email:" + e] > 0, "email type %s is never selected" % e)

# ---------- store, privacy, shadow
je.save(stores)
raw = open(je.STORE).read()
for bad in ("@", "subject", "body"): check(bad not in raw.lower().replace("subject_", ""), "the shadow store contains %r" % bad)
for c_ in stores: check(not je.shadow_invariants(c_), "shadow invariants fail for %s: %s" % (c_["journey_id"], je.shadow_invariants(c_)[:2]))
check(all(e["ts_kind"] == "simulated" for c_ in stores for e in c_["emails"] if e["status"] == "sent"), "a sent email is not simulated")
check(je.lint({"emails": [{"to": "x"}]}) and je.lint({"a": "someone@example.com"}), "privacy lint must reject recipient keys and addresses")
# FU1 distinguishes an observed incomplete action from a confirmed barrier (Linh, 4 Dec 2026)
_it = [{"s": "a", "w": "Account Admin"}]; _pk = "true_manual"
_row = lambda n_: {"rows": [{"step": "a", "now": n_}]}
check(je.barrier_code(_it, _row("m"), _pk, model) == "observed_incomplete", "a missing step without evidence must be an observed incomplete action, not a barrier")
check(je.barrier_code(_it, _row("u"), _pk, model) == "none_established", "an unknown status must establish nothing")
check(je.barrier_code(_it, _row("m"), _pk, model, {"a": True}) == "confirmed:a", "explicit evidence must confirm the barrier")
check(je.barrier_code([{"s": "q"}], {"rows": [{"step": "q", "now": "m"}]}, _pk, model, {"q": True}) == "observed_incomplete", "a confirmation without a barrier question in the model must not confirm")
import subprocess
gi = subprocess.run(["git", "check-ignore", "-q", "onboarding/out/shadow/journeys.json"], cwd=os.path.dirname(R)); check(gi.returncode == 0, "the shadow store is not git-ignored")
tracked = subprocess.run(["git", "ls-files", "onboarding/out/shadow"], cwd=os.path.dirname(R), capture_output=True, text=True).stdout.strip(); check(not tracked, "shadow files are tracked by git")

# ---------- documents
def matrix_md():
    L = ["# Journey transition matrix (New Account, shadow)", "", "Generated from `programs/journey_transitions.json` by `scripts/check_journey.py --write`. Do not edit by hand.", "",
         "Rules are evaluated top to bottom; the first true condition decides. Limits: %d consecutive follow-ups, %d proactive emails in total (never reset), one email per recipient per %d days." % (je.LIM["consecutive_followups"], je.LIM["total_proactive"], je.LIM["recipient_gap_days"]), "",
         "| Rule | Condition | Decision | Email | Target | Consecutive counter | Total counter | Reason | Spec |", "|---|---|---|---|---|---|---|---|---|"]
    for r in je.MATRIX["rules"]: L.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (r["id"], r["when"], r["decision"], r["email"], r["target"], r["fu"], r["total"], r["reason"], r["spec"]))
    L += ["", "Follow-ups: " + "; ".join("%s %s (%s)" % (k, v["goal"], v["spec"]) for k, v in je.MATRIX["followups"].items()) + ".",
          "Initial Adoption Failure (Not Engaged) and Milestone Progression Failure (Stalled) personalise follow-up content; they are not email types."]
    return "\n".join(L) + "\n"
def assessment_md():
    L = ["# Expected versus observed action assessment (shadow)", "", "Baseline: account 1726248 (real New Account, email PREVIEW). Everything after the baseline is SIMULATED; rows marked SYNTHETIC use cloned fixtures. Nothing was sent.", "",
         "| Scenario | Baseline | Day | Step | Expected (done when) | Evidence source | Baseline status | Observed now | Class | Counts as progress | Assessment |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in assess_rows:
        for x in r["rows"]:
            L.append("| %s | %s | %d | %s | %s | %s | %s | %s | %s | %s | %s |" % (r["scenario"], "real" if r["real"] else "SYNTHETIC", r["day"], x["step"], x["expected"], x["evidence_source"], REV.get(x["baseline"], x["baseline"]), REV.get(x["now"], x["now"]), x["class"], "yes" if x["counts_as_progress"] else "no", r["status"]))
    return "\n".join(L) + "\n"
mp = os.path.join(R, "definitions", "journey_matrix.md")
if "--write" in sys.argv:
    open(mp, "w").write(matrix_md()); open(os.path.join(R, "out", "latest", "journey_assessment.md"), "w").write(assessment_md())
else:
    check(os.path.exists(mp) and open(mp).read() == matrix_md(), "definitions/journey_matrix.md is out of date: run check_journey.py --write")

res = dict(scenarios=len(set(l["scenario"].split(":")[0] for l in log)), transitions=len(log), real_baseline_transitions=sum(1 for l in log if l["real_baseline"]), synthetic_transitions=sum(1 for l in log if not l["real_baseline"]),
           rules_covered="%d of %d" % (sum(1 for r in rule_ids if cover[r]), len(rule_ids)), statuses_covered=sum(1 for s in je.MATRIX["statuses"] if cover["status:" + s]),
           email_types_selected=sorted(k[6:] for k in cover if k.startswith("email:")), journeys_stored=len(stores), failures=fails, log=log)
json.dump(res, open(os.path.join(R, "out", "latest", "journey_check.json"), "w"), indent=1)
print("journey check: %d transitions (%d on the real baseline, %d synthetic), rules %s, statuses %d of 5, email types %s, %d failures" % (res["transitions"], res["real_baseline_transitions"], res["synthetic_transitions"], res["rules_covered"], res["statuses_covered"], ",".join(res["email_types_selected"]), len(fails)))
for f in fails[:25]: print("  FAIL", f)
sys.exit(1 if fails else 0)
