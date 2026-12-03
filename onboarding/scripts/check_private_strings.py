#!/usr/bin/env python3
"""Private strings check (Linh, 3 Dec 2026): no real customer workspace label or project id in any file that git would pick up (not ignored).
Reads the private strings from onboarding/data/link_verified_example.json (git-ignored). Missing file: skipped. Exit 1 when a tracked or unignored file holds one.
Run from the repo root: python3 onboarding/scripts/check_private_strings.py"""
import json, os, re, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.dirname(R)
f = os.path.join(R, "data", "link_verified_example.json")
if not os.path.exists(f): print("private strings: skipped (no link_verified_example.json)"); sys.exit(0)
u = json.load(open(f)).get("verified_example", "")
m = re.match(r"https://([^./]+)\.katalon\.io/project/(\d+)/", u or "")
if not m: print("private strings: skipped (example has no workspace)"); sys.exit(0)
terms = [m.group(1), m.group(2)]
files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True).stdout.split("\n")
hits = []
for p in files:
    fp = os.path.join(ROOT, p)
    if not p or not os.path.isfile(fp) or os.path.getsize(fp) > 20_000_000: continue
    try: s = open(fp, errors="ignore").read()
    except Exception: continue
    if any(t in s for t in terms): hits.append(p)
print("private strings: %d unignored file(s) hold the private workspace label or project id" % len(hits))
for p in hits[:10]: print("  ", p, file=sys.stderr)
sys.exit(1 if hits else 0)
