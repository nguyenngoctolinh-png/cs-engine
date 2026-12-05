#!/usr/bin/env python3
"""Adopting-to-Operating email builder and journey simulation (shadow, Linh 4 Dec 2026). Reuses the approved email layout classes (.eml .emh .emp .emk .emr .emq .emv)
and the localization layer (programs/localization packs keyed by the English text in programs/model.json email.adopting). Initial Emails carry a recent-activity tile section built from verified metrics (final customer-facing review, 4 Dec 2026); no milestone cards.
Wording lives only in model.json. Decisions reuse adopting_advisor.journey_step and programs/journey_transitions.json limits. Nothing is sent.
Member Gap route: Initial Broaden Team Adoption, FU1 Participation Barrier Discovery and Enablement, FU2 Collaborative Value and Expectation Discovery, FU3 Team Adoption Intent Clarification.
Activity Gap route: Initial Personalized Feature Recommendation (or deeper usage), FU1 Feature Barrier Discovery and Enablement, FU2 Product Value and Expectation Discovery, FU3 Further Adoption Intent Clarification."""
import html, json, os, re, sys, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adopting_advisor as A
import localization as lz
ROOT = A.ROOT; MODEL = A.J("programs", "model.json"); ROUTES = A.J("programs", "adopting_routes.json"); FC = A.J("adopting", "feature_catalog.json")
CAT = {p + "|" + r["name"]: r for p in ("ta", "tm", "st", "tc") for r in FC[p]}
TYPES = ["initial", "FU1", "FU2", "FU3"]
ROUTE_OF = {"MEMBER_GAP": "mg", "ACTIVITY_GAP": "ag"}
SCAN = A.J("out", "latest", "scan_adopting.json")["accounts"]; PROJ = A.J("data", "account_projects.json")
# Evidence tiles (Linh, 4 Dec 2026, final customer-facing review). Which verified metrics support which recommendation; values come only from the scan (run mix, 12 weeks) and the project list. Counted actions and thresholds never appear.
TILE_PREF = {"review_results": ["up", "a", "m"], "weekly_review": ["up", "a", "m"], "create_test_case": ["m", "projects"],
             "ta|Scheduling automated test runs": ["a", "up"], "ta|Release Readiness dashboard & MCP entity management": ["projects", "a", "up"],
             "tm|Release Readiness dashboard (manual sign-off view)": ["projects", "m"], "tm|Create & manage manual test cases": ["m", "projects"]}
TILE_DEFAULT = ["up", "a", "m"]; TILE_MAX = 3
def tile_values(rec, key):
    """[(metric, value)] in relevance order: only metrics that are present (above zero) in the verified data and relevant to the recommendation, at most three. Never invented, never a counted-action figure."""
    aid = rec["account_id"]; rm = (SCAN.get(aid) or {}).get("rm") or {}; pc = (PROJ.get(aid) or {}).get("project_count") or 0
    val = {"up": rm.get("up") or 0, "a": rm.get("a") or 0, "m": rm.get("m") or 0, "projects": pc}
    out = [(k, val[k]) for k in TILE_PREF.get(key, TILE_DEFAULT) if val[k] > 0][:TILE_MAX]
    if not out and pc > 0: out = [("projects", pc)]
    return out
TILE_KEY = {"up": "uploaded", "a": "auto", "m": "manual", "projects": "projects"}
ROUTE_NAMES = {"mg": {"initial": "Broaden Team Adoption", "FU1": "Participation Barrier Discovery and Enablement", "FU2": "Collaborative Value and Expectation Discovery", "FU3": "Team Adoption Intent Clarification"},
               "ag": {"initial": "Personalized Feature Recommendation", "FU1": "Feature Barrier Discovery and Enablement", "FU2": "Product Value and Expectation Discovery", "FU3": "Further Adoption Intent Clarification"}}
E_ = lambda s: html.escape(str(s), quote=True)
def fill(t, **k):
    for a, b in k.items(): t = t.replace("{" + a + "}", str(b))
    return t

