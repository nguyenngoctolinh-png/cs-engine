#!/usr/bin/env python3
"""Operating decline backtest (experimental, SHADOW ONLY, Linh 4 Dec 2026). Part of the strategy engine: strategy_engine.decide_operating reads assess() from here.
Rules (none is approved production policy; weights in programs/strategy_config.json stay approved: false):
  R1 participation decline: users with a counted action fall at least T below the baseline for N consecutive completed weeks
  R2 meaningful activity decline: counted actions (sum of usetime) fall at least T below the baseline for N consecutive completed weeks
  R3 recurring workflow interruption: an established recurring workflow stays silent longer than its own longest observed gap
  R4 critical reliability disruption: needs a verified incident or failure feed; none is available for Operating accounts, so it is never triggered from guesses
  R5 Watch: a one-week fluctuation (R1 or R2 true for the latest completed week only)
  R6 Unassessed: no usable baseline, a small population, a seat change inside the comparison, or missing data
Baseline = median of the 4 completed weeks before the suspected decline. Warehouse colour is supporting evidence only.
Inputs: out/latest/scan_operating_activity.json (counted actions, pulled 2026-12-04 through the authorized read-only warehouse connector) and scan_weeks.json (purchased licences per week, colour)."""
import json, os, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); LAT = os.path.join(ROOT, "out", "latest")
TH_MAIN, N_MAIN = 0.30, 2
MIN_USERS, MIN_ACTIONS = 3, 45   # comparison floor: a 30% fall must be at least one user (3 users) and one WATU-equivalent of actions (3 x 15)
_D = {}
def data():
    if _D: return _D
    a = json.load(open(os.path.join(LAT, "scan_operating_activity.json"))); w = json.load(open(os.path.join(LAT, "scan_weeks.json")))
    _D.update(act=a["accounts"], weeks=a["_meta"]["weeks"], wk=w["accounts"], meta=a["_meta"]); return _D

def median(x): return statistics.median(x)
def purchased_series(aid):
    D = data(); rows = D["wk"].get(aid) or []; by = {str(r[0]): r[7] for r in rows}
    return [by.get(w.replace("-", "")) for w in D["weeks"]]

def window_eval(series, s, n, th, floor):
    """Evaluate one window of n weeks starting at index s. Returns (state, baseline) with state decline | ok | not_comparable:<reason>."""
    if s < 4: return "not_comparable:fewer than 4 completed weeks before the window", None
    base = median(series[s - 4:s])
    if base == 0: return "not_comparable:no baseline (median is 0)", 0
    if base < floor: return "not_comparable:small population (baseline %s below the comparison floor %s)" % (base, floor), base
    return ("decline" if all(series[i] <= (1 - th) * base for i in range(s, s + n)) else "ok"), base

def seat_change(aid, s, n):
    P = purchased_series(aid)[max(0, s - 4):s + n]; vals = [p for p in P if p is not None]
    return len(set(vals)) > 1, (None if not vals else (min(vals), max(vals)))

def trigger_windows(aid, metric, th, n):
    """All windows with a valid comparison; each: start, state, baseline, recovery."""
    S = data()["act"][aid]; ser = S["touching"] if metric == "participation" else S["total"]; floor = MIN_USERS if metric == "participation" else MIN_ACTIONS; out = []
    for s in range(4, 12 - n + 1):
        st, base = window_eval(ser, s, n, th, floor)
        chg, rng = seat_change(aid, s, n)
        if chg: st = "not_comparable:licences purchased changed from %s to %s inside the comparison" % rng if rng else st
        w = {"start": s, "end": s + n - 1, "state": st, "baseline": base}
        if st == "decline":
            after = ser[s + n:s + n + 2]
            w["after"] = "not observable" if not after else ("recovered" if any(v > (1 - th) * base for v in after) else "continued decline")
        out.append(w)
    return out

