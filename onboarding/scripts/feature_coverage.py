#!/usr/bin/env python3
"""Feature knowledge coverage report for all catalog rows (Linh, 4 Dec 2026). Reads adopting/feature_catalog.json, feature_knowledge.json and out/latest/adopting_advice.json.
Writes out/latest/feature_coverage.json and feature_coverage.md. No feature is forced to become a candidate: class decides."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); J = lambda *a: json.load(open(os.path.join(ROOT, *a)))
fc, kn, adv = J("adopting", "feature_catalog.json"), J("adopting", "feature_knowledge.json"), J("out", "latest", "adopting_advice.json")
CL = kn["_meta"]["classes"]; PN = {"ta": "True Automation", "tm": "True Manual", "st": "Katalon Studio", "tc": "TestCloud"}
cat = {p + "|" + r["name"]: r for p in PN for r in fc[p]}
seen, sel, ready = {}, {}, {}
for r in adv["records"]:
    if not r.get("in_scope"): continue
    for c in r.get("candidates", []):
        if c["eligible"]: seen[c["key"]] = seen.get(c["key"], 0) + 1
    s = r.get("selected")
    if s: sel[s["key"]] = sel.get(s["key"], 0) + 1
rows = []
for k, v in kn["features"].items():
    c = cat[k]; p = k.split("|")[0]
    rel = {"Yes": "counted toward Operating", "No": "not counted", "Unknown": "counted effect unknown"}.get(c.get("counted_for_operating"), "counted effect unknown")
    rows.append({"key": k, "product": PN[p], "name": c["name"], "level": c["level"], "class": v["class"], "reason": v.get("class_reason", ""), "problem": v["problem"], "workflows": v["workflows"], "needs": v["additional_needs"],
                 "roles": v.get("roles", []), "entitlement": v.get("entitlement", []), "prerequisites": v.get("requires", []), "evidence": v.get("adoption_evidence", ""), "do_not_recommend": v.get("do_not_recommend_when", []),
                 "operating_relation": rel, "candidate": v["class"] in kn["_meta"]["candidate_classes"], "eligible_for_accounts": seen.get(k, 0), "selected_for_accounts": sel.get(k, 0)})
by = {}
for r in rows: by.setdefault(r["product"], {x: 0 for x in CL})[r["class"]] += 1
elig = {}
for r in rows:
    if r["candidate"]: elig.setdefault(r["product"], {"candidate": 0, "eligible_for_at_least_one_account": 0, "selected_for_at_least_one_account": 0})
for r in rows:
    if r["candidate"]:
        e = elig[r["product"]]; e["candidate"] += 1; e["eligible_for_at_least_one_account"] += r["eligible_for_accounts"] > 0; e["selected_for_at_least_one_account"] += r["selected_for_accounts"] > 0
out = {"total": len(rows), "by_product_and_class": by, "candidate_reach": elig, "rows": rows}
json.dump(out, open(os.path.join(ROOT, "out", "latest", "feature_coverage.json"), "w"), indent=1)
L = ["# Feature knowledge coverage (shadow, 4 Dec 2026)", "", f"{len(rows)} catalog rows. Class decides whether a feature can be a candidate; no row is forced into the list.", "", "## By product and class", "", "| Product | " + " | ".join(CL) + " | Total |", "|---|" + "---|" * (len(CL) + 1)]
for p, d in by.items(): L.append(f"| {p} | " + " | ".join(str(d[c]) for c in CL) + f" | {sum(d.values())} |")
L += ["", "## Recommendation eligibility (candidate classes only)", "", "| Product | Candidate rows | Eligible for at least one in-scope account | Selected for at least one account |", "|---|---|---|---|"]
for p, d in elig.items(): L.append(f"| {p} | {d['candidate']} | {d['eligible_for_at_least_one_account']} | {d['selected_for_at_least_one_account']} |")
L += ["", "## Every feature", "", "| Product | Feature | Class | Problem | Operating | Eligible accts | Selected accts |", "|---|---|---|---|---|---|---|"]
for r in rows: L.append(f"| {r['product']} | {r['name'][:60]} | {r['class']} | {r['problem']} | {r['operating_relation']} | {r['eligible_for_accounts']} | {r['selected_for_accounts']} |")
open(os.path.join(ROOT, "out", "latest", "feature_coverage.md"), "w").write("\n".join(L) + "\n")
print(json.dumps({"by_product_and_class": by, "candidate_reach": elig}, indent=1))
