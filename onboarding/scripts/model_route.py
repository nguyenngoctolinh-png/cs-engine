#!/usr/bin/env python3
"""Route per account, generated only from programs/model.json (Linh, 3 Dec 2026). Shared by assemble_board_data.py, check_invariants.py and the golden cases.
route(...) returns None for a program without steps, else a dict:
  c        milestones reached in order (stage_scan signals.milestones m1..m4, true only); t = c + 1 is THIS WEEK (5 when all four are reached)
  setup    steps flagged setup (a, b, c), known status only, shown first when one is missing
  cur      every known (done or missing) step of milestone t in model order; unknown steps are listed in omit
  sentence 'You reach milestone t when you: ...' built from the clause of each cur step
  later    clauses of the steps of later milestones, reached the names of milestones 1..c
  fx       conflicts (reasons) between stage_scan proof and step_check; any reason means the account shows 'needs fix (internal)', never the email.
Nothing here types customer text: names, clauses, done texts, docs and videos come from the model."""
import datetime, json, os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROG = {"True Automation": "true_automation", "True Manual": "true_manual", "true_automation": "true_automation", "true_manual": "true_manual"}
PLABEL = {"true_automation": "True Automation", "true_manual": "True Manual"}

_LK = {}

def _links():
    if "l" not in _LK:
        try:
            j = json.load(open(os.path.join(R, "data", "account_links.json")))
            act = (j.get("_meta") or {}).get("last_activity_by_account") or {}
            _LK["l"] = {k: dict(v, has_activity=bool(act.get(k))) for k, v in (j.get("accounts") or {}).items()}
        except Exception: _LK["l"] = {}
    return _LK["l"]

def load_model():
    return json.load(open(os.path.join(R, "programs", "model.json")))

def n_of(d, text):
    """n parsed from a step_check text built from the model template with {n} (e.g. 'Add 8 licensed users ...'), else None."""
    if "{n}" not in d.get("first", ""): return None
    mm = re.fullmatch(re.escape(d["first"]).replace(r"\{n\}", r"(\d+)"), text or "")
    return int(mm.group(1)) if mm else None

def fix_singular(model, text):
    """A step_check text for a model template with {n} and n = 1 becomes the model's first_one text (data-driven, no typed pattern)."""
    for pg in ("true_automation", "true_manual"):
        for d in model[pg].values():
            if d.get("first_one") and n_of(d, text) == 1: return d["first_one"]
    return text

def join_clauses(cl):
    if not cl: return ""
    return (cl[0] if len(cl) == 1 else ", ".join(cl[:-1]) + " and " + cl[-1]) + "."

_WIN = {}

def windows(model):
    if "w" in _WIN: return _WIN["w"]
    _WIN["w"] = _windows(model)
    return _WIN["w"]

def _windows(model):
    """Window bounds from model.windows and the step_check run (_meta.week_monday, _meta.generated_at). One value for evidence, status and text."""
    try: meta = json.load(open(os.path.join(R, "out", "latest", "step_check.json")))["_meta"]
    except Exception: return {}
    w = model.get("windows") or {}
    gen = datetime.date.fromisoformat(str(meta["generated_at"])[:10]); wk = re.sub(r"\D", "", str(meta["week_monday"]))
    mon = datetime.date(int(wk[:4]), int(wk[4:6]), int(wk[6:8]))
    e3 = mon + datetime.timedelta(days=6); e4 = gen - datetime.timedelta(days=1)
    return {"m3": (e3 - datetime.timedelta(days=w["m3"]["weeks"] * 7 - 1), e3), "m4": (e4 - datetime.timedelta(days=w["m4"]["days"] - 1), e4)}

def window_text(model, pk, n):
    t = (((model.get("milestones") or {}).get(pk) or {}).get(str(n)) or {}).get("window_text")
    w = model.get("windows") or {}
    return t.format(min_weeks=w["m3"]["min_weeks"], weeks=w["m3"]["weeks"], days=w["m4"]["days"]) if t else ""

def sentence(model, n, clauses, pk=None):
    base = model["email"]["reach_prefix"].format(n=n) + " " + join_clauses(clauses)
    wt = window_text(model, pk, n) if pk else ""
    return base + (" " + wt if wt else "")