_MC = {}
def models(tag):
    if tag not in _MC: _MC[tag] = _models(tag)
    return _MC[tag]
def _models(tag):
    return lz.localize_model(copy.deepcopy(MODEL), tag)[0]

def recognition(rec, AD):
    f = rec.get("workflow_flags") or {}
    for k in ("runs_auto", "runs_manual", "uploads", "authoring", "reviews", "ai_used"):
        if f.get(k): return AD["recognition"][k]
    return AD["recognition"]["generic"]

def vlink(m, vid):
    u = (m.get("video_urls") or {}).get(vid) or m["video_url_default"].replace("{id}", vid)
    return u, (m["videos"].get(vid) or "video")

def usable_feature(rec, AD):
    """The feature the email may talk about. The renderer consumes the validated recommendation record and never selects or introduces a feature itself:
    it must be selected AND authorized by the advisor (outcome Ready, no held entitlement, not deferred behind a participation step, members ready for it) AND have customer wording in the model."""
    s = rec.get("selected")
    if not s or not rec.get("feature_authorized") or s["key"] not in AD["features"]: return None
    return s

_W = A.J("programs", "customer_wording.json")["features"]
for _k, _w in _W.items():   # customer-oriented wording overlay (docs-validated); an entry that is not ready holds with its own reason
    _f = MODEL["email"]["adopting"]["features"].setdefault(_k, {})
    for _n in ("name", "outcome", "video", "action", "opportunity", "fu"): _f[_n] = _w[_n] if _n in _w else _f.get(_n)
    _f["hold"] = None if _w.get("ready") else _w.get("hold_reason")
class EmailHold(Exception):
    """No valid customer-facing content can be generated: the communication is held with a specific reason. An empty or incomplete email is never rendered."""

def held(aid): return aid in ((A.J("data", "email_holds.json") or {}).get("holds") or {})   # shared communication control: the same hold file the onboarding emails use

def recommendation_ok(rec):
    return not held(rec["account_id"]) and bool(rec.get("in_scope")) and rec["outcome"] == "Ready to recommend" and (rec["gap_type"] == "MEMBER_GAP" or bool(rec.get("selected")))

_CS = {}
def content_status(rec):
    """Content readiness: all four English emails build complete from the validated record. Returns (ready, reason). This is NOT sending eligibility."""
    k = (rec["record_id"], rec.get("feature_authorized"), rec["outcome"])
    if k not in _CS:
        if not recommendation_ok(rec): _CS[k] = (False, "no Ready recommendation or a communication hold is set")
        else:
            try:
                build_sequence(rec, "en", "Account")
                _CS[k] = (True, "")
            except EmailHold as x: _CS[k] = (False, str(x))
    return _CS[k]

def can_send(rec):
    """Content can be built (a name kept for the journey engine). Sending eligibility is separate and always false in shadow: see adopting_acceptance.py."""
    return content_status(rec)[0]

def build_sequence(rec, tag="en", account="your team", adopted=False, upto=4):
    out, prior = [], []
    for t in TYPES[:upto]:
        e = build_email(rec, t, tag, adopted=adopted, account=account, prior=prior); out.append(e); prior += e["links"]
    return out

