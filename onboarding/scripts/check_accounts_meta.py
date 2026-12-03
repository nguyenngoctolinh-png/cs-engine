#!/usr/bin/env python3
"""accounts.json _meta agrees with the data (Linh, 3 Dec 2026): count, program counts, licence_mismatch count equal a recount, and the program_rule text names
rule (e) and the overrides (it was left stale after rule (e) was added). Exit 1 on any difference. Run from the repo root: python3 onboarding/scripts/check_accounts_meta.py"""
import collections, json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
a = json.load(open(os.path.join(R, "data", "accounts.json"))); m = a["_meta"]; A = {k: v for k, v in a.items() if k != "_meta"}
bad = []
if m.get("count") != len(A): bad.append("_meta.count %s != %d accounts" % (m.get("count"), len(A)))
pc = collections.Counter(v.get("program") for v in A.values())
for k in ("program_counts_2026-12-03",):
    if k in m and {x: pc.get(x, 0) for x in m[k]} != m[k]: bad.append("%s %s != recount %s" % (k, m[k], dict(pc)))
lm = sum(1 for v in A.values() if v.get("licence_mismatch"))
if m.get("licence_mismatch_count") != lm: bad.append("_meta.licence_mismatch_count %s != %d" % (m.get("licence_mismatch_count"), lm))
rule = str(m.get("program_rule", ""))
for w in ("(e)", "override"):
    if w not in rule: bad.append("_meta.program_rule does not mention %r (stale rule text)" % w)
print("accounts _meta: %s" % ("; ".join(bad) if bad else "ok (count, program counts, licence_mismatch and the rule text agree with the data)"))
sys.exit(1 if bad else 0)