def tv(v):
    return True if v is True else False if v is False else None

LAST = re.compile(r"last (\d{4})-(\d{2})-(\d{2})")

def statuses(model, pk, sc, flags):
    """done (d), missing (m) or unknown (u) per model step. e, e2, e3 follow one rule: any Studio or KRE run in fct_execution means all
    three are done (step e status), otherwise missing. f is missing when the account owns Studio and its uploaded runs are 0."""
    st = {}
    steps = sc.get("steps") or {}
    for s in model[pk]:
        if model[pk][s].get("plan_only"): continue
        v = (steps.get(s) or {}).get("status")
        st[s] = "d" if v == "done" else "m" if v == "missing" else "u"
        if st[s] == "m" and model[pk][s].get("manual_unobservable"): st[s] = "u"   # manual completion leaves no signal: no AI evidence is Unknown, never missing (Linh, 3 Dec 2026)
    win = windows(model)
    for s_, d in model[pk].items():   # M3 and M4 steps tick only when the last event falls inside the window (Linh, 3 Dec 2026)
        if d.get("window") and st.get(s_) == "d":
            mm = LAST.search((steps.get(s_) or {}).get("evidence", ""))
            if mm and d["window"] in win and datetime.date(int(mm.group(1)), int(mm.group(2)), int(mm.group(3))) < win[d["window"]][0]: st[s_] = "m"
    if pk == "true_automation":
        e = "d" if (steps.get("e") or {}).get("status") == "done" else "m"
        for s in ("e", "e2", "e3"): st[s] = e
        if flags.get("ks") and flags.get("tup") == 0: st["f"] = "m"
    return st

