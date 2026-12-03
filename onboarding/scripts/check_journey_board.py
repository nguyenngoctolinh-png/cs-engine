#!/usr/bin/env python3
"""Phase 4 validation of the rendered journeys (Linh, 3 Dec 2026). Reads out/latest/journey_board_data.json (written by build_journey_board.py).
Four groups per scenario, each Pass, Fail or Not Validated with evidence:
  decision continuity   the engine selected the expected email or control decision, counters recomputed from the events agree
  content continuity    the rendered email inherits the previous actions, acknowledges verified progress, never repeats a completed action, carries the follow-up goal
  content quality       350 words, no thank-you opener, no claim of inactivity, no AI wording, subject pattern, short lead
  communication control account journey at most 6 emails (OB-104), individual at most 3, at most 3 consecutive follow-ups, 7 day gap, deadline, resets
The validation block is written back into the data file for the board. Exit 1 on any Fail.
  python3 onboarding/scripts/check_journey_board.py"""
import datetime, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_route as mr
R = mr.R; P = os.environ.get("JOURNEY_BOARD_DATA") or os.path.join(R, "out", "latest", "journey_board_data.json")
model = mr.load_model(); JM = model["email"]["journey"]; MAXW = model["email"]["max_words"]
D = json.load(open(P))
EXPECT = {"S1": [("initial", "-"), ("milestone", "T11"), ("milestone", "T11"), ("milestone", "T11"), ("Close", "T06")],
          "S2": [("initial", "-"), ("FU1", "T14"), ("FU2", "T15"), ("FU3", "T16"), ("Close", "T13")],
          "S3": [("initial", "-"), ("milestone", "T11"), ("FU1", "T14"), ("FU2", "T15"), ("FU3", "T16"), ("Close", "T07")],
          "S4": [("initial", "-"), ("FU1", "T14"), ("milestone_guidance", "T12"), ("milestone", "T11")],
          "S5": [("initial", "-"), ("milestone_guidance", "T12"), ("FU1", "T14")],
          "S6": [("initial", "-"), ("FU1", "T14"), ("milestone_guidance", "T12"), ("FU1", "T14"), ("milestone", "T11")],
          "S7": [("individual_initial", "-"), ("FU1", "T14"), ("FU2", "T15"), ("Close", "T18")],
          "S9": [("initial", "-"), ("milestone_guidance", "T12"), ("Close", "T08"), ("Close", "T08"), ("Close", "T18"), ("Hold", "T10"), ("FU1", "T14"), ("FU1", "T14"), ("Close", "T07")],
          "S8": [("initial", "-"), ("Hold", "T10"), ("Hold", "T09"), ("Hold", "T04"), ("Pause", "T03"), ("Suppress", "T02"), ("Close", "T07")]}
OKSTATUS = {"FU1": ("Not Engaged", "Stalled"), "FU2": ("Not Engaged", "Stalled"), "FU3": ("Not Engaged", "Stalled"), "milestone_guidance": ("Progressing",), "milestone": ("Achieved",)}
BANNED = re.compile(r"\b(haven't|have not|hasn't|has not|no activity|inactive|not yet used|didn't|did not|you missed|you failed)\b", re.I)
AIWORD = re.compile(r"With AI|Available when AI|Katalon AI", re.I)
norm = lambda s: re.sub(r"\s+", " ", re.sub(r"^\s*\d+\.\s*", "", s)).strip().lower()
sents = lambda t: {norm(x) for x in re.split(r"[.\n?]", t) if len(x.split()) > 3}
T = lambda s: datetime.datetime.fromisoformat(s)
def jac(a, b): return len(a & b) / max(1, len(a | b))

def seq(ev): return (ev.get("email_type") or ev["decision"], ev["rule"])
def results(fails, ok_note, na=None):
    if na: return {"r": "Not Applicable", "n": na, "fails": []}   # nothing to assess: no email exists; an applicable but untested check is Not Validated, never this
    return {"r": "Fail" if fails else "Pass", "n": fails[0] if fails else ok_note, "fails": fails}

def decision(sc):
    f = []; ev = sc["events"]
    got = [seq(e) for e in ev]
    if got != EXPECT[sc["id"]]: f.append("expected %s, got %s" % (EXPECT[sc["id"]], got))
    tot = cons = 0
    for e in ev:
        t = e.get("email_type") or e["decision"]
        if e["kind"] == "email":
            if t in ("initial", "individual_initial"): tot += 1
            else:
                tot += 1
                if t.startswith("FU"): cons += 1
                else: cons = 0
        if sc["id"] not in ("S8", "S9") and (e["counters"]["total_proactive"], e["counters"]["consecutive_followups"]) != (tot, cons): f.append("counters at day %s are %s, recomputed total %d consecutive %d" % (e["day"], e["counters"], tot, cons))
        if e["kind"] == "email" and e.get("email_type") in OKSTATUS and e["assessment"] not in OKSTATUS[e["email_type"]]: f.append("%s sent on assessment %s" % (e["email_type"], e["assessment"]))
        if e["kind"] == "email" and e["assessment"] == "Insufficient Evidence": f.append("an email was sent on insufficient evidence")
        if e["kind"] != "email" and "email" in e: f.append("a control decision carries an email")
    return results(f, "%d events follow the matrix; counters recomputed" % len(ev))