def build_email(rec, typ, tag="en", adopted=False, account="your team", prior=None):
    """One customer-facing email for rec (an advisor record) and typ (initial, FU1, FU2, FU3). Returns subject, html, text, links, recommendation_id, objective."""
    m = models(tag); E = m["email"]; AD = E["adopting"]; L = AD["labels"]; r = ROUTE_OF[rec["gap_type"]]
    s = usable_feature(rec, AD); fk = AD["features"].get(s["key"]) if s else None; fname = fk["name"] if fk else ""
    pp = rec.get("participation"); kind = pp["primary"] if pp else None
    body, links = [], []; cnt = {"p": 0, "q": 0}
    def P(t, cls="emr", b=None):
        if not str(t).strip(): return
        cnt["p"] += 1; body.append('<p class="%s">%s%s</p>' % (cls, ("<b>%s</b> " % E_(b)) if b else "", E_(t)))
    def H(t): body.append('<div class="emk">%s</div>' % E_(t))
    def tiles(key):
        vals = tile_values(rec, key); Tm = AD["tiles"]
        if not vals: return
        fmt = lambda n: "{:,}".format(n).replace(",", Tm.get("sep", ","))
        body.append('<div class="emk">%s</div><div class="emt">%s</div>' % (E_(E["tiles_heading"]), "".join('<div class="emtl" data-metric="%s"><span>%s</span><b>%s</b><i>%s</i></div>' % (k, E_(Tm[TILE_KEY[k]]["label"]), fmt(v), E_(Tm[TILE_KEY[k]]["cap"])) for k, v in vals)))
    def Q(t): cnt["q"] += 1; body.append('<p class="emr emq"><b>%s</b></p>' % E_(t))
    def link(vid=None, doc=None):
        parts = []
        if vid:
            u, tt = vlink(m, vid); links.append(u); parts.append('<b>%s:</b> <a href="%s">%s</a>' % (E_(L["video"]), E_(u), E_(tt)))
        if doc:
            links.append(doc[1]); parts.append('<b>%s:</b> <a href="%s">%s</a>' % (E_(L["guide"]), E_(doc[1]), E_(fname)))
        if parts:
            note = (" <span class=\"note\">(%s)</span>" % E_(E["video_lang_note"])) if (vid and E.get("video_lang_note")) else ""
            body.append('<div class="emv">%s%s</div>' % ("<br>".join(parts), note))
    docs = (CAT[s["key"]]["docs"] or [None])[0] if s else None
    fvid = (fk or {}).get("video"); prior = list(prior or [])
    def first_new(ids):
        for v in ids:
            u = vlink(m, v)[0]
            if u not in prior: return v
        return None
    def guide_new():
        return docs if (docs and docs[1] not in prior) else None
    def rec_fu(tk_, fk_, T_):
        """Follow-up wording of the recommended action: the task (review results, weekly review, create a test case) or the validated feature. None falls back to the participation-kind wording."""
        return (fk_ or {}).get("fu") if (tk_ == "feature" or tk_ is None) else (T_ or {}).get("fu")
    def feature_resource():     # one resource per email, never one already sent in this journey: video first, the guide when the video was used
        v = first_new([fvid]) if fvid else None
        if v: link(v); return True
        g = guide_new()
        if g: link(None, g); return True
        return False
    if adopted and typ != "initial" and s:   # synthetic or real adoption of the recommendation: acknowledged, then one question, no new feature
        P(fill(AD["adopted"]["lead"], feature=fname)); Q(AD["adopted"]["question"])
    elif r == "mg":
        G = AD["mg"]; K = AD["mgk"][kind]; task = (pp or {}).get("first_task"); tk = task["key"] if task else None; T = (AD.get("tasks") or {}).get(tk) or {}
        if not task: raise EmailHold("no concrete first action can be supported by the observed workflow")
        if tk == "feature" and fk and fk.get("hold"): raise EmailHold(fk["hold"])
        if tk == "feature" and not (fk and fk.get("action")): raise EmailHold("the validated feature has no approved action wording")
        if typ == "initial":
            P(recognition(rec, AD)); tiles(fk and s["key"] if tk == "feature" else tk)
            if tk == "feature":
                if not fk.get("opportunity"): raise EmailHold("the validated feature has no approved opportunity wording")
                P(fk["opportunity"] + " " + AD["participation"][kind]["text"]); H(G["heading"]); P(fk["action"]); P(fk["outcome"], b=L["outcome"]); feature_resource()
            elif kind in ("license_assignment", "access"):
                H(G["heading"]); P(AD["participation"][kind]["text"])
                if AD["participation"][kind].get("video"): link(AD["participation"][kind]["video"])
            else:
                if not T.get("action") or not T.get("opportunity"): raise EmailHold("no approved wording for the recommended task " + str(tk))
                P(T["opportunity"] + " " + AD["participation"][kind]["text"]); H(G["heading"]); P(T["action"]); P(T["value"], b=L["outcome"]); link(T.get("video"))
            Q(AD["cta"]["feature" if tk == "feature" else kind])
        elif typ == "FU1":
            R = rec_fu(tk, fk, T)
            if R:   # follow-ups belong to the recommended action: they address barriers to it, not only the participation kind
                P(R["fu1"]["lead"])
                if tk == "feature":
                    g = guide_new()
                    if g: link(None, g)
                    else: feature_resource()
                elif T.get("steps"): P(T["steps"])
                Q(R["fu1"]["question"])
            else:
                P(G["fu1_lead"]); f1 = K["fu1"]
                if f1.get("text"): P(f1["text"])
                v = first_new(f1.get("videos") or [])
                if v: link(v)
                Q(f1["question"])
        elif typ == "FU2":
            R = rec_fu(tk, fk, T)
            if R:
                P(R["fu2"]["lead"]); P(R["fu2"]["example"]); P(R["fu2"]["outcome"])
                if (K.get("fu2") or {}).get("context"): P(K["fu2"]["context"])
                Q(R["fu2"]["question"])
            else: P(G["fu2_lead"]); P(K["fu2"]["outcome"]); Q(K["fu2"]["question"])
        else:
            R = rec_fu(tk, fk, T)
            if R: P(R["fu3"]["lead"]); Q(R["fu3"]["question"]); P(AD["fu3_support"])
            else: P(G["fu3_lead"]); Q(K["fu3"]["question"]); P(AD["fu3_support"])
    else:
        G = AD["ag"]
        if not s: raise EmailHold("no authorized feature for this Activity Gap recommendation")
        if fk.get("hold"): raise EmailHold(fk["hold"])
        if not fk.get("action"): raise EmailHold("the validated feature has no approved action wording")
        if not fk.get("opportunity"): raise EmailHold("the validated feature has no approved opportunity wording")
        R = rec_fu(None, fk, {})
        if typ == "initial":
            P(recognition(rec, AD)); tiles(s["key"]); P(fk["opportunity"]); H(G["heading"]); P(fk["action"]); P(fk["outcome"], b=L["outcome"]); feature_resource(); Q(AD["cta"]["feature"])
        elif typ == "FU1":
            if R: P(R["fu1"]["lead"])
            else: P(fill(G["fu1_lead"], feature=fname))
            feature_resource(); Q(R["fu1"]["question"] if R else fill(G["fu1_question"], feature=fname))
        elif typ == "FU2":
            if R: P(R["fu2"]["lead"]); P(R["fu2"]["example"]); P(R["fu2"]["outcome"]); Q(R["fu2"]["question"])
            else: P(fill(G["fu2_lead"], feature=fname)); P(fk["outcome"]); Q(fill(G["fu2_question"], feature=fname))
        else:
            if R: P(R["fu3"]["lead"]); Q(R["fu3"]["question"]); P(AD["fu3_support"])
            else: P(fill(G["fu3_lead"], feature=fname)); Q(fill(G["fu3_question"], feature=fname)); P(AD["fu3_support"])
    need_p = {"initial": 2 if kind in ("license_assignment", "access") else 4, "FU1": 1, "FU2": 2, "FU3": 2}[typ]   # an Initial Email carries recognition, the opportunity, a concrete action with its value, and a CTA
    if cnt["p"] < need_p or cnt["q"] < 1:
        raise EmailHold("%s email would be empty or incomplete (%d paragraphs, %d questions)" % (typ, cnt["p"], cnt["q"]))
    subj = fill(AD["subjects"][r][typ], account=account, feature=fname)
    to = E["to_admin"] if (kind in ("license_assignment", "access") and typ in ("initial", "FU1")) else E["to_user"]
    mail = ('<div class="eml" data-rec="%s" data-type="%s" data-route="%s"%s><div class="emh"><div><b>From</b> onboarding@katalon.com</div><div><b>To</b> %s</div><div><b>CC</b> %s</div><div><b>Subject</b> %s</div></div><div class="emp"><p>%s</p>%s<p>%s</p><p>%s</p></div></div>'
            % (E_(rec["record_id"]), typ, r, (' lang="%s"' % E_(E["lang"])) if E.get("lang") and E["lang"] != "en" else "", E_(to), E_(E["cc_preview"]), E_(subj), E_(fill(E["greeting"], account=account)), "".join(body),
               E_(E["closing"]) if not (typ == "FU3") else "", "<br>".join(E_(x) for x in E["signature"])))
    mail = mail.replace("<p></p>", "")
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", mail.split("</div></div>", 1)[1] if "</div></div>" in mail else mail))).strip()
    return {"type": typ, "route": r, "objective": ROUTE_NAMES[r][typ], "subject": subj, "html": mail, "text": text, "links": links, "words": len(text.split()), "recommendation_id": rec["record_id"], "locale": tag, "feature": fname or None}

