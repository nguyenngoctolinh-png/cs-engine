#!/usr/bin/env python3
"""Weekly Operating Action management (Linh, 4 Dec 2026). Three concepts stay separate:
  1. Business-approved Operating Action List  -> programs/incoming/operating_action_list.json (supplied weekly by the business; NOT located 4 Dec 2026)
  2. Warehouse event/action mappings           -> programs/operating_actions.json (versioned; action_name values read from the warehouse column comment)
  3. Product Feature Catalog                   -> adopting/feature_catalog.json (counted_for_operating, counted_note)
Usage: operating_actions_update.py check            validate consistency, write out/latest/operating_actions_consistency.json (default)
       operating_actions_update.py apply            apply a validated incoming list as a new version of concept 2 (history entry only)
Never sends email, resets a journey, changes the Operating calculation or counts as customer progress. A catalog or action-definition change is not customer progress.
Incoming file shape: {"list_version","supplied_by","received_date","source","activities":[{"activity","actions":["action_name",...]}]}"""
import json, os, re, sys, datetime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
INC = os.environ.get("OA_INC") or P("programs", "incoming", "operating_action_list.json"); CAT = os.environ.get("OA_CAT") or P("programs", "operating_actions.json")
OUT = os.environ.get("OA_OUT") or P("out", "latest", "operating_actions_consistency.json")

def load(p): return json.load(open(p)) if os.path.exists(p) else None

def check():
    cat, inc, fc = load(CAT), load(INC), load(P("adopting", "feature_catalog.json"))
    names = {a["action_name"]: a for a in cat["actions"] if a["status"] == "active"}; acts = {a["activity"] for a in names.values()}
    res = {"date": datetime.date.today().isoformat(), "catalog_version": cat["version"], "mode": "shadow", "effects": {"email": False, "journey_reset": False, "customer_progress": False, "operating_calculation_changed": False}, "findings": []}
    F = lambda sev, concept, msg: res["findings"].append({"severity": sev, "concept": concept, "message": msg})
    # concept 1 vs 2
    if not inc:
        res["business_list"] = "not supplied"; F("dependency", "1 business list", "No business-approved weekly list is available. Searched repo, warehouse, Products Maturity sheet, Drive and Slack on 4 Dec 2026. Shadow continues on the warehouse mappings in programs/operating_actions.json.")
    else:
        bl = {x["activity"]: set(x["actions"]) for x in inc["activities"]}; res["business_list"] = {"version": inc["list_version"], "supplied_by": inc.get("supplied_by"), "received": inc.get("received_date"), "activities": len(bl)}
        for act, ac in bl.items():
            if act not in acts: F("conflict", "1 vs 2", f"Business activity '{act}' has no warehouse mapping")
            for n in ac:
                if n not in names: F("conflict", "1 vs 2", f"Business action '{n}' is not a mapped action_name")
        for n, a in names.items():
            if not any(n in ac for ac in bl.values()): F("conflict", "1 vs 2", f"Mapped action '{n}' ({a['activity']}) is absent from the business list")
    # concept 2 vs warehouse
    wh = None
    try:
        t = load(P("out", "latest", "counted_action_check.json")); wh = set(re.findall(r"[a-z]+_[a-z_]+", json.dumps(t["_meta"].get("column_comment", t["_meta"]))))
    except Exception: pass
    seen = set(a["action_name"] for a in cat["actions"])
    if wh is not None:
        miss = [n for n in seen if n not in wh]
        if miss: F("conflict", "2 vs warehouse", "Mapped action names not found in the last warehouse check: " + ", ".join(miss))
    res["activities_in_catalog"] = len(acts); res["actions_in_catalog"] = len(names)
    F("info", "1 vs 2", f"Warehouse maps {len(names)} action_names to {len(acts)} business activities (create and edit share one activity).")
    # concept 3
    cited = 0; uncited = []
    for p in ("ta", "tm", "st", "tc"):
        for r in fc[p]:
            if r.get("counted_for_operating") == "Yes":
                if any(n in (r.get("counted_note") or "") for n in names): cited += 1
                else: uncited.append(p + "|" + r["name"])
    res["catalog_counted_yes"] = cited + len(uncited); res["catalog_counted_yes_citing_an_action_name"] = cited
    if uncited: F("review", "2 vs 3", f"{len(uncited)} catalog rows say counted = Yes without naming a mapped action_name in the note: " + "; ".join(uncited[:6]) + (" ..." if len(uncited) > 6 else ""))
    res["status"] = "conflicts" if any(f["severity"] == "conflict" for f in res["findings"]) else ("business list missing: shadow" if not inc else "consistent")
    json.dump(res, open(OUT, "w"), indent=1)
    return res

def apply():
    cat, inc = load(CAT), load(INC); r = check()
    if not inc: sys.exit("No incoming list: nothing to apply.")
    if r["status"] == "conflicts": sys.exit("Conflicts: resolve first (see out/latest/operating_actions_consistency.json). Nothing changed.")
    old = json.loads(json.dumps(cat)); cat["history"].append({"version": inc["list_version"], "date": datetime.date.today().isoformat(), "change": "business list " + inc["list_version"] + " validated against warehouse mappings", "added": [], "removed": [], "changed": [], "effects": r["effects"]})
    cat["version"] = inc["list_version"]; cat["validation_status"] = "business_list_validated"; json.dump(cat, open(CAT, "w"), indent=1)
    print("applied", old["version"], "->", cat["version"], "(no email, no reset, no progress)")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "apply": apply()
    else: print(json.dumps(check(), indent=1))
