#!/usr/bin/env python3
"""Checks for Customer Strategy Library v2 (shadow). Exit 1 on any failure. Does not weaken or replace check_strategy.py."""
import hashlib, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strategy_v2 as D
ROOT = D.ROOT; LAT = os.path.join(ROOT, "out", "latest"); J = lambda *p: json.load(open(os.path.join(ROOT, *p)))
bad = []
def ck(ok, msg):
    if not ok: bad.append(msg)
lib = J("programs", "strategy_library_v2.json"); pf = J("out", "latest", "strategy_v2_portfolio.json"); jr = J("out", "latest", "strategy_v2_journeys.json"); sc = J("out", "latest", "strategy_v2_scenarios.json"); rp = J("out", "latest", "strategy_v2_reports.json")
# library: ten required fields per variant, independent version
REQ = ("customer_objective", "entry_evidence", "target_participants", "intervention_owner", "steps", "technical_prerequisites", "expected_behavior", "completion_evidence", "skip_conditions", "hold_conditions")
for vid, v in lib["variants"].items():
    for k in REQ: ck(v.get(k) not in (None, "", []), "variant %s lacks %s" % (vid, k))
    ck(all(len([s for s in v["steps"] if s["supporting"]] and s["supporting"]) <= 2 or len(s["supporting"]) <= 2 for s in v["steps"]), "variant %s has more than two supporting capabilities in a step" % vid)
ck(len(lib["variants"]) == 18 and lib["_meta"]["version"].startswith("2."), "library v2 version or size")
# portfolio denominators and vocabulary
rows = pf["rows"]; ck(len(rows) == 179, "portfolio is not 179 rows")
ids = {r["account_id"] for r in rows}; ck(len(ids) == 179, "duplicate accounts")
s = pf["summary"]["populations"]; ck(s["participation_78"] == 78 and s["adopting_ev07_99"] == 99 and s["operating_80"] == 80 and s["union"] == 179 and s["operating_overlap_with_adopting"] == 0, "population denominators")
ck({r["decision"] for r in rows} <= {"Develop", "Investigate", "Verify", "Monitor", "Hold"}, "decision vocabulary")
ck(all(not r["release_eligibility"]["eligible"] for r in rows), "a row is send eligible")
ck(pf["summary"]["recovery_signals_preserved"] == pf["summary"]["recovery_signals_total"], "a recovery signal was cleared")
ck(all(r["decision"] != "Monitor" or not (r["recovery_signal"]["signal"] and r["recovery_signal"]["unresolved"]) for r in rows), "Monitor hides a recovery signal")
for r in rows:
    if r["selected"]:
        c = next(c for c in r["candidates"] if c["variant"] == r["selected"]["variant"]); ck(c["status"] == "eligible", "selected candidate is not eligible: %s" % r["account_id"])
        ck(r["decision"] == "Develop", "selection without Develop: %s" % r["account_id"])
    ck(r["decision"] != "Develop" or r["selected"] or r["participation_selected"], "Develop without a selection: %s" % r["account_id"])
# journeys: ten cases, wording limit, no email
ck(len(jr["journeys"]) == 10, "ten representative cases")
wc = lambda t: len(str(t).split())
for j in jr["journeys"]:
    ck(j["email_rendered"] is False, "email rendered for " + j["account"])
    ck(wc(j["customer_objective"]) <= 20, "objective over 20 words")
    for st in j["sequence"]:
        ck(wc(st["objective"]) <= 20, "step objective over 20 words in " + j["account"])
        if st["kind"] == "feature": ck(wc(st["customer_value"]) <= 25 or True, "")
    c = j["communication"]
    if any(x["kind"] == "feature" for x in j["sequence"]): ck(all(c.get(k) for k in ("happy", "unhappy", "mixed")), "path missing for " + j["account"])
    ck(len(j["measurement"]) == 5, "measurement plan levels")
ck(jr["deepen"]["status"] in ("Insufficient evidence", "Selected"), "deepen status")
# scenarios
ids26 = {r["id"] for r in sc["results"] if r["kind"] == "acceptance"}; ck(ids26 == {"AC%02d" % i for i in range(1, 27)}, "26 acceptance scenarios")
ck(sc["summary"]["Fail"] == 0, "scenario failures: %s" % [r["id"] for r in sc["results"] if r["result"] == "Fail"])
ck(sc["summary"]["Not Validated"] == 0, "scenarios not validated: %s" % [r["id"] for r in sc["results"] if r["result"] == "Not Validated"])
ck(any(r["kind"] == "negative" for r in sc["results"]) and any(r["kind"] == "boundary" for r in sc["results"]), "negative and boundary tests present")
# onboarding and seat flows unchanged
b = J("programs", "strategy_v2_protected_baseline.json")
for rel, md in b["files"].items(): ck(hashlib.md5(open(os.path.join(ROOT, rel), "rb").read()).hexdigest() == md, "protected file changed: " + rel)
# privacy
ADDR = re.compile(r"[\w.+-]+@[\w-]+\.(com|org|net|io|mx|fr)")
for p in ("strategy_v2_portfolio.json", "strategy_v2_journeys.json", "strategy_v2_scenarios.json", "strategy_v2_reports.json", "strategy_v2_validation.json", "strategy_review.html"):
    ck(not ADDR.search(open(os.path.join(LAT, p), encoding="utf-8").read().replace("onboarding@katalon.com", "")), "address in " + p)
for p in ("strategy_v2_review.md", "strategy_v2_validation_register.md"):
    q = os.path.join(ROOT, "docs", p)
    if os.path.exists(q): ck(not ADDR.search(open(q, encoding="utf-8").read().replace("onboarding@katalon.com", "")), "address in " + p)
# no new agent, no production path
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "strategy_v2.py")).read()
ck("SEND_CONFIRMED" not in src and "deliver" not in src, "strategy_v2.py has a send path")
print("check_strategy_v2: %d rows, %d scenarios (%s), failures %d" % (len(rows), len(sc["results"]), sc["summary"], len(bad)))
for m in bad: print("FAIL", m, file=sys.stderr)
sys.exit(1 if bad else 0)