def content(sc):
    f = []; ev = sc["events"]; mails = [e for e in ev if e["kind"] == "email"]
    if len(mails) < 2: return results([], "", na="no follow-up email to assess")
    first = sents(mails[0]["email"]["text"]); prev = mails[0]; n = 0
    for e in mails[1:]:
        n += 1; t = e["email_type"]; em = e["email"]; txt = em["text"]; plan = e["plan"]; low = txt.lower()
        done_rows = {norm(o["text"]) for o in e["observed"] if o["now"] == "d"}
        for o in em["open"]:
            if any(len(d) > 8 and d in norm(o) for d in done_rows): f.append("%s day %s repeats a completed action: %s" % (t, e["day"], o[:50]))
        if t.startswith("FU") and em["done"]: f.append("%s day %s lists completed lines (✓) in a follow-up" % (t, e["day"]))
        if t != "individual_initial":
            allowed = {norm(x) for x in e["previous"]} | {norm(x) for x in e["remaining"]}
            for o in em["open"]:
                if not any(norm(a) in norm(o) or norm(o) in norm(a) for a in allowed): f.append("%s day %s shows an action the previous email did not recommend: %s" % (t, e["day"], o[:50]))
        if jac(sents(txt), first) > 0.7: f.append("%s day %s repeats the initial email (similarity %.2f)" % (t, e["day"], jac(sents(txt), first)))
        if sc["id"] != "S9" and jac(sents(txt), sents(prev["email"]["text"])) > 0.8: f.append("%s day %s repeats the previous email" % (t, e["day"]))
        for o in e["expected_outcome"] or []:
            if t in ("milestone_guidance", "FU1", "milestone") and o and o.lower().rstrip(".") not in low and (t != "FU2"): f.append("%s day %s omits the expected outcome: %s" % (t, e["day"], o[:50]))
        if t == "milestone_guidance":
            ack = [o for o in e["observed"] if o["progress"] and o["now"] == "d"]
            if len(em["done"]) < len(ack): f.append("guidance day %s does not acknowledge the %d verified steps" % (e["day"], len(ack)))
            if not em["open"]: f.append("guidance day %s keeps no open action" % e["day"])
            if any(o["progress"] and o["now"] != "d" for o in e["observed"]) and not re.search(r"\bSo far \d+ of \d+", txt): f.append("guidance day %s hides the assumed partial progress" % e["day"])
        if t == "milestone" and "completed milestone %d" % (e["target"] - 1) not in low: f.append("milestone email day %s does not acknowledge milestone %d" % (e["day"], e["target"] - 1))
        if t == "FU1":
            if len(em["open"]) != 1: f.append("FU1 day %s must carry exactly one action" % e["day"])
            if not (JM["enable_admin"] in txt or JM["enable_start"] in txt): f.append("FU1 day %s lacks the enablement lines" % e["day"])
        if t == "FU2":
            q = JM["fu2_question_individual"] if sc["family"] == "individual" else JM["fu2_question"]
            nxt = plan["target_milestone"] + 1
            if q not in txt: f.append("FU2 day %s lacks the approved expectation question" % e["day"])
            if "milestone %d" % nxt not in low or len(em["open"]) > 1: f.append("FU2 day %s does not add the next milestone value, or carries more than one action" % e["day"])
            if "demo" in low or len([l for l in em["links"] if "youtube" in l or "youtu.be" in l]) > 1: f.append("FU2 day %s uses a demonstration resource that is not approved" % e["day"])
        if t == "FU3":
            if JM["fu3_question"] not in txt or em["open"] or em["done"]: f.append("FU3 day %s must only ask the approved intent question" % e["day"])
        prev = e
    if sc["family"] == "individual": f += individual(sc)
    return results(f, "%d follow-up emails inherit, acknowledge and add new value%s" % (n, "; personalised individual sequence: initial, FU1, FU2, no FU3" if sc["family"] == "individual" else ""))

