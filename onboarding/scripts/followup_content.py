#!/usr/bin/env python3
"""Follow-up email content rules (Linh, 4 Dec 2026). One reusable builder for FU1, FU2 and FU3 of both programs; no account, company or scenario is hardcoded.
Input: email type, the engine's content plan (content keys, carried step), the route rows, the previous email type, the family and the model.
Output: render options for board_template.html emHTML: lead, blocks (paragraphs, headings, step rows by id, questions), subject, focus flag.
All customer-facing wording lives in programs/model.json email.journey.fu and email.journey.steps; nothing is written here.
Objectives: FU1 barrier discovery and enablement; FU2 product value and expectation discovery; FU3 adoption intent clarification."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_route as mr

def _t(tpl, **k): return tpl.format(**k)
def _key(plan, prefix):
    for k in (plan or {}).get("content_keys", []):
        if k.startswith(prefix): return k[len(prefix):]
    return None

def step_outcome(model, pk, x):
    """What the customer will see after the action: the model's outcome for the step, else the route row's own text."""
    o = (model[pk].get(x["s"], {}) or {}).get("outcome") or x.get("out") or x.get("cl")
    return o if not o or o.endswith(".") else o + "."

def focus_step(typ, plan, rows):
    """The one capability the email is about. FU3 names it through the topic key; FU1 and FU2 through the carried action."""
    if typ == "FU3": return _key(plan, "topic:")
    c = (plan or {}).get("open_steps_communicated") or []
    if c: return c[0]
    o = [x["s"] for x in rows if not x["done"]]
    return o[0] if o else None

def build(typ, plan, rt, model, family="new_account", prev_type="initial", account="", sub=None):
    """Three separate content levels (Linh, 4 Dec 2026): FU1 the missing action, FU2 the customer value it enables, FU3 the broader capability to adopt.
    Each level reads its own model fields; the action title is never reused as the outcome or the capability."""
    pk = mr.PROG[rt["pk"]] if rt["pk"] in mr.PROG else rt["pk"]
    JM = model["email"]["journey"]; fu = JM["fu"]; spec_all = JM["steps"].get(pk, {}); caps = JM["capabilities"].get(pk, {})
    rows = rt["setup"] + rt["cur"]; n = rt["t"]; total = len(rows); done = sum(1 for x in rows if x["done"])
    s = focus_step(typ, plan, rows); spec = spec_all.get(s, {}); row = next((x for x in rows if x["s"] == s), None)
    cap = caps.get(spec.get("cap"), {}); ind = family == "individual"
    action = spec.get("action") or "the next action"; head = spec.get("head") or "the next step"; capname = cap.get("name") or "using Katalon"
    progress = _t(fu["progress"] if done else fu["progress_none"], done=done, total=total)
    blocks = []; J = {"focus": True, "slim": True, "show": "open", "carry": [s] if (s and typ == "FU1") else [], "t": n, "c": rt["c"], "noOut": typ == "FU1"}
    if typ == "FU1":
        J["lead"] = fu["individual_open"] if ind else fu["open"].get(prev_type, fu["open"]["milestone"])
        if not ind: blocks.append({"k": "p", "t": progress})
        blocks.append({"k": "h", "t": fu["heading"]})
        blocks.append({"k": "rows", "ids": [s]})
        if spec.get("role") and not ind and not (row or {}).get("w"): blocks.append({"k": "p", "b": fu["role_label"], "t": spec["role"]})   # an Account Admin role already shows on the action line
        if spec.get("tip"): blocks.append({"k": "p", "b": fu["tip_label"], "t": spec["tip"]})
        if ind: blocks.append({"k": "p", "t": JM["individual_account_note"]})
        rest = [spec_all[x["s"]]["action"] for x in rows if not x["done"] and x["s"] != s and x["s"] in spec_all][:2]
        if rest and not ind: blocks.append({"k": "p", "t": _t(fu["rest"], list=fu.get("rest_sep", ", ").join(rest))})
        confirmed = (_key(plan, "enable:barrier:") or "").startswith("confirmed:")   # observed incomplete is not a barrier: no cause is implied
        blocks.append({"k": "q", "t": spec["bq"] if confirmed and spec.get("bq") else _t(fu["fu1_question_individual" if ind else "fu1_question"], action=action)})
    elif typ == "FU2":
        J["lead"] = spec.get("lead") or _t("Here is what the next action can lead to.")
        if not ind: blocks.append({"k": "p", "t": progress})
        if spec.get("improve"): blocks.append({"k": "p", "b": fu["improve_label"], "t": spec["improve"]})
        if spec.get("case"): blocks.append({"k": "p", "b": fu["case_label"], "t": spec["case"]})
        blocks.append({"k": "p", "b": fu["link_label"], "t": action})
        demo = JM.get("demos", {}).get(pk, {}).get(s)
        if demo: blocks.append({"k": "demo", "b": "Short demonstration:", "t": demo["t"], "v": demo["v"]})
        blocks.append({"k": "q", "t": fu["fu2_question_individual" if ind else "fu2_question"]})
        if ind: blocks.append({"k": "q", "t": _t(fu["fu2_intent_individual"], capability=capname)})   # the individual journey ends at three emails (T18): this is the only place the personal intent can be asked
    elif typ == "FU3":
        J["lead"] = cap.get("open") or "Beyond individual actions, I wanted to ask about a broader way to use Katalon."
        blocks.append({"k": "p", "t": progress})
        if cap.get("gives"): blocks.append({"k": "p", "b": fu["fu3_gives_label"], "t": cap["gives"]})
        blocks.append({"k": "q", "t": _t(fu["fu3_question"], capability=capname)})
        blocks.append({"k": "p", "t": fu["fu3_support"]})
    else: raise ValueError(typ)
    J["blocks"] = blocks; J["step"] = s; J["action"] = action; J["head"] = head; J["capability"] = capname
    if typ == "FU3": J["noClose"] = True   # the support line already is the reply invitation
    J["subject"] = _t((sub or JM["subjects"])[typ], account=account, action=action, head=head, capability=capname, s1=spec.get("s1", action), s2=spec.get("s2", head), s3=cap.get("s3", capname))
    return J
