#!/usr/bin/env python3
"""Progressive email journeys for the strategy engine (Playbook sections 8 and 9). SHADOW: renders only; nothing is sent. English only (fallback rule).
Every sentence comes from verified catalog fields (how to use, outcome, documentation, approved video). The workflow direction card replaces the onboarding milestone bar in progressive adoption emails only.
Real accounts get paths built from their own decision; scenarios without real evidence are labelled SYNTHETIC and use constructed evidence."""
import html, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strategy_engine as S

def esc(x): return html.escape(str(x), quote=True)
_WC = {}
def _W():
    if not _WC: _WC.update(S.J("programs", "customer_wording.json")["features"])
    return _WC
def feature(key):
    C = S.ctx(); f = C["feat"][key]; c = C["catkey"][key]; k = C["kn"].get(key) or {}
    v = f.get("customer_video") or {}; vid = v.get("value") if v.get("state") == "approved id" else None
    out = {"key": key, "id": f["id"], "name": c["name"], "how": c.get("how_to_use") or f.get("recommended_action"), "outcome": k.get("outcome") or f.get("value"), "doc": (f.get("documentation") or [None])[0],
            "video": ("https://www.youtube.com/watch?v=" + vid) if vid else None, "roles": k.get("roles") or [], "held": None}
    w = _W().get(key)   # customer-facing wording policy: objective and practical action from validated docs, not catalog names
    if w:
        out.update(name=w["name"], how=w["action"] if w.get("action") else out["how"], outcome=w.get("outcome") or out["outcome"], held=None if w.get("ready") else w.get("hold_reason"), doc=(w.get("validation") or {}).get("docs") or out["doc"])
        if w.get("video"): out["video"] = "https://www.youtube.com/watch?v=" + w["video"]
    return out
def step_features(sid, step, pl):
    C = S.ctx(); keys = [k for c in C["strat"][sid]["steps"][step]["caps"].get(pl, []) for k in S.capkeys(c, pl)]
    return [feature(k) for k in keys]

def card(done, here, later, synthetic):
    """Workflow direction card: where the team is, this step, what may come later. Not the onboarding milestone bar."""
    cell = lambda cls, lab, txt: '<div class="sxc %s"><div class="sxl">%s</div><div>%s</div></div>' % (cls, esc(lab), esc(txt))
    return '<div class="sxcard" aria-label="Workflow direction">%s<span class="sxa">&#8594;</span>%s<span class="sxa">&#8594;</span>%s</div>' % (cell("done", "Where you are", done or "Your current workflow"), cell("now", "This step", here), cell("next", "Later", later or "Chosen when this step is in use"))

def cust(p):
    """Customer-oriented subject phrase from the verified outcome sentence, never the raw catalog name."""
    o = (p.get("outcome") or "").strip().rstrip(".")
    if not o: return "a useful next step in True Platform"
    o = re.sub(r"^The team ", "your team ", o)
    return o if len(o) <= 85 else o[:85].rsplit(" ", 1)[0]
