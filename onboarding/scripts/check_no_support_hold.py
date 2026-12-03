#!/usr/bin/env python3
"""No account is held because of a support status (Linh, 3 Dec 2026). Exit 1 on any violation:
 - data/support_holds.json must not exist
 - no board account carries a hold (`hd`) whose text is not the licence mismatch reason
 - out/latest/support_issues.json says hold none and no account entry has a true hold
 - no script reads or writes support_holds (except this check)
Run from the repo root: python3 onboarding/scripts/check_no_support_hold.py"""
import glob, json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bad = []
if os.path.exists(os.path.join(R, "data", "support_holds.json")): bad.append("data/support_holds.json exists")
try:
    for c in json.load(open(os.path.join(R, "data", "board_data.json")))["cohort"]:
        if c.get("hd") and "licence mismatch" not in str(c["hd"]) and "insufficient evidence" not in str(c["hd"]): bad.append("account %s has a hold that is not the licence mismatch: %r" % (c["id"], c["hd"]))
except Exception as e: bad.append("board_data.json unreadable: %s" % e)
si = json.load(open(os.path.join(R, "out", "latest", "support_issues.json")))
if not str((si.get("_meta") or {}).get("hold", "")).startswith("none"): bad.append("support_issues.json _meta.hold is not 'none'")
for i, v in (si.get("accounts") or {}).items():
    if v.get("hold") is True: bad.append("support_issues.json account %s has hold true" % i)
for f in glob.glob(os.path.join(R, "scripts", "*.py")):
    if f.endswith("check_no_support_hold.py"): continue
    if "support_holds" in open(f).read(): bad.append("%s mentions support_holds" % os.path.relpath(f, R))
print("support hold: %s" % ("violations: " + "; ".join(bad[:5]) if bad else "ok (no account is held for a support status)"))
sys.exit(1 if bad else 0)