def interruption(aid):
    S = data()["act"][aid]["touching"]; base = S[:8]; act = [i for i, v in enumerate(base) if v > 0]
    if len(act) < 4: return {"state": "not_assessable", "why": "no established recurring workflow: active in %d of the first 8 weeks (needs 4 or more)" % len(act)}
    runs, cur = [], 0
    for v in base:
        if v == 0: cur += 1
        else:
            if cur: runs.append(cur)
            cur = 0
    allowed = max(runs) if runs else 0
    tail = 0
    for v in reversed(S):
        if v == 0: tail += 1
        else: break
    last_active = max((i for i, v in enumerate(S) if v > 0), default=None)
    if tail > allowed and tail >= 2: return {"state": "interrupted", "why": "established recurring workflow (active %d of the first 8 weeks, longest quiet run %d) has been silent for %d completed weeks" % (len(act), allowed, tail), "silent_weeks": tail, "allowed": allowed}
    return {"state": "ok", "why": "silence of %d weeks is within the account's own cadence (longest quiet run %d)" % (tail, allowed)}

def small_population(aid):
    """Experimental, shadow-only path for accounts whose population is below the comparison floor. It never discards an account for being small: it weighs absolute and relative user loss, previous continuity, seat change, workflow interruption and data completeness.
    Returns state recover | investigate | watch | unassessed with the evidence behind it."""
    D = data(); S = D["act"][aid]; t = S["touching"]; q = S["watu15"]; P = purchased_series(aid)
    base_w = t[6:10]; rec_w = t[10:12]; qb = q[6:10]; qr = q[10:12]
    ev = {"baseline_weeks": base_w, "recent_weeks": rec_w, "qualified_baseline": qb, "qualified_recent": qr, "seats_recent": P[-6:]}
    complete = len(t) == 12 and all(v is not None for v in t) and any(p is not None for p in P[6:])
    if not complete: return {"state": "unassessed", "why": "data incomplete: weeks or seat history missing", "evidence": ev}
    base = statistics.median(base_w); cont = sum(1 for v in base_w if v >= 1)
    if base < 1 or cont < 3: return {"state": "unassessed", "why": "no previous participation continuity to lose (users active in %d of the 4 baseline weeks, median %s)" % (cont, base), "evidence": ev}
    lost_abs = base - max(rec_w); lost_rel = lost_abs / base; both = all(v <= (1 - TH_MAIN) * base for v in rec_w); last_only = rec_w[1] <= (1 - TH_MAIN) * base and not both
    seats = [p for p in P[6:] if p is not None]; seat_drop = (max(seats) - seats[-1]) if seats else 0; seat_ev = "licences purchased %s" % ("unchanged" if len(set(seats)) <= 1 else "changed %s -> %s" % (seats[0], seats[-1]))
    qloss = statistics.median(qb) - max(qr); ir = interruption(aid); interrupted = ir["state"] == "interrupted"
    ev.update(lost_users_absolute=lost_abs, lost_users_relative=round(lost_rel, 2), qualified_users_lost=qloss, seat_change=seat_ev, interruption=ir["state"], continuity_weeks=cont)
    if both and lost_abs >= 1:
        if seat_drop >= lost_abs: return {"state": "watch", "why": "participation fell by %g of %g users for 2 weeks, but licences purchased fell by %g: the eligible population changed" % (lost_abs, base, seat_drop), "evidence": ev}
        if interrupted or max(rec_w) == 0: return {"state": "recover", "why": "participation fell from %g to %g users (%d%%) for 2 completed weeks with prior continuity (%d of 4 weeks), %s%s: investigation trigger, not a diagnosis" % (base, max(rec_w), round(lost_rel * 100), cont, seat_ev, "; workflow interrupted" if interrupted else "; no participation left"), "evidence": ev}
        return {"state": "investigate", "why": "participation fell from %g to %g users (%d%%) for 2 completed weeks with prior continuity (%d of 4 weeks), %s; the workflow is not interrupted, so cause is unclear" % (base, max(rec_w), round(lost_rel * 100), cont, seat_ev), "evidence": ev}
    if last_only: return {"state": "watch", "why": "participation fell from %g to %g users in the latest week only: Watch, no persistence yet" % (base, rec_w[1]), "evidence": ev}
    return {"state": "stable", "why": "participation %s users against a baseline of %g: no meaningful loss" % (rec_w, base), "evidence": ev}

