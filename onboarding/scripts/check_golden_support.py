#!/usr/bin/env python3
"""Support golden cases (tests/golden_support/*.json, Linh 3 Dec 2026): hand-written expectations against out/latest/support_issues.json.
Exit 1 on any difference. Run from the repo root: python3 onboarding/scripts/check_golden_support.py"""
import glob, json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
acc = json.load(open(os.path.join(R, "out", "latest", "support_issues.json")))["accounts"]
fails = []; files = sorted(glob.glob(os.path.join(R, "tests", "golden_support", "*.json")))
for f in files:
    g = json.load(open(f)); i = g["id"]; e = g["expect"]; v = acc.get(i); w = []
    if v is None: fails.append((i, ["account not in support_issues.json"])); continue
    if v["groups"] != e["groups"]: w.append("groups %s != %s" % (v["groups"], e["groups"]))
    if v["oldest_age_days"] != e["oldest_age_days"]: w.append("oldest age %s != %s" % (v["oldest_age_days"], e["oldest_age_days"]))
    for k in ("topic", "may_block_issue"):
        if v.get(k) != e[k]: w.append("%s %s != %s" % (k, v.get(k), e[k]))
    if v.get("stale_review") != e["stale_review"]: w.append("stale_review differs")
    got = sorted((c["status"], c["group"], c["age_days"], c["may_block"]) for c in v["cases"]); exp = sorted((c["status"], c["group"], c["age_days"], c["may_block"]) for c in e["cases"])
    if got != exp: w.append("cases %s != %s" % (got, exp))
    if w: fails.append((i, w))
print("support golden: %d cases, %d failed" % (len(files), len(fails)))
for i, w in fails: print(" ", i, w, file=sys.stderr)
sys.exit(1 if fails else 0)