# ---------- journey simulation: real baseline evidence at the first email, SYNTHETIC post-email behaviour afterwards (always labelled)
SCEN = {  # state per step after the initial: days since previous, behaviour observed, whether the Operating gap is still open
    "no_change":  [{"day": 8, "obs": "none", "gap": True}, {"day": 8, "obs": "none", "gap": True}, {"day": 8, "obs": "none", "gap": True}, {"day": 8, "obs": "none", "gap": True}],
    "adopted":    [{"day": 8, "obs": "adopted", "gap": True}, {"day": 8, "obs": "adopted", "gap": True}, {"day": 8, "obs": "adopted", "gap": False}],
    "reply":      [{"day": 8, "obs": "reply", "gap": True}],
    "later":      [{"day": 8, "obs": "later", "gap": True}],
    "declined":   [{"day": 8, "obs": "declined", "gap": True}],
    "too_soon":   [{"day": 3, "obs": "none", "gap": True}],
    # acceptance review (Linh, 4 Dec 2026): continuity scenarios. All SYNTHETIC; reply, support-case and catalog feeds are not wired in shadow.
    "adopted_stalled":    [{"day": 8, "obs": "adopted", "gap": True}, {"day": 8, "obs": "adopted", "gap": True}, {"day": 8, "obs": "adopted", "gap": True}],
    "operating_other":    [{"day": 8, "obs": "none", "gap": False}],
    "lost_qualification": [{"day": 8, "obs": "none", "gap": True, "lost": True}],
    "support_case":       [{"day": 8, "obs": "case", "gap": True, "hold": True}, {"day": 8, "obs": "none", "gap": True}],
    "feature_changed":    [{"day": 8, "obs": "none", "gap": True, "catalog": "changed"}, {"day": 8, "obs": "none", "gap": True}],
    "evidence_invalid":   [{"day": 8, "obs": "none", "gap": True, "invalid": True}],
}
SNOTE = {"adopted_stalled": "SYNTHETIC: the customer completes the recommended action at every check, the Operating gap stays open. Follow-ups acknowledge the action and ask one question; no new feature is pushed.",
         "operating_other": "SYNTHETIC: both conditions are met through other work before the first follow-up. The journey exits; history is kept; nothing is credited to the recommendation.",
         "lost_qualification": "SYNTHETIC: the account no longer qualifies for Adopting at the first check. The journey stops and reroutes; counters and history stay on the record for the next journey.",
         "support_case": "SYNTHETIC: a support case opens after the initial email. Outreach holds (the shared hold control); when the case closes the counter continues. The support-case feed is NOT wired in shadow.",
         "feature_changed": "SYNTHETIC: the weekly catalog changes the recommended feature before FU1. A new recommendation record supersedes the old one; the counter and follow-up number continue.",
         "evidence_invalid": "SYNTHETIC: new evidence invalidates the original recommendation before FU1. The recommendation stops, no follow-up about it is sent, and the account returns to re-assessment.",
         "reply": "SYNTHETIC: the customer replies. Outreach pauses for a person to answer; the reply feed is NOT wired in shadow.",
         "activity_to_member": "SYNTHETIC: at the first follow-up the missing condition changes from activity to users. The next email is FU1 of the Member Gap route; the counter continues."}