def assess(aid):
    """Experimental decision inputs for one Operating account at the main setting (30%, 2 weeks). Pure function of the pulled series."""
    D = data(); S = D["act"].get(aid)
    if not S: return {"state": "unassessed", "why": "no counted-action series was pulled for this account", "evidence": None}
    tot = S["total"]; res = {"series": {"touching": S["touching"], "watu15": S["watu15"], "total": S["total"]}, "rules": {}}
    if sum(tot) == 0:
        res.update(state="unassessed", why="no counted action in any of the 12 completed weeks: no baseline, so a decline cannot be measured"); res["rules"] = {"R3": interruption(aid)}; return res
    open_ = {}
    for metric in ("participation", "activity"):
        s = 12 - N_MAIN; st, base = window_eval(S["touching"] if metric == "participation" else tot, s, N_MAIN, TH_MAIN, MIN_USERS if metric == "participation" else MIN_ACTIONS)
        chg, rng = seat_change(aid, s, N_MAIN)
        if chg and not st.startswith("not_comparable"): st = "not_comparable:licences purchased changed from %s to %s inside the comparison" % rng
        # one-week fluctuation: latest week alone
        ser = S["touching"] if metric == "participation" else tot; floor = MIN_USERS if metric == "participation" else MIN_ACTIONS
        s1 = 11; st1, b1 = window_eval(ser, s1, 1, TH_MAIN, floor)
        open_[metric] = {"state": st, "baseline": base, "latest_week_alone": st1, "latest": ser[-2:]}
    res["rules"] = {"R1": open_["participation"], "R2": open_["activity"], "R3": interruption(aid), "R4": {"state": "not_assessable", "why": "no verified incident or failure feed exists for Operating accounts; nothing is inferred"}}
    r1, r2, r3 = open_["participation"], open_["activity"], res["rules"]["R3"]
    dec = [k for k, r in (("participation decline", r1), ("activity decline", r2)) if r["state"] == "decline"] + (["workflow interruption"] if r3["state"] == "interrupted" else [])
    watch = [k for k, r in (("participation", r1), ("activity", r2)) if r["state"] != "decline" and r["latest_week_alone"] == "decline"]
    nc = [r["state"] for r in (r1, r2) if r["state"].startswith("not_comparable")]
    if not dec and not watch and len(nc) == 2 and any("small population" in x for x in nc):
        sp = small_population(aid); res["small_population"] = sp
        if sp["state"] in ("recover", "investigate", "watch", "stable"):
            res.update(state={"recover": "decline", "investigate": "investigate"}.get(sp["state"], sp["state"]), why="small-population path: " + sp["why"]); res["path"] = "small_population"; return res
    if dec: res.update(state="decline", why="; ".join(dec) + " at the experimental setting (30% below the median of the 4 weeks before, 2 consecutive completed weeks)")
    elif watch: res.update(state="watch", why="one-week fluctuation in %s: Watch, no persistence yet" % " and ".join(watch))
    elif len(nc) == 2 and r3["state"] == "not_assessable": res.update(state="unassessed", why="not comparable: " + nc[0].split(":", 1)[1])
    elif len(nc) == 2: res.update(state="unassessed", why="not comparable: " + nc[0].split(":", 1)[1] + "; workflow cadence shows no interruption but cannot confirm stability")
    else: res.update(state="stable", why="no decline, interruption or fluctuation at the experimental setting; baseline valid for %s" % " and ".join(k for k, r in (("participation", r1), ("activity", r2)) if not r["state"].startswith("not_comparable")))
    return res

