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
for _i in range(8):   # S10 to S17: each program with milestone 1 to 4 in focus (Linh, 4 Dec 2026)
    _k = _i % 4 + 1
    EXPECT["S%d" % (10 + _i)] = [("initial", "-")] + ([("milestone", "T11")] if _k > 1 else []) + [("FU1", "T14"), ("FU2", "T15"), ("FU3", "T16"), ("Close", "T13" if _k == 1 else "T07")]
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
            if t in ("milestone_guidance", "milestone") and o and o.lower().rstrip(".") not in low and (t != "FU2"): f.append("%s day %s omits the expected outcome: %s" % (t, e["day"], o[:50]))
        if t == "milestone_guidance":
            ack = [o for o in e["observed"] if o["progress"] and o["now"] == "d"]
            if len(em["done"]) < len(ack): f.append("guidance day %s does not acknowledge the %d verified steps" % (e["day"], len(ack)))
            if not em["open"]: f.append("guidance day %s keeps no open action" % e["day"])
            if any(o["progress"] and o["now"] != "d" for o in e["observed"]) and not re.search(r"\bSo far \d+ of \d+", txt): f.append("guidance day %s hides the assumed partial progress" % e["day"])
        if t == "milestone" and "completed milestone %d" % (e["target"] - 1) not in low: f.append("milestone email day %s does not acknowledge milestone %d" % (e["day"], e["target"] - 1))
        FU = JM["fu"]; SPEC = JM["steps"][sc["program"]]; CAPS = JM["capabilities"][sc["program"]]; ks = plan["content_keys"]
        fs = next((k.split(":")[-1] for k in ks if k.startswith(("topic:", "value:"))), None) or (plan["open_steps_communicated"] or [None])[0]
        sp = SPEC.get(fs, {}); act, head, cap = sp.get("action", ""), sp.get("head", ""), (CAPS.get(sp.get("cap")) or {})
        if t.startswith("FU"):
            if re.search(r"forward this email|same action again|here it is again", low): f.append("%s day %s uses forwarding or repeat wording" % (t, e["day"]))
            if sc["family"] != "individual" and ("THIS WEEK" in txt or "CURRENT FOCUS" not in txt): f.append("%s day %s must label the milestone card CURRENT FOCUS, not THIS WEEK" % (t, e["day"]))
            if re.search(r"milestone", " ".join(em["paras"]), re.I): f.append("%s day %s uses internal milestone wording in the text: %s" % (t, e["day"], [x for x in em["paras"] if re.search("milestone", x, re.I)][0][:60]))
            if re.search(r"start (creating|running|setting|sharing|reviewing|writing|keeping|linking|judging)\b[^.?]*\b(creating|running|setting|sharing|reviewing|writing|keeping|linking|judging)\b", low.replace(cap.get("name", "~").lower(), "")): f.append("%s day %s has an awkward generated phrase" % (t, e["day"]))
            body = re.sub(re.escape(FU["fu2_question"]) + "|" + re.escape(FU["fu2_question_individual"]), "", txt)
            if re.search(r"(^|[.?!]\s)(is|does) this\b|\bthis (is something|kind of)", body.lower()): f.append("%s day %s uses a vague 'this' instead of naming the subject" % (t, e["day"]))
            ps = [norm(x) for x in re.split(r"[.?]\s|\n", " ".join(em["paras"])) if len(x.split()) > 4]
            for i_, x_ in enumerate(ps):
                for y_ in ps[i_ + 1:]:
                    if jac(set(x_.split()), set(y_.split())) > 0.6: f.append("%s day %s repeats itself: '%s'" % (t, e["day"], x_[:50]))
            if sc["family"] != "individual":
                caps_ = re.findall(r'class="emtl">.*?<i>(.*?)</i>', em["html"], re.S)
                if not caps_ or any(not re.search(r"last \d+ days", c_) for c_ in caps_): f.append("%s day %s has a usage tile without its measurement window: %s" % (t, e["day"], caps_))
                if "recent activity" not in low: f.append("%s day %s lacks the usage evidence heading" % (t, e["day"]))
            if re.search(r"guarantee|definitely|ensures?\b|always|will (save|improve|reduce|make)|across my emails", low): f.append("%s day %s promises an outcome or uses template wording" % (t, e["day"]))
            sub = txt.split("Subject ", 1)[1].split("\n", 1)[0] if "Subject " in txt else ""
            if len(sub.split(" & Katalon: ")[-1].split()) > 9: f.append("%s day %s subject is too long: %s" % (t, e["day"], sub))
            if "preview placeholder" not in txt.split("Subject ", 1)[0]: f.append("%s day %s recipient header is not marked as a preview placeholder" % (t, e["day"]))
            if sc["family"] != "individual" and t == "FU2" and re.search(r"your team (repeats|already|usually)|each release your", low): f.append("FU2 day %s assumes the customer's existing workflow" % e["day"])
        if t == "FU1":   # action level
            ver = any(k.startswith("enable:barrier:confirmed:") for k in ks)
            q = FU["fu1_question_individual" if sc["family"] == "individual" else "fu1_question"].format(action=act)
            if len(em["open"]) != 1: f.append("FU1 day %s must carry exactly one action" % e["day"])
            if (sp.get("bq", "") if ver else q) not in txt: f.append("FU1 day %s lacks its discovery question" % e["day"])
            if low.replace(txt.split("\n")[3].lower() if False else "", "").split("\n\nhi ",1)[-1].count(act.lower()) > 1: f.append("FU1 day %s repeats the action title" % e["day"])
            if sp.get("tip") and sp["tip"] not in txt: f.append("FU1 day %s lacks the starting tip" % e["day"])
            if sc["family"] != "individual" and not re.search(r"Your team has \d+ of \d+ actions in place|has not completed any of the \d+ actions", txt): f.append("FU1 day %s lacks the progress line" % e["day"])
            if sp.get("role") and sc["family"] != "individual" and sp["role"] not in txt and "(Account Admin)" not in txt: f.append("FU1 day %s lacks the responsible role" % e["day"])
            if re.search(r"You will see", txt): f.append("FU1 day %s adds an outcome line that restates the action" % e["day"])
            if sp.get("improve", "~") in txt or sp.get("case", "~") in txt: f.append("FU1 day %s carries customer-value content that belongs to FU2" % e["day"])
        if t == "FU2":   # customer value level
            q = FU["fu2_question_individual"] if sc["family"] == "individual" else FU["fu2_question"]
            if q not in txt: f.append("FU2 day %s lacks the expectation question" % e["day"])
            if sp.get("lead", "~") not in txt or sp.get("improve", "~") not in txt or sp.get("case", "~") not in txt: f.append("FU2 day %s lacks the outcome, how the work improves or the practical use case" % e["day"])
            if (FU["link_label"] + " " + act) not in txt: f.append("FU2 day %s does not connect the action to the outcome" % e["day"])
            if em["open"] or em["done"]: f.append("FU2 day %s repeats the checklist" % e["day"])
            if sp.get("tip", "~") in txt or "You will see" in txt: f.append("FU2 day %s repeats FU1 guidance" % e["day"])
            if any("youtube" in l or "youtu.be" in l for l in em["links"]) and not JM["demos"].get(sc["program"], {}).get(fs): f.append("FU2 day %s uses an instruction video where no demonstration is approved" % e["day"])
        if t == "FU3":   # capability level
            if FU["fu3_question"].format(capability=cap.get("name", "")) not in txt or FU["fu3_support"] not in txt: f.append("FU3 day %s lacks the capability adoption question or the support line" % e["day"])
            if cap.get("gives", "~") not in txt: f.append("FU3 day %s does not say what the capability gives" % e["day"])
            if act.lower() in low and act.lower() not in cap.get("name", "").lower(): f.append("FU3 day %s asks about the isolated action '%s' instead of the capability" % (t, act))
            if em["open"] or em["done"] or any("youtube" in l for l in em["links"]): f.append("FU3 day %s carries instructions or a checklist" % e["day"])
            if re.search(r"last chance|final (email|reminder)|no longer (be )?(available|supported)|stop(ping)? (support|helping)|last note", low): f.append("FU3 day %s implies support is ending" % e["day"])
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
        if len(i1["email"]["open"]) != 1 or JM["individual_account_note"] not in t: f.append("FU1 must carry one personal action and the account note")
        if "Account Admin)" in t: f.append("FU1 asks the individual to do account setup")
    if i2:
        t = i2["email"]["text"]
        if JM["fu"]["fu2_question_individual"] not in t or JM["fu"]["fu2_intent_individual"].format(capability=i2["plan"]["content_keys"] and JM["capabilities"]["true_manual"][JM["steps"]["true_manual"][(i2["plan"]["open_steps_communicated"] or ["q"])[0]]["cap"]]["name"]) not in t: f.append("FU2 must ask the expectation and the personal intent questions")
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