def render(kind, c):
    """kind: initial | progressive | continue | fu1 | fu2 | fu3 | recovery. c: context dict. Returns subject, paragraphs, tiles, direction card, links, html, text and the internal decision panel."""
    p = c["primary"]; prev = c.get("prev"); team = c.get("team", "your team"); ev = c.get("evidence_sentence"); tiles = c.get("tiles") or []
    links = [("Guide", p["doc"])] if p.get("doc") else []
    if p.get("video"): links.append(("2-minute video", p["video"]))
    if kind == "initial":
        subject = "%s: %s" % (c["account"], cust(p)); why = c.get("why_now") or (ev and "Your team already has %s." % ev) or "Your team can take a useful next step in True Platform."
        lead = ("More of your team can start with %s, using the results already there. %s" % (p["name"], p["outcome"] or "")) if c.get("gap") == "MEMBER_GAP" else ("A good next step is %s. %s" % (p["name"], p["outcome"] or ""))
        paras = [why, lead, "How: %s" % (p["how"] or "")] + (["Best for: %s." % ", ".join(p["roles"])] if (c.get("gap") == "MEMBER_GAP" and p.get("roles")) else []); rel = "First recommendation: no earlier suggestion in this journey."
    elif kind in ("progressive", "continue"):
        subject = "%s: next step, %s" % (c["account"], cust(p)); done = c.get("completed")
        paras = [("Thank you: %s." % done) if (kind == "progressive" and done) else ("Thank you for trying %s." % prev["name"] if prev else "Thank you for the work so far."),
                 ("That sets up %s. %s" % (p["name"], p["outcome"] or "")) if kind == "progressive" else "In case it helps, here is the same step with a closer look: %s." % p["name"], "How: %s" % (p["how"] or "")]
        rel = "Follows %s: %s." % (prev["name"] if prev else "the earlier step", "completion seen, so the next step is offered" if kind == "progressive" else "partial progress seen, so the same step continues")
    elif kind == "fu1":
        subject = "Re: %s" % p["name"]; paras = ["Last time I suggested %s." % p["name"], "What got in the way of trying it? A line or two is plenty, and I will help with that part."]; rel = "Same step as the previous email; asks about the barrier, not a new action."; links = links[:1]
    elif kind == "fu2":
        subject = "Re: %s" % p["name"]; paras = ["Teams use %s to get this result: %s" % (p["name"], (p["outcome"] or "a clearer view of their testing").rstrip(".") + "."), "Is that something your team needs right now? If something else matters more, tell me and I will point you there."]; rel = "Same step; asks whether the outcome matters, with no repeated instruction."; links = []
    elif kind == "fu3":
        subject = "Should I keep sending ideas?"; paras = ["I only want to send what is useful to %s." % team, "Should I keep sending ideas for this area, or pause for now? Either answer is fine."]; rel = "Asks about intent only; no action is repeated."; links = []
    else:   # recovery
        subject = "%s: a short guide, in case it helps" % c["account"]; paras = [c.get("why_now") or "Whenever your team is ready, here is a short guide that may save time.", "%s. %s" % (p["name"], p["outcome"] or ""), "How: %s" % (p["how"] or "")]; rel = "Follows the investigation of the recent change; offers enablement only."
    paras.append("Reply to this email anytime and I will gladly help.")
    tiles_html = ("".join('<div class="sxt"><b>%s</b><span>%s</span><i>%s</i></div>' % (esc(t["value"]), esc(t["label"]), esc(t["window"])) for t in tiles[:3])) if kind in ("initial", "progressive", "continue", "recovery") else ""
    direction = card(c.get("done_label"), p["name"], c.get("later_label"), c.get("synthetic")) if kind in ("initial", "progressive", "continue") else ""
    ln = "".join('<a href="%s">%s</a> ' % (esc(u), esc(l)) for l, u in links)
    body = '<div class="sxm"><div class="sxs">Subject: %s</div><p>Hi %s,</p>%s%s%s%s<p>Best regards,<br>Amelia</p></div>' % (esc(subject), esc(c.get("greeting", "team")), ('<div class="sxtl">%s</div>' % tiles_html) if tiles_html else "", direction, "".join("<p>%s</p>" % esc(x) for x in paras), ('<p>%s</p>' % ln) if ln else "")
    text = " ".join([subject, "Hi", c.get("greeting", "team")] + paras)
    return {"kind": kind, "subject": subject, "paragraphs": paras, "tiles": tiles[:3], "links": [{"label": l, "url": u} for l, u in links], "html": body, "text": text, "words": len(re.findall(r"\S+", text)), "direction_card": bool(direction),
            "internal": {"why_now": paras[0], "relation_to_previous": rel, "action": p["how"], "value": p["outcome"], "primary_feature": {"id": p["id"], "name": p["name"]}, "decides_next": c.get("decides"), "synthetic": bool(c.get("synthetic"))}}