def route(model, program, ss, sc, flags, jira=False):
    pk = PROG.get(program)
    if not pk or not sc or not sc.get("steps") or not ss: return None
    steps = {k: v for k, v in model[pk].items() if not v.get("plan_only")}; titles = model["videos"]; labels = model["ai_pairs"].get("labels") or {}
    sm = (ss.get("signals") or {}).get("milestones") or {}
    ms = [tv(sm.get("m%d" % k)) for k in (1, 2, 3, 4)]
    c = 0
    while c < 4 and ms[c] is True: c += 1
    st = statuses(model, pk, sc, flags)
    reopened = False
    if pk == "true_automation" and flags.get("ks") and flags.get("tup") == 0 and st["f"] == "m" and c >= 2:
        c, reopened = 1, True   # Linh 3 Dec 2026: Studio owned and True Platform results are manual or none: the integration is the step to do, milestone 2 is open again
    t = c + 1
    first = ((sc.get("next") or {}).get("first")) or []
    ftext = {f.get("step"): f.get("text") for f in first if isinstance(f, dict)}
    def item(s):
        d = steps[s]
        x = {"s": s, "done": st[s] == "d", "cl": d["clause"], "dt": d["done_text"], "p": d.get("product", ""), "v": d.get("video")}
        n = n_of(d, ftext.get(s))
        x["t"] = (d.get("first_one") if (n == 1 and d.get("first_one")) else d["first"].format(n=n)) if n is not None else d["do"]   # step text only from the model
        if str(d.get("who", "")).startswith("Account Admin"): x["w"] = "Account Admin"
        if d.get("doc"): x["d"] = d["doc"]
        if d.get("link"):   # a link only when both katone_domain and the most recent real project_id are known (data/account_links.json), and the template is verified (check_model)
            lk = _links().get(str(flags.get("id")), {}) if flags.get("id") is not None else {}
            dom = (flags.get("katone_domain") or lk.get("katone_domain") or "").strip(); pid = flags.get("project_id") or lk.get("project_id")
            if dom and pid and (lk.get("has_activity") or flags.get("project_id")): x["l"] = d["link"].format(katone_domain=dom, project_id=pid)
        ai = [{"v": i, "t": titles.get(i, ""), "w": (labels.get(i) or {}).get("when", "")} for i in d.get("with_ai", []) if (labels.get(i) or {}).get("needs") != "jira" or jira]
        if ai: x["ai"] = ai
        return x
    setup = [item(s) for s, d in steps.items() if d.get("setup") and st[s] != "u"]
    cur, omit = [], []
    if t <= 4:
        for s, d in steps.items():
            if d["milestone"] == t and not d.get("setup"):
                (cur if st[s] != "u" else omit).append(s)
    empty = bool(t <= 4 and not cur and omit)
    if empty: cur, omit = omit, []   # nothing measurable: list the milestone steps as to do, flagged empty
    cur_items = [item(s) for s in cur]
    for x in cur_items:
        if empty: x["done"] = False
    # content fields (Linh, 3 Dec 2026): one line of reason per open step when the milestone has several open steps; the expected outcome when only one step is open
    # (the milestone value already gives the reason); a prerequisite only when a prerequisite step is not done and is not already listed in this email
    shown = {x["s"] for x in setup + cur_items}; open_cur = [x for x in cur_items if not x["done"]]
    for x in open_cur:
        d = steps[x["s"]]
        if len(open_cur) > 1:
            if d.get("value"): x["val"] = d["value"]
        elif d.get("outcome"): x["out"] = d["outcome"]
        elif d.get("value"): x["val"] = d["value"]
        if d.get("prereq") and [r for r in (d.get("prereq_steps") or []) if st.get(r) != "d" and r not in shown]: x["pre"] = d["prereq"]
    later = [{"n": n, "cl": [d["clause"] for d in steps.values() if d["milestone"] == n and not d.get("setup")]} for n in range(t + 1, 5)]
    later = [x for x in later if x["cl"]]
    rt = {"c": c, "t": t, "pk": PLABEL[pk], "reopened": reopened, "pk": PLABEL[pk], "setup": setup, "cur": cur_items, "omit": omit, "empty": empty, "later": later, "reached": list(range(1, c + 1)),
          "sentence": sentence(model, t, [x["cl"] for x in cur_items], pk) if cur_items else ""}
    fx = []; fxs = []
    f0 = first[0].get("step") if first and isinstance(first[0], dict) else None
    if f0 in steps and not steps[f0].get("setup") and t <= 4 and steps[f0]["milestone"] != t:
        fx.append("the first step to ask for (%s) belongs to milestone %d but the proof says THIS WEEK is milestone %d" % (steps[f0]["do"], steps[f0]["milestone"], t)); fxs.append(f0)
    for k in range(1, c + 1):   # reached milestones are shown as ticked lines, so their steps must all be done (later reached milestones are shown as Later)
        if True:
            bad = [s for s, d in steps.items() if d["milestone"] == k and not d.get("setup") and st[s] == "m"]
            if bad: fx.append("proof says milestone %d is reached but %s not done in the step check: %s" % (k, "this step is" if len(bad) == 1 else "these steps are", "; ".join(steps[b_]["do"] for b_ in bad))); fxs.extend(bad)
    if t <= 4 and cur_items and not empty and all(x["done"] for x in cur_items):
        mk = (((model.get("milestones") or {}).get(pk) or {}).get(str(t)) or {})
        mw = (model.get("windows") or {}).get("m3") or {}
        rw = flags.get("rw")
        if mk.get("habit") and isinstance(rw, int) and not isinstance(rw, bool) and rw < mw.get("min_weeks", 2):
            rt["habit"] = {"n": rw, "min": mw["min_weeks"]}   # weekly habit in progress: the steps are inside the window, fewer than 2 weeks reviewed so far: Ready, not Needs fix
        else:
            unob = [s_ for s_ in omit if steps[s_].get("manual_unobservable")]
            if unob: rt["insufficient"] = unob   # Linh 3 Dec 2026: an Unknown step alone is not a data conflict; completion cannot be established, so Insufficient Evidence (Hold), never Needs Fix
            else: fx.append("every known step of milestone %d is done but the proof says it is not reached" % t); fxs.extend(x["s"] for x in cur_items)
    rt["fx"] = fx; rt["fx_steps"] = list(dict.fromkeys(fxs))
    # evidence class of the current milestone (Linh 3 Dec 2026): Needs Fix = reliable sources contradict; Insufficient Evidence = available evidence cannot establish completion;
    # Achieved = completion criteria satisfied; Not Achieved = reliable evidence shows an open step
    rt["evcls"] = "needs_fix" if fx else "insufficient" if rt.get("insufficient") else "achieved" if t > 4 else "not_achieved"
    return rt
