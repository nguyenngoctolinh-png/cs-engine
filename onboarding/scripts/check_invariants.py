#!/usr/bin/env python3
"""Per-account invariants across all True Automation and True Manual accounts (Linh, 3 Dec 2026). Data level, no browser.
Per account (from stage_scan, step_check and programs/model.json, via model_route.route):
  I1 THIS WEEK is the first unreached milestone of the proof, and next.first (when not a Set up step) belongs to it
  I2 done count (milestones reached in order) is less than THIS WEEK
  I3 the checklist has every done and missing step of Set up and of the milestone, in model order
  I4 the 'You reach milestone N when you:' sentence is built from that checklist
  I5 each missing step has a video, a with-AI video or a deliberate single option; with-AI videos equal the model
  I6 no internal label in customer-facing text (no AI version, if owned, (owned), unknown, licence mismatch)
  I7 no unresolved conflict between stage_scan milestones and step_check
An account that fails any invariant is fail-closed on the board: 'needs fix (internal)', never the email, not ready to send.
Writes out/latest/invariants.json. Exit 1 only on a structural failure (I2 to I6: a bug in the model or the code); I1 and I7 conflicts are
counted and shown on the board, they do not stop the run. Run from the repo root: python3 onboarding/scripts/check_invariants.py"""
import json, os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_route as mr
import model_pairs as mp
R = mr.R
J = lambda *p: json.load(open(os.path.join(R, *p)))
BANNED = ("no AI version", "if owned", "(owned)", "unknown", "licence mismatch", "Studio licence")
def customer_text(rt, model):
    t = []
    for x in rt["setup"] + rt["cur"]:
        t += [x["t"], x["dt"], x["cl"]] + [a["w"] + " " + a["t"] for a in x.get("ai", [])]
    t += [rt["sentence"]] + [c for l in rt["later"] for c in l["cl"]]
    return " ".join(t)
def main():
    m = mr.load_model(); ss = J("out", "latest", "stage_scan.json"); sc = J("out", "latest", "step_check.json"); acc = J("data", "accounts.json")
    bd = {c["id"]: c for c in J("data", "board_data.json")["cohort"]}
    cnt = collections.Counter(); ex = collections.defaultdict(list); struct = []; tot = 0
    for i, a in acc.items():
        if i == "_meta" or a.get("program") not in ("true_automation", "true_manual"): continue
        if i not in ss or i not in sc or not sc[i].get("steps"): continue
        tot += 1; b = bd.get(i, {})
        r = mr.route(m, a["program"], ss[i], sc[i], {"ks": b.get("ks"), "tup": b.get("tup"), "rw": b.get("rw"), "id": i})
        if not r: cnt["no route"] += 1; continue
        pk = mr.PROG[a["program"]]; steps = {k_: v_ for k_, v_ in m[pk].items() if not v_.get("plan_only")}
        sm = (ss[i].get("signals") or {}).get("milestones") or {}
        ms = [mr.tv(sm.get("m%d" % k)) for k in (1, 2, 3, 4)]
        c0 = 0
        while c0 < 4 and ms[c0] is True: c0 += 1
        c = r["c"]; t = r["t"]; bad = []
        if not (c == c0 or r["reopened"]): bad.append("I1 reached count differs from the proof")
        if not c < t: bad.append("I2 done count %d is not below THIS WEEK %d" % (c, t))
        exp = [s for s, d in steps.items() if (d.get("setup") or d["milestone"] == t) and s in {x["s"] for x in r["setup"] + r["cur"]}]
        got = [x["s"] for x in r["setup"] + r["cur"]]
        if t <= 4 and not r["empty"] and [x for x in got if x in exp] != exp or sorted(got) != sorted(set(got)): bad.append("I3 checklist is not in model order or lacks a step")
        st = mr.statuses(m, pk, sc[i], {"ks": b.get("ks"), "tup": b.get("tup"), "rw": b.get("rw"), "id": i})
        known = {s for s, d in steps.items() if (d.get("setup") or (t <= 4 and d["milestone"] == t)) and st[s] != "u"}
        if t <= 4 and not r["empty"] and not known <= set(got): bad.append("I3 known steps missing from the checklist: %s" % sorted(known - set(got)))
        if r["cur"] and r["sentence"] != mr.sentence(m, t, [steps[x["s"]]["clause"] for x in r["cur"]], pk): bad.append("I4 sentence is not built from the checklist")
        for x in r["setup"] + r["cur"]:
            d = steps[x["s"]]
            if not x["done"]:
                if not (d.get("video") or d.get("with_ai") or d.get("single_option")): bad.append("I5 step %s has no option" % x["s"])
                if sorted(y["v"] for y in x.get("ai", [])) != sorted(y for y in d.get("with_ai", []) if (m["ai_pairs"]["labels"].get(y) or {}).get("needs") != "jira"): bad.append("I5 step %s with-AI list differs from the model" % x["s"])
        # I8 (Linh, 3 Dec 2026): the with-AI option of next is the pair of its own step (program, milestone, step), and TestCloud is mentioned only when ownership is confirmed
        nx = sc[i].get("next") or {}; f0 = ((nx.get("first") or [{}])[0] or {}).get("step"); wa = (nx.get("options") or {}).get("with_ai")
        if f0 in steps:
            want = [y for y in mp.pairs_for(mr.PLABEL[pk], f0) if (m["ai_pairs"]["labels"].get(y) or {}).get("needs") != "jira"]
            got_ai = [wa["video"]] + ([wa["alt_video"]] if isinstance(wa, dict) and wa.get("alt_video") else []) if isinstance(wa, dict) else []
            if got_ai[:1] != want[:1]: bad.append("I8 with-AI option of next step %s is not the pair of that step (%s vs %s)" % (f0, got_ai, want))
        tcv = (m.get("special_videos") or {}).get("testcloud_run"); owned_tc = ((a.get("owns") or {}).get("testcloud") or {}).get("owned") is True
        if not owned_tc and ("testcloud" in json.dumps(nx, ensure_ascii=False).lower() or (tcv and tcv in json.dumps(nx))): bad.append("I8 TestCloud in next although ownership is not confirmed")
        low = customer_text(r, m).lower()
        for w in BANNED:
            if w.lower() in low: bad.append("I6 internal label in customer text: %s" % w)
        struct_bad = [x for x in bad]
        if struct_bad: struct.append((i, struct_bad)); cnt["structural"] += 1
        fx = r["fx"]
        for f in fx: cnt["I7/I1 conflict: " + re.sub(r"\d+|step \S+|\S+/\S+", "#", f)[:70]] += 1
        cnt["fail closed (needs fix)" if (fx or bad) else "ok"] += 1
        if fx or bad:
            ex["fix"].append(dict(id=i, program=a["program"], stage=a.get("stage"), this_week=t, reasons=fx + bad))
    out = dict(accounts_checked=tot, counts=dict(cnt), structural_failures=struct[:20], examples=ex["fix"][:20])
    json.dump(out, open(os.path.join(R, "out", "latest", "invariants.json"), "w"), indent=1)
    print("invariants: %d accounts, %d ok, %d fail closed (needs fix), %d structural" % (tot, cnt["ok"], cnt["fail closed (needs fix)"], cnt["structural"]))
    if struct:
        for i, b in struct[:10]: print(" ", i, b, file=sys.stderr)
        sys.exit(1)
if __name__ == "__main__": main()