DECIDES = "Next email depends on completion evidence for this step: completed gives the next step, partial continues the step, reliable no progress gives the follow-up, unknown evidence holds."
def path(out, pl, tiles, ev_sentence, account, synthetic=False, steps=None, start=None, strat=None, held_checker=None, gap_type=None):
    """Three paths for one decision: success (Initial then progressive steps), partial (Initial then continue then progressive) and no progress (Initial then FU1, FU2, FU3). Steps that cannot be rendered are shown as Hold with the reason, never skipped silently."""
    C = S.ctx(); sid = strat or out["selected"]["strategy"]; s0 = start or out["selected"]["entry_step"]; order = list(C["strat"][sid]["steps"]); i0 = order.index(s0)
    if gap_type: out = dict(out or {}, gap_type=gap_type)
    while i0 < len(order) - 1 and synthetic and not step_features(sid, order[i0], pl): i0 += 1   # scenarios only: start at the first step that has a catalog feature
    def ctx(i, kind_prev=None):
        feats = step_features(sid, order[i], pl)
        if not feats or feats[0].get("held"): return None
        return {"primary": feats[0], "account": account, "greeting": "team", "tiles": tiles, "evidence_sentence": ev_sentence, "synthetic": synthetic, "decides": DECIDES, "gap": (out or {}).get("gap_type"),
                "done_label": (C["strat"][sid]["entry"] if i == 0 else ("Using " + ((step_features(sid, order[i - 1], pl) or [{"name": "the earlier step"}])[0]["name"]))), "later_label": next((f[0]["name"] for f in (step_features(sid, order[m], pl) for m in range(i + 1, len(order))) if f and f[0]["name"] != (feats[0]["name"])), None)}
    first = ctx(i0)
    if not first: return {"success": [], "partial": [], "no_progress": [], "note": "no feature for the entry step"}
    ini = render("initial", first); ini["label"] = "Email 1 · Initial Recommendation · %s %s" % (sid, order[i0])
    success = [ini]; prevf = first["primary"]; seen = {first["primary"]["key"]}
    for j in range(i0 + 1, min(len(order), i0 + 4)):
        c = ctx(j); lab = "%s %s" % (sid, order[j])
        if c and c["primary"]["key"] in seen: continue   # a capability already offered in this path is not a next step
        if c: seen.add(c["primary"]["key"])
        if not c: success.append({"kind": "hold", "label": "Email %d · %s" % (len(success) + 1, lab), "reason": "no catalog feature for this step in this package"}); continue
        hold = held_checker(j) if held_checker else None
        if hold: success.append({"kind": "hold", "label": "Email %d · Hold at %s" % (len(success) + 1, lab), "reason": hold}); break
        c["prev"] = prevf; c["completed"] = "your team is now using %s" % prevf["name"]
        e = render("progressive", c); e["label"] = "Email %d · Progressive Recommendation · %s" % (len(success) + 1, lab); success.append(e); prevf = c["primary"]
    partial = [ini]
    cc = dict(first, prev=first["primary"]); e = render("continue", cc); e["label"] = "Email 2 · Progressive (continue) · %s %s" % (sid, order[i0]); partial.append(e)
    nj = next((m for m in range(i0 + 1, len(order)) if ctx(m) and ctx(m)["primary"]["key"] != first["primary"]["key"]), None)
    if nj is not None and not (held_checker and held_checker(nj)):
        c2 = ctx(nj); c2["prev"] = first["primary"]; c2["completed"] = "your team has now used %s" % first["primary"]["name"]; e = render("progressive", c2); e["label"] = "Email 3 · Progressive · %s %s" % (sid, order[nj]); partial.append(e)
    nop = [ini]
    for n, k in ((2, "fu1"), (3, "fu2"), (4, "fu3")):
        e = render(k, dict(first, prev=first["primary"])); e["label"] = "Email %d · %s · %s %s" % (n, {"fu1": "FU1 Barrier Discovery", "fu2": "FU2 Value Discovery", "fu3": "FU3 Intent Clarification"}[k], sid, order[i0]); nop.append(e)
    return {"success": success, "partial": partial, "no_progress": nop, "strategy": sid, "start": order[i0], "note": "Success, partial and no-progress paths differ by evidence. Cap of four proactive emails applies to every path."}

# ---------------------------------------------------------------- Participation emails (reuse of the advisor's participation renderer, feature stripped)
import adopting_email as AE
PT_LABEL = {"initial": "Initial · Participation", "FU1": "FU1 Barrier Discovery · Participation", "FU2": "FU2 Value Discovery · Participation", "FU3": "FU3 Intent Clarification · Participation"}
def pt_emails(aid, account):
    """Participation-only emails. Reuses adopting_email.build_sequence with no feature, so nothing unauthorized can be named. Returns (emails, hold_reason). A missing first task or unauthorized feature wording is a Hold, never an empty email."""
    rec = S.ctx()["adv"].get(aid)
    if not rec: return [], "no advisor record"
    ft = (rec.get("participation") or {}).get("first_task") or {}
    base = rec if (ft.get("key") == "feature" and rec.get("feature_authorized") and rec.get("selected")) else dict(rec, feature_authorized=False, selected=None)   # the advisor-authorized first-task feature is kept; nothing else is introduced
    try: seq = AE.build_sequence(base, "en", account)
    except AE.EmailHold as x: return [], str(x)
    out = []
    for n, e in enumerate(seq, 1):
        typ = e.get("type") or ["initial", "FU1", "FU2", "FU3"][n - 1]
        txt = e.get("text", ""); e = dict(e, html=re.sub(r'<div class="emh">.*?</div></div>(?=<div class="emp">)', "", e["html"], flags=re.S))   # the preview header (addresses) is never shown on the board
        out.append({"kind": "pt_" + str(typ).lower(), "label": "Email %d · %s" % (n, PT_LABEL.get(typ, str(typ))), "subject": e["subject"], "html": e["html"], "text": txt, "words": len(re.findall(r"\S+", txt)),
                    "links": [{"label": "Link", "url": u} for u in e.get("links", [])], "direction_card": False, "internal": {"lane": "participation", "objective": e.get("objective"), "recommendation_id": e.get("recommendation_id")}})
    return out, None