def levels():
    """Action, customer outcome and adoption capability are separate model fields and must say different things (Linh, 4 Dec 2026)."""
    f = []; w = lambda x: set(re.findall(r"[a-z]+", x.lower()))
    for pk, steps in JM["steps"].items():
        for k, sp in steps.items():
            for fld in ("s1", "s2", "lead"):
                if not sp.get(fld): f.append("%s %s: missing %s" % (pk, k, fld))
            if jac(w(sp.get("lead", "")), w(sp["improve"])) > 0.5: f.append("%s %s: the lead repeats how the work improves" % (pk, k))
            cp = JM["capabilities"][pk].get(sp.get("cap"))
            if not cp: f.append("%s %s: no capability" % (pk, k)); continue
            a_, h_, i_, c_, g_, n_ = sp["action"], sp["head"], sp["improve"], sp["case"], cp["gives"], cp["name"]
            if jac(w(a_), w(h_)) > 0.4: f.append("%s %s: the outcome restates the action" % (pk, k))
            if jac(w(a_), w(n_)) > 0.5 or a_.lower() == n_.lower(): f.append("%s %s: the capability restates the action" % (pk, k))
            if jac(w(i_), w(c_)) > 0.5: f.append("%s %s: the example repeats how the work improves" % (pk, k))
            if len(c_.split()) < 8 or re.search(r"^(open|create|turn on|start|run|add|upload|install|schedule|connect|invite|record)\b", c_.lower()): f.append("%s %s: the example is not a customer outcome" % (pk, k))
    for pk, cs in JM["capabilities"].items():
        for ck, cv in cs.items():
            if not cv.get("s3") or not cv.get("open"): f.append("%s %s: missing subject or opening" % (pk, ck))
        used = {sp["cap"] for sp in JM["steps"][pk].values()}
        if used - set(cs): f.append("%s: unknown capability %s" % (pk, sorted(used - set(cs))))
        if len(used) < 3: f.append("%s: capabilities are not differentiated across steps" % pk)
    return f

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
for x in levels(): fails.append("content levels: " + x)
D["validation"] = val; json.dump(D, open(P, "w"), indent=1, ensure_ascii=False)
cnt = {"Pass": 0, "Fail": 0, "Not Validated": 0, "Not Applicable": 0}
for r in val.values():
    for v in r.values(): cnt[v["r"]] += 1
print("journey board check: %d scenarios, %d Pass, %d Fail, %d Not Applicable, %d Not Validated" % (len(val), cnt["Pass"], cnt["Fail"], cnt["Not Applicable"], cnt["Not Validated"]))
for x in fails[:40]: print("  FAIL", x)
sys.exit(1 if fails else 0)