def alt_record(rec):
    """Weekly catalog change: the next eligible feature that needs no admin-page check replaces the selected one in a NEW record that supersedes the old one. None when no Ready alternative exists."""
    AD = MODEL["email"]["adopting"]; cur = (rec.get("selected") or {}).get("key"); KN = A.J("adopting", "feature_knowledge.json")["features"]
    for c in rec.get("candidates") or []:
        if c["key"] != cur and c["eligible"] and not c.get("unknown") and c["key"] in AD["features"] and c.get("klass") == "Recommendation knowledge complete":
            kn, row = KN[c["key"]], CAT[c["key"]]; r2 = copy.deepcopy(rec)
            r2["selected"] = {"key": c["key"], "name": c["name"], "type": c["type"], "roles": kn.get("roles"), "outcome": kn.get("outcome"), "expected_evidence": kn.get("adoption_evidence"), "video": row.get("video"), "docs": row.get("docs"), "counted": row.get("counted_for_operating"), "complements": kn.get("complements"), "deeper": None}
            r2["record_id"] = rec["record_id"] + "-r2"; r2["feature_held"] = False; r2["feature_authorized"] = rec["gap_type"] == "ACTIVITY_GAP"; r2["outcome"] = "Ready to recommend"   # a Member Gap alternative is not re-validated for member readiness here: participation continues without it
            r2["continuity"] = dict(copy.deepcopy(r2["continuity"]), recommendation_id=r2["record_id"], supersedes=rec["record_id"], recommended_action=c["name"])
            return r2
    return None