def quality(sc):
    f = []; mails = [e for e in sc["events"] if e["kind"] == "email"]; mx = 0
    if sc["id"] == "S8": return results([], "", na="no customer-facing email is generated")
    for e in mails:
        em = e["email"]; txt = em["text"]; t = e["email_type"]; mx = max(mx, em["words"])
        if em["words"] > MAXW: f.append("%s day %s has %d words, limit %d" % (t, e["day"], em["words"], MAXW))
        if re.search(r"\bthank", " ".join(em["paras"][:3]), re.I): f.append("%s day %s opens with thanks" % (t, e["day"]))
        if AIWORD.search(txt): f.append("%s day %s mentions AI guidance before entitlement is verifiable" % (t, e["day"]))
        if t not in ("initial", "individual_initial") and BANNED.search(txt): f.append("%s day %s claims inactivity or an incomplete action: %s" % (t, e["day"], BANNED.search(txt).group(0)))
        if not re.search(r"Subject.*&.*Katalon: ", txt.replace("\n", " ")): f.append("%s day %s subject does not follow '<Company> & Katalon: <topic>'" % (t, e["day"]))
        if t not in ("initial",) and len(em["paras"]) > 1 and len(em["paras"][1].split()) > 30: f.append("%s day %s lead is longer than 30 words" % (t, e["day"]))
        if re.search(r"\bStep \d", txt): f.append("%s day %s calls a milestone a step" % (t, e["day"]))
        if sc["family"] == "individual" and t != "individual_initial" and re.search(r"decide for|your organi[sz]ation|your team would", " ".join(em["paras"][-3:]), re.I): f.append("individual email asks for an organisation decision")
        if len(re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", txt)) and not set(re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", txt)) <= {"onboarding@katalon.com", "thanh.nguyen@katalon.com"}: f.append("an unexpected address appears in the email")
    return results(f, "%d emails, longest %d of %d words" % (len(mails), mx, MAXW))

def control_s9(sc):
    f = []; ev = sc["events"][1:]; g = lambda i: ev[i]
    want = [("Send", "T12", 6, "email 6 allowed"), ("Close", "T08", 6, "email 7 prevented"), ("Close", "T08", 6, "progress after the limit"), ("Close", "T18", 3, "individual email 4 prevented"), ("Hold", "T10", 1, "recipient spacing 3 days"), ("Send", "T14", 2, "recipient spacing exactly 7 days"), ("Send", "T14", 2, "deadline case, follow-up"), ("Close", "T07", 2, "deadline before the limit")]
    for e, (dec, rule, tot, name) in zip(ev, want):
        if (e["decision"], e["rule"], e["counters"]["total_proactive"]) != (dec, rule, tot): f.append("%s: got %s %s total %s, expected %s %s total %d" % (name, e["decision"], e["rule"], e["counters"]["total_proactive"], dec, rule, tot))
        if dec == "Close" and "email" in e: f.append("%s: an email was generated" % name)
    if len(ev) != len(want): f.append("expected %d boundary cases, found %d" % (len(want), len(ev)))
    if ev and ev[2]["assessment"] != "Progressing": f.append("the progress-after-limit case must observe Progressing, got %s" % ev[2]["assessment"])
    if ev and ev[4].get("hold_until") != "2026-12-15T12:00": f.append("spacing hold must end 7 days after the other journey's email, got %s" % ev[4].get("hold_until"))
    return results(f, "limit 6 allowed and 7 blocked, progress after the limit blocked, individual email 4 blocked, 7 day spacing, deadline first")

def individual(sc):
    f = []; mails = [e for e in sc["events"] if e["kind"] == "email"]
    seqt = [e["email_type"] for e in mails]
    if seqt != ["individual_initial", "FU1", "FU2"]: f.append("individual sequence is %s, expected initial, FU1, FU2" % seqt)
    if any(e.get("email_type") == "FU3" for e in sc["events"]): f.append("an FU3 was generated for an individual")
    names = JM["individual_roadmap"]["true_manual"]
    i0, i1, i2 = (mails + [None, None, None])[:3]
    if i0:
        t = i0["email"]["text"]
        for n_ in names:
            if n_ not in t: f.append("initial email lacks the milestone '%s'" % n_)
        if "Hi Sam," not in t: f.append("initial email is not personalised by first name")
        if JM["individual_account_note"] not in t: f.append("initial email does not say account setup is not the person's task")
        if re.search(r"Account Admin\)|licensed user|signed in|suite runs|test runs", " ".join(i0["email"]["paras"] + i0["email"]["open"])): f.append("initial email asks for account setup or shows account usage as personal")
        if not i0["email"]["open"] or "Before you start:" not in t: f.append("initial email lacks personal next steps with prerequisites")
        if "YOUR KATALON ROUTE: FOUR MILESTONES" not in t.upper(): f.append("initial email lacks the four-milestone roadmap")
        if JM["individual_missing"] not in t: f.append("initial email does not state the individual evidence gap")
    if i1:
        t = i1["email"]["text"]
        if len(i1["email"]["open"]) != 1 or JM["enable_start"] not in t or JM["individual_account_note"] not in t: f.append("FU1 must carry one personal action with enablement")
        if "Account Admin)" in t: f.append("FU1 asks the individual to do account setup")
    if i2:
        t = i2["email"]["text"]
        if JM["fu2_question_individual"] not in t or JM["fu2_intent_individual"] not in t: f.append("FU2 must ask the expectation and the personal intent questions")
        if re.search(r"your team|your organi", " ".join(i2["email"]["paras"][-4:-1]), re.I): f.append("FU2 asks the individual to speak for the team")
    return f