def colour(aid):
    rows = data()["wk"].get(aid) or []; return [r[6] for r in rows[-12:]]

def run():
    D = data(); ids = sorted(D["act"], key=int); grid = {}
    for th in (0.2, 0.3, 0.5):
        for n in (1, 2, 3):
            for metric in ("participation", "activity"):
                key = "%s|%d%%|%dw" % (metric, th * 100, n); acc_any, acc_open, valid, recovered, continued, notobs, windows = set(), set(), set(), 0, 0, 0, 0; inval = {}
                for a in ids:
                    ws = trigger_windows(a, metric, th, n)
                    for w in ws:
                        if w["state"].startswith("not_comparable"): inval[w["state"].split(":", 1)[1].split(" (")[0].split(" from")[0]] = inval.get(w["state"].split(":", 1)[1].split(" (")[0].split(" from")[0], 0) + 1
                        else: valid.add(a)
                        if w["state"] == "decline":
                            acc_any.add(a); windows += 1
                            if w["end"] == 11: acc_open.add(a)
                            else:
                                recovered += w["after"] == "recovered"; continued += w["after"] == "continued decline"; notobs += w["after"] == "not observable"
                grid[key] = {"accounts_triggered_any_time": len(acc_any), "accounts_open_now": len(acc_open), "accounts_with_a_valid_comparison": len(valid), "windows_triggered": windows, "after_recovered": recovered, "after_continued_decline": continued, "after_not_observable": notobs, "invalid_comparison_windows_by_reason": inval, "ids_open_now": sorted(acc_open, key=int), "ids_any_time": sorted(acc_any, key=int)}
    asm = {a: assess(a) for a in ids}
    r1 = {a for a in ids if asm[a]["rules"].get("R1", {}).get("state") == "decline"}; r2 = {a for a in ids if asm[a]["rules"].get("R2", {}).get("state") == "decline"}; r3 = {a for a in ids if asm[a]["rules"].get("R3", {}).get("state") == "interrupted"}
    watch = {a for a in ids if asm[a]["state"] == "watch" and asm[a].get("path") != "small_population"}; ua = {a for a in ids if asm[a]["state"] == "unassessed"}; stable = {a for a in ids if asm[a]["state"] == "stable"}
    ov = {"R1 only": len(r1 - r2 - r3), "R2 only": len(r2 - r1 - r3), "R3 only": len(r3 - r1 - r2), "R1 and R2": len((r1 & r2) - r3), "R1 and R3": len((r1 & r3) - r2), "R2 and R3": len((r2 & r3) - r1), "R1, R2 and R3": len(r1 & r2 & r3)}
    # warehouse colour comparison (latest status, and change over the last two weeks)
    cmp_ = {}
    for a in ids:
        c = colour(a); latest = c[-1] if c else None; worse = len(c) >= 2 and {"red": 0, "yellow": 1, "green": 2}.get(c[-1], 9) < {"red": 0, "yellow": 1, "green": 2}.get(c[-2], -1)
        k = "%s|%s" % (latest or "no colour", asm[a]["state"]); cmp_[k] = cmp_.get(k, 0) + 1
    green_dec = [a for a in ids if asm[a]["state"] == "decline" and (colour(a) or [None])[-1] == "green"]
    red_stable = [a for a in ids if asm[a]["state"] == "stable" and (colour(a) or [None])[-1] == "red"]
    # representative timelines
    def pick(S_, n=1): return sorted(S_, key=int)[:n]
    rep = []
    spd = {a for a in ids if asm[a].get("path") == "small_population" and asm[a]["state"] in ("decline", "investigate")}; spw = {a for a in ids if asm[a].get("path") == "small_population" and asm[a]["state"] == "watch"}; sps = {a for a in ids if asm[a].get("path") == "small_population" and asm[a]["state"] == "stable"}
    for label, S_ in (("Small population: participation loss (Recover or Investigate)", spd), ("Small population: one-week loss (Watch)", spw), ("Small population: no meaningful loss", sps), ("Re-evaluated case: 1293947 and 1685894", {"1293947", "1685894"} & set(ids)), ("Open decline in participation and activity", r1 & r2), ("Open decline, activity only", r2 - r1), ("Workflow interruption", r3), ("One-week fluctuation (Watch)", watch), ("Stable, valid baseline", stable), ("Unassessed: small population", {a for a in ua if sum(data()["act"][a]["total"]) > 0}), ("Unassessed: no activity in 12 weeks", {a for a in ua if sum(data()["act"][a]["total"]) == 0})):
        for a in pick(S_, 2):
            S = data()["act"][a]; rep.append({"label": label, "account_id": a, "touching": S["touching"], "watu15": S["watu15"], "total": S["total"], "warehouse_colour": colour(a), "purchased": purchased_series(a), "state": asm[a]["state"], "why": asm[a]["why"]})
    # recovery check on historical windows (all accounts with a past decline window)
    out = {"_meta": {"date": "2026-12-04", "mode": "shadow", "approved": False, "main_setting": {"threshold": TH_MAIN, "persistence_weeks": N_MAIN, "baseline": "median of the 4 completed weeks before the suspected decline"}, "weeks": D["weeks"], "source": D["meta"]["source"], "accounts": len(ids),
                    "comparison_floors": {"users": MIN_USERS, "actions": MIN_ACTIONS, "why": "a 30% change below one user or one WATU-equivalent is noise, so it is not comparable"}, "limits": ["12 completed weeks: a window needs 4 baseline weeks, so decline windows can start no earlier than week 5", "no outcome evidence: recovery is only whether later activity returned toward the baseline", "seat changes are read from licences purchased per week; assigned-seat history is not in this scan", "no incident feed: R4 is never triggered"]},
           "grid": grid, "assessment": {a: {k: v for k, v in asm[a].items() if k != "series"} for a in ids}, "main_counts": {"decline": len([a for a in ids if asm[a]["state"] == "decline"]), "investigate": len([a for a in ids if asm[a]["state"] == "investigate"]), "watch": len(watch), "unassessed": len(ua), "stable": len(stable)}, "small_population": {"principle": "small accounts are not excluded; absolute and relative user loss, previous continuity, seat change, workflow interruption and data completeness are weighed (experimental, shadow only)", "assessed_by_path": len([a for a in ids if asm[a].get("path") == "small_population"]), "by_state": {k: len([a for a in ids if asm[a].get("path") == "small_population" and asm[a]["state"] == k]) for k in ("decline", "investigate", "watch", "stable")}, "still_unassessed_small": len([a for a in ids if asm[a]["state"] == "unassessed" and "small_population" in asm[a]]), "accounts": {a: {"state": asm[a]["state"], "why": asm[a]["why"], "evidence": (asm[a].get("small_population") or {}).get("evidence")} for a in ids if asm[a].get("path") == "small_population" or a in ("1293947", "1685894")}},
           "rule_overlap": ov, "rule_counts": {"R1": len(r1), "R2": len(r2), "R3": len(r3), "R4": 0}, "warehouse_colour_vs_rules": cmp_, "green_but_declining": green_dec, "red_but_stable": red_stable, "timelines": rep}
    json.dump(out, open(os.path.join(LAT, "strategy_backtest.json"), "w"), indent=1, ensure_ascii=False)
    return out

if __name__ == "__main__":
    o = run(); print(json.dumps({"main_counts": o["main_counts"], "rule_counts": o["rule_counts"], "overlap": o["rule_overlap"], "colour_vs_rules": o["warehouse_colour_vs_rules"]}))
    for k, v in o["grid"].items(): print(k, {x: v[x] for x in ("accounts_triggered_any_time", "accounts_open_now", "accounts_with_a_valid_comparison", "after_recovered", "after_continued_decline")})
