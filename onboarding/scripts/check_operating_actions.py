#!/usr/bin/env python3
"""Checks for scripts/operating_actions_update.py on temporary copies. SYNTHETIC lists only: no business-approved list exists. Real catalog is never changed."""
import json, os, subprocess, sys, tempfile, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = os.path.join(ROOT, "scripts", "operating_actions_update.py"); R = []
def c(n, name, ok, note=""): R.append((n, name, "SYNTHETIC", "Pass" if ok else "Fail", note))
d = tempfile.mkdtemp(); cat = json.load(open(os.path.join(ROOT, "programs", "operating_actions.json"))); shutil.copy(os.path.join(ROOT, "programs", "operating_actions.json"), d + "/cat.json")
def run(mode, inc):
    json.dump(inc, open(d + "/inc.json", "w")) if inc is not None else (os.path.exists(d + "/inc.json") and os.remove(d + "/inc.json"))
    e = dict(os.environ, OA_INC=d + "/inc.json", OA_CAT=d + "/cat.json", OA_OUT=d + "/out.json")
    p = subprocess.run([sys.executable, S, mode], capture_output=True, text=True, env=e); return p.returncode, (json.load(open(d + "/out.json")) if os.path.exists(d + "/out.json") else None), p.stdout + p.stderr
by = {}
for a in cat["actions"]: by.setdefault(a["activity"], []).append(a["action_name"])
good = {"list_version": "9.9.9", "supplied_by": "test", "received_date": "2026-12-04", "source": "synthetic", "activities": [{"activity": k, "actions": v} for k, v in by.items()]}
rc, o, _ = run("check", None); c(1, "no business list: reported as a production dependency, shadow continues", o["status"] == "business list missing: shadow" and any(f["severity"] == "dependency" for f in o["findings"]))
rc, o, _ = run("check", good); c(2, "a list that matches the warehouse mappings is consistent", o["status"] == "consistent", o["status"])
bad = json.loads(json.dumps(good)); bad["activities"][0]["actions"].append("invented_action"); bad["activities"].pop()
rc, o, _ = run("check", bad); c(3, "an unmapped business action and a missing mapped activity are conflicts", o["status"] == "conflicts" and sum(1 for f in o["findings"] if f["severity"] == "conflict") >= 2)
before = open(d + "/cat.json").read(); rc, o, out = run("apply", bad); c(4, "apply refuses on conflicts and changes nothing", rc != 0 and open(d + "/cat.json").read() == before)
rc, o, out = run("apply", good); n = json.load(open(d + "/cat.json"))
c(5, "apply versions the mapping, writes history, and has no customer effect", rc == 0 and n["version"] == "9.9.9" and n["history"][-1]["effects"] == {"email": False, "journey_reset": False, "customer_progress": False, "operating_calculation_changed": False} and n["actions"] == cat["actions"])
real = json.load(open(os.path.join(ROOT, "programs", "operating_actions.json"))); c(6, "the real catalog was not touched by these checks", real["version"] == cat["version"] == "1.0.0")
shutil.rmtree(d); k = {x: sum(1 for r in R if r[3] == x) for x in ("Pass", "Fail")}; print(k)
for r in R:
    if r[3] == "Fail": print("FAIL", r)
sys.exit(1 if k["Fail"] else 0)