def journey(rec, scen="no_change", tag="en", account="your team", langs=None, switch=None):
    """Events with the decision from the shared journey_step, the email when sending, the reassessment before each communication and the continuity record.
    langs = {step: locale}: a language change keeps the counters. switch = (step, rec2): the gap type changes at that step; the counter and follow-up number continue, the recommendation record changes.
    Post-initial behaviour is SYNTHETIC and labelled; the first email uses real baseline evidence."""
    ev = []; sent = 0; adopted = False; steps = SCEN[scen]; day = 0; cur = tag; hist = []
    def cont(r, d, nxt):
        c = copy.deepcopy(r["continuity"]); c["communication_history"] = copy.deepcopy(hist); c["next_communication_decision"] = nxt
        c["actual_observed_behavior"] = "SYNTHETIC: recommendation adopted" if adopted else ("SYNTHETIC: none observed" if hist else None)
        c["recommendation_adoption"] = "adopted (synthetic)" if adopted else "not observed"; c["operating_gap_tracked_separately"] = True
        return c
    prior = []; e = None
    if can_send(rec):
        try: e = build_email(rec, "initial", cur, account=account); prior += e["links"]
        except EmailHold: e = None
    if e: hist.append({"email_id": rec["record_id"] + "-E1", "type": "initial", "day": 0, "route": e["route"], "locale": cur, "recommendation_id": rec["record_id"]}); sent = 1
    ev.append({"step": 0, "day": 0, "kind": "real baseline evidence", "decision": "SEND_INITIAL" if e else "HOLD_NOT_READY", "reassessment": {"member_gap": rec["operating_gap"]["member_gap"], "activity_gap": rec["operating_gap"]["activity_gap"], "source": "real, both conditions read before the send"},
               "email": e, "sent_counter": sent, "adopted": False, "locale": cur, "record_id": rec["record_id"], "note": None, "continuity": cont(rec, 0, "SEND_FU1" if e else "HOLD")})
    if not e: return ev
    cr = rec
    for i, st in enumerate(steps, 1):
        day += st["day"]; adopted = adopted or st["obs"] == "adopted"
        if langs and i in langs: cur = langs[i]
        if switch and i == switch[0]: cr = switch[1]
        note = None; changed = False
        if st.get("catalog") == "changed":
            a2 = alt_record(cr); changed = True
            if a2: cr = a2; note = "Catalog change: new recommendation record %s supersedes %s; counter continues." % (a2["record_id"], rec["record_id"])
            elif cr["gap_type"] == "MEMBER_GAP":   # the participation intervention does not depend on the feature: it continues without one
                cr = dict(cr, selected=None, feature_held=False, record_id=cr["record_id"] + "-r2", continuity=dict(copy.deepcopy(cr["continuity"]), recommendation_id=cr["record_id"] + "-r2", supersedes=cr["record_id"]))
                note = "Catalog change: the feature is gone and no Ready alternative exists. The participation intervention continues without a feature; new record %s supersedes %s." % (cr["record_id"], rec["record_id"])
            else: cr = dict(cr, selected=None, outcome="Needs additional verification", feature_held=False); note = "Catalog change: no Ready alternative; no email until a new recommendation is Ready."
        s_ = {"sent": sent, "days_since_last": st["day"], "progress": "Stalled", "both_conditions_met": not st["gap"], "reply": st["obs"] == "reply", "later": st["obs"] == "later", "declined": st["obs"] == "declined", "evidence_ok": True,
              "no_longer_qualifies": bool(st.get("lost")), "hold": bool(st.get("hold"))}
        d = A.journey_step(s_); email = None
        if st.get("invalid") and d.startswith("SEND_FU"): d = "STOP_RECOMMENDATION"; note = "New evidence (for example the feature is now in use, or an entitlement conflict appears) invalidates the recommendation; no follow-up about it is sent."
        if d.startswith("SEND_FU") and not can_send(cr): d = "HOLD_NOT_READY"; note = (note + " " if note else "") + "No Ready recommendation, so no email is sent."
        if d == "HOLD": note = "A support case is open: outreach holds and the counter does not move."
        if d == "STOP_REROUTE": note = "The account no longer qualifies for Adopting: stop and reroute; history and counters stay on the record."
        if d == "EXIT": note = "Both conditions are met: the journey ends. Recommendation adoption is judged separately from the Operating result."
        if d == "PAUSE_OUTREACH": note = "A person answers the reply before any further email."
        if d.startswith("SEND_FU") and can_send(cr):
            try: email = build_email(cr, TYPES[sent], cur, adopted=adopted, account=account, prior=prior)
            except EmailHold as x: email = None; d = "HOLD_NO_CONTENT"; note = "Hold: " + str(x)
        if email:
            prior += email["links"]; sent += 1
            hist.append({"email_id": cr["record_id"] + "-E%d" % sent, "type": email["type"], "day": day, "route": email["route"], "locale": cur, "recommendation_id": cr["record_id"]})
        ev.append({"step": i, "day": day, "kind": "SYNTHETIC behaviour: " + st["obs"], "decision": d, "email": email, "sent_counter": sent, "adopted": adopted, "locale": cur, "gap_open": st["gap"],
                   "reassessment": {"member_gap": cr["operating_gap"]["member_gap"] and st["gap"], "activity_gap": cr["operating_gap"]["activity_gap"] and st["gap"], "source": "SYNTHETIC (no post-send evidence in shadow)"},
                   "route_changed": bool(switch and i == switch[0]), "recommendation_changed": changed and bool(note) and "supersedes" in note, "note": note, "record_id": cr["record_id"], "continuity": cont(cr, day, d)})
        if d in ("EXIT", "STOP_RECOMMENDATION", "STOP_REROUTE", "PAUSE_OUTREACH", "WAIT_RESPECT_LATER", "CLOSE_MAX", "WAIT_MIN_GAP", "HOLD_NOT_READY", "HOLD_NO_CONTENT") or d.startswith("BLOCK"): break
    return ev

