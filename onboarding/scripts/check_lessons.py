#!/usr/bin/env python3
"""Lessons check (Linh, 3 Dec 2026): reads onboarding/lessons.md (Trap | Evidence | Do this) and reports, per row, the script check it names.
A row that names no script is reported as "prose only". A row that names a script that does not exist is a failure (exit 1).
Writes out/latest/lessons_check.json. Run from the repo root: python3 onboarding/scripts/check_lessons.py"""
import json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYN = {"page-health check": "check_email_previews.py", "page health check": "check_email_previews.py"}
rows, section = [], ""
for line in open(os.path.join(R, "lessons.md")):
    if line.startswith("## "): section = line[3:].strip(); continue
    if line.startswith("|") and not re.match(r"^\|\s*(Trap|-{3})", line):
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) >= 3: rows.append((section, c[0], c[1], c[2]))
have = {f for f in os.listdir(os.path.join(R, "scripts"))}
scripted, prose, broken = [], [], []
for sec, trap, ev, do in rows:
    txt = ev + " " + do
    names = set(re.findall(r"([\w\-]+\.py)\b", txt)) | {v for k, v in SYN.items() if k in txt.lower()}
    if not names: prose.append(trap); continue
    miss = sorted(n for n in names if n not in have)
    (broken if miss else scripted).append((trap, sorted(names), miss))
out = dict(rows=len(rows), with_script_check=len(scripted), prose_only=len(prose), broken_references=len(broken),
           prose_only_traps=prose, broken=[dict(trap=t, missing=m) for t, _, m in broken])
json.dump(out, open(os.path.join(R, "out", "latest", "lessons_check.json"), "w"), indent=1)
print("lessons: %d rows, %d name a script check, %d prose only, %d broken references" % (len(rows), len(scripted), len(prose), len(broken)))
for t in prose: print("  prose only:", t[:90])
for t, _, m in broken: print("  missing script %s for: %s" % (m, t[:70]), file=sys.stderr)
sys.exit(1 if broken else 0)