def control(sc):
    if sc["id"] == "S9": return control_s9(sc)
    f = []; ev = sc["events"]; mails = [e for e in ev if e["kind"] == "email"]; ind = sc["family"] == "individual"
    cap = 3 if ind else 6
    if len(mails) > cap: f.append("%d emails exceed the %d email limit" % (len(mails), cap))
    last = None; closed = False; mx = 0
    for e in ev:
        mx = max(mx, e["counters"]["consecutive_followups"])
        if closed and e["kind"] == "email": f.append("an email follows Close")
        if e.get("decision") == "Close" or e.get("closed"): closed = True
        if e["kind"] == "email":
            if sc["deadline"] and e["day"] > 0 and T(e["email"]["text"][:0] or "2026-12-03T12:00") + datetime.timedelta(days=e["day"]) >= T(sc["deadline"]): f.append("an email is sent at or after the journey deadline")
            if last is not None and e["day"] - last < 7: f.append("two emails %d days apart break the 7 day recipient gap" % (e["day"] - last))
            last = e["day"]
    if mx > 3: f.append("%d consecutive follow-ups exceed 3" % mx)
    sid = sc["id"]
    if sid == "S1":
        tg = [e["target"] for e in mails]
        if tg != [1, 2, 3, 4] or mails[-1]["day"] > 28: f.append("happy path targets %s, last email on day %s" % (tg, mails[-1]["day"]))
    if sid in ("S4", "S6", "S7") or sid == "S2":
        pass
    if sid in ("S4", "S6"):
        c = [e["counters"] for e in ev]
        if not any(a["consecutive_followups"] > 0 and b["consecutive_followups"] == 0 for a, b in zip(c, c[1:])): f.append("the consecutive counter never resets on progress")
        if not all(b["total_proactive"] >= a["total_proactive"] for a, b in zip(c, c[1:])): f.append("the total counter was reset")
    if sid == "S2" and mx != 3: f.append("discovery must reach three consecutive follow-ups, got %d" % mx)
    if sid == "S7" and (len(mails) != 3 or ev[-1]["rule"] != "T18" or [e["email_type"] for e in mails][-1] == "FU3"): f.append("individual journey must stop at three emails (T18)")
    if sid == "S8":
        if any(e["kind"] == "email" for e in ev[1:]): f.append("a Hold, Pause, Suppress or Close decision generated outreach")
        if {e.get("decision") for e in ev[1:]} != {"Hold", "Pause", "Suppress", "Close"}: f.append("not every control decision is demonstrated")
    return results(f, "%d email%s, at most %d consecutive follow-ups, total %d" % (len(mails), "" if len(mails) == 1 else "s", mx, sc["final_counters"]["total_proactive"]))

def privacy():
    raw = open(P).read(); f = []
    bad = set(re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", raw)) - {"onboarding@katalon.com", "thanh.nguyen@katalon.com"}
    if bad: f.append("addresses in the board data: %s" % sorted(bad)[:3])
    if not all(e["simulated"] or e.get("real_baseline") for sc in D["scenarios"] for e in sc["events"]): f.append("an event is neither simulated nor the real baseline")
    return f

val = {}; fails = []
for sc in D["scenarios"]:
    r = {"decision": decision(sc), "content": content(sc), "quality": quality(sc), "control": control(sc)}
    val[sc["id"]] = r
    for k, v in r.items():
        for x in v["fails"]: fails.append("%s %s: %s" % (sc["id"], k, x))
for x in privacy(): fails.append("privacy: " + x)
D["validation"] = val; json.dump(D, open(P, "w"), indent=1, ensure_ascii=False)
cnt = {"Pass": 0, "Fail": 0, "Not Validated": 0, "Not Applicable": 0}
for r in val.values():
    for v in r.values(): cnt[v["r"]] += 1
print("journey board check: %d scenarios, %d Pass, %d Fail, %d Not Applicable, %d Not Validated" % (len(val), cnt["Pass"], cnt["Fail"], cnt["Not Applicable"], cnt["Not Validated"]))
for x in fails[:40]: print("  FAIL", x)
sys.exit(1 if fails else 0)