def name_of(aid):
    a = A.J("data", "accounts.json").get(aid) or {}; return a.get("name") or "your team"

REPRESENTATIVE_MG = ["1005214", "101004", "1016751", "102328", "1033560", "1041884", "1250251", "1314975"]
REPRESENTATIVE_AG = ["1290458", "1720444"]
def representatives(records):
    """The same ten representative accounts as the first implementation, so before-and-after renders are comparable (Linh, 4 Dec 2026). Each is rendered even when its recommendation changed:
    an account whose content cannot be built shows its Hold. Variants for every participation kind are rendered separately in adopting_acceptance.py."""
    by = {r["account_id"]: r for r in records}
    return [by[a] for a in REPRESENTATIVE_MG if a in by], [by[a] for a in REPRESENTATIVE_AG if a in by]

def build_all():
    adv = A.J("out", "latest", "adopting_advice.json"); recs = adv["records"]; mg, ag = representatives(recs)
    LOCS = ["en"] + lz.SUPPORTED if "en" not in lz.SUPPORTED else list(lz.SUPPORTED)
    LOCS = [t for t in LOCS if t != "en"]; LOCS = ["en"] + LOCS
    out = {"_meta": {"mode": "shadow", "nothing_sent": True, "labels": "First email: real baseline evidence. Every later step: SYNTHETIC post-email behaviour, because no post-send evidence exists in shadow.", "locales": LOCS, "limits_source": "programs/journey_transitions.json",
                     "policy_note": "Member Gap and Activity Gap use 1 initial + 3 follow-ups at least 7 days apart, as programs/adopting_routes.json states. The individual-account journey keeps its own 1 + 2 rule (journey_transitions.json). No authoritative rule conflicts for these routes."},
           "journeys": [], "not_emailable_activity_gap": []}
    def one(r, grp):
        nm = name_of(r["account_id"]); j = {"account_id": r["account_id"], "account": nm, "group": grp, "record_id": r["record_id"], "gap_type": r["gap_type"], "participation": (r.get("participation") or {}).get("primary"),
                                              "feature": (r.get("selected") or {}).get("name"), "feature_held": r.get("feature_held"), "situation": r.get("workflow"), "scenarios": {}}
        j["scenarios"]["no_change"] = {t: journey(r, "no_change", t, nm) for t in LOCS}
        for sc in ("adopted", "reply", "later", "declined", "too_soon"): j["scenarios"][sc] = {"en": journey(r, sc, "en", nm)}
        j["scenarios"]["language_change"] = {"en": journey(r, "no_change", "en", nm, langs={2: "de-DE"})}
        for sc in ("adopted_stalled", "operating_other", "lost_qualification", "support_case", "feature_changed", "evidence_invalid"): j["scenarios"][sc] = {"en": journey(r, sc, "en", nm)}
        return j
    for r in mg: out["journeys"].append(one(r, "Member Gap"))
    for r in ag: out["journeys"].append(one(r, "Activity Gap"))
    if mg and ag:   # route change: the account's gap type changes from Member to Activity at the first follow-up; counters continue
        r1, r2 = mg[0], ag[0]; nm = name_of(r1["account_id"]); j = out["journeys"][0]
        j["scenarios"]["route_change"] = {"en": journey(r1, "no_change", "en", nm, switch=(1, r2))}
        j["route_change_note"] = "SYNTHETIC: at the first follow-up the account's missing condition changes from users to activity. The next email is FU1 of the Activity Gap route (counter continues at 2 emails sent), tied to the new recommendation record."
    if mg and ag:   # reverse route change: Activity Gap becomes Member Gap at FU1
        j2 = next(x for x in out["journeys"] if x["group"] == "Activity Gap"); nm2 = name_of(ag[0]["account_id"])
        j2["scenarios"]["activity_to_member"] = {"en": journey(ag[0], "no_change", "en", nm2, switch=(1, mg[0]))}
    out["_meta"]["scenario_notes"] = SNOTE
    for r in recs:
        if r["gap_type"] == "ACTIVITY_GAP" and not can_send(r): out["not_emailable_activity_gap"].append({"account_id": r["account_id"], "account": name_of(r["account_id"]), "outcome": r["outcome"], "reason": r.get("reason"), "held_feature": (r.get("with_ai_option") or {}).get("name") or (r.get("selected") or {}).get("name")})
    json.dump(out, open(os.path.join(ROOT, "out", "latest", "adopting_journeys.json"), "w"), ensure_ascii=False)
    return out

if __name__ == "__main__":
    o = build_all(); print(len(o["journeys"]), "journeys;", len(o["not_emailable_activity_gap"]), "Activity Gap accounts not emailable")
