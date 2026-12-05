#!/usr/bin/env python3
"""Weekly catalog diff for the three independently versioned artifacts (Playbook sections 1 and 10). SHADOW: run on demand, no recurring job, no scheduler.
A change reassesses affected journeys on the new versions; it never resets counters, never counts as customer behaviour and never triggers an email by itself.
The first run records the baseline. Later runs compare against it and write out/latest/strategy_catalog_diff.json. Pass --accept to move the baseline forward."""
import hashlib, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "out", "operational", "strategy_catalog_baseline.json"); OUT = os.path.join(ROOT, "out", "latest", "strategy_catalog_diff.json")
J = lambda *p: json.load(open(os.path.join(ROOT, *p)))
h = lambda o: hashlib.sha256(json.dumps(o, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
def snapshot():
    cat, kn = J("adopting", "feature_catalog.json"), J("adopting", "feature_knowledge.json")["features"]
    pf = {p + "|" + r["name"]: h([r, kn.get(p + "|" + r["name"])]) for p in ("ta", "tm", "st", "tc") for r in cat[p]}
    oa = J("programs", "operating_actions.json"); oac = {a.get("action_id", str(i)): h(a) for i, a in enumerate(oa["actions"])}
    sl = J("programs", "strategy_library.json")["strategies"]; slc = {"%s.%s" % (k, st): h(v) for k, s in sl.items() for st, v in s["steps"].items()}
    slc.update({"bundle." + k: h(v) for k, v in J("programs", "bundle_library.json")["bundles"].items()}); slc.update({"capability." + k: h(v) for k, v in J("programs", "capability_map.json")["capabilities"].items()})
    return {"product_feature_catalog": {"version": "scan " + str(cat.get("_meta", {}).get("last_scan", "")), "entries": pf}, "operating_action_catalog": {"version": oa["version"], "entries": oac},
            "strategy_library": {"version": J("programs", "strategy_library.json")["_meta"]["version"] if "_meta" in J("programs", "strategy_library.json") else "1.0.0", "entries": slc}}
def diff(old, new):
    out = {}
    for a in new:
        o, n = (old.get(a) or {}).get("entries", {}), new[a]["entries"]
        out[a] = {"version_before": (old.get(a) or {}).get("version"), "version_after": new[a]["version"], "added": sorted(set(n) - set(o)), "removed": sorted(set(o) - set(n)), "changed": sorted(k for k in set(n) & set(o) if n[k] != o[k])}
    return out
def main():
    new = snapshot(); accept = "--accept" in sys.argv
    if not os.path.exists(BASE):
        json.dump(new, open(BASE, "w")); res = {"baseline": "recorded", "entries": {k: len(v["entries"]) for k, v in new.items()}, "diff": None}
    else:
        old = json.load(open(BASE)); d = diff(old, new); changed = any(x["added"] or x["removed"] or x["changed"] or x["version_before"] != x["version_after"] for x in d.values())
        res = {"baseline": "compared", "changed": changed, "diff": d}
        if accept: json.dump(new, open(BASE, "w")); res["baseline_moved"] = True
    res["policy"] = "Shadow. A diff reassesses affected journeys on the new versions. It never resets counters or deadlines, never counts as customer behaviour and never sends an email."
    json.dump(res, open(OUT, "w"), indent=1); print(json.dumps({k: v for k, v in res.items() if k != "policy"})[:400]); return 0
if __name__ == "__main__": sys.exit(main())
