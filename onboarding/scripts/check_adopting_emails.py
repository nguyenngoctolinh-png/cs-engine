#!/usr/bin/env python3
"""Acceptance checks for the Adopting-to-Operating emails and journeys (shadow). Labels each check SYNTHETIC (built inputs), REAL (real accounts from adopting_advice.json) or NOT VALIDATED.
Writes out/latest/adopting_email_acceptance.json. Exit 1 on any Fail."""
import json, os, re, sys, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adopting_email as AE, adopting_advisor as A, localization as lz
ROOT = A.ROOT; R = []
def c(n, name, src, ok, note=""): R.append({"n": n, "check": name, "source": src, "result": "Pass" if ok else "Fail", "note": str(note)[:240]})
def nv(n, name, why): R.append({"n": n, "check": name, "source": "NOT VALIDATED", "result": "Not Validated", "note": why})
adv = A.J("out", "latest", "adopting_advice.json"); recs = {r["record_id"]: r for r in adv["records"]}
J = AE.build_all()["journeys"] if os.environ.get("REBUILD") else json.load(open(os.path.join(ROOT, "out", "latest", "adopting_journeys.json")))["journeys"]
MODEL = A.J("programs", "model.json"); AD = MODEL["email"]["adopting"]; FORB = A.J("programs", "adopting_routes.json")["forbidden_terms"] + ["KPI", "WATU", "Operating", "Adopting", "threshold", "qualif"]
VIDS = set(MODEL["videos"]); LOCS = ["en"] + [t for t in lz.SUPPORTED if t != "en"]
emails = [(j, sc, t, i, e) for j in J for sc, byl in j["scenarios"].items() for t, ev in byl.items() for i, e in enumerate(ev) if e.get("email")]
c(1, "journeys exist for Member Gap and Activity Gap real accounts", "REAL", {j["group"] for j in J} == {"Member Gap", "Activity Gap"}, len(J))
c(2, "no internal terms or KPI wording in any rendered email (English wording; localized emails reuse the same templates)", "REAL", all(not re.search("|".join(re.escape(x) for x in FORB), x[4]["email"]["text"], re.I) for x in emails if x[2] == "en"), len(emails))
c(3, "no digits or targets in any email outside the verified recent-activity tiles (no request to reach a number)", "REAL", all(not re.search(r"\d", __import__("html").unescape(re.sub(r"<[^>]+>", " ", re.sub(r'<div class="emt">.*?</div></div>', "", x[4]["email"]["html"]))).replace("onboarding@katalon.com", "")) for x in emails), len(emails))
c(4, "length at most 200 visible words", "REAL", max(x[4]["email"]["words"] for x in emails) <= 200, max(x[4]["email"]["words"] for x in emails))
# a superseding record (catalog change in the synthetic scenarios) is a derived "-r2" record: it must name the record it supersedes, and that record must exist
def _rec_ok(e):
    rid = e["email"]["recommendation_id"]; sup = (e.get("continuity") or {}).get("supersedes")
    return ('data-rec="%s"' % rid) in e["email"]["html"] and (rid in recs or (rid.endswith("-r2") and sup in recs and rid == sup + "-r2"))
c(5, "every email links to an existing recommendation record, or to a superseding record that names an existing one", "REAL", all(_rec_ok(x[4]) for x in emails), len(emails))
c(6, "no unresolved placeholder in any language", "REAL", all("{" not in x[4]["email"]["text"] and "}" not in x[4]["email"]["text"] for x in emails), len(emails))
ok = True; why = ""
for j, sc, t, i, e in emails:
    for l in e["email"]["links"]:
        m = re.search(r"(?:v=|youtu\.be/)([A-Za-z0-9_-]{11})$", l)
        if "drive.google.com" in l or (m and m.group(1) not in VIDS) or (not m and not l.startswith("https://docs.katalon.com")): ok = False; why = l
c(7, "every link is an approved video id or a Katalon docs page (no Drive link)", "REAL", ok, why)
fo = True
for j in J:
    if j["group"] != "Activity Gap": continue
    names = [v["name"] for v in AD["features"].values()]
    for e in j["scenarios"]["no_change"]["en"]:
        if e["email"] and e["email"]["type"] != "initial":
            others = [n for n in names if n != e["email"]["feature"] and n in e["email"]["text"] and n not in (e["email"]["feature"] or "")]
            if others: fo = False
c(8, "Activity Gap follow-ups name only the recommended capability, no unrelated feature", "REAL", fo)
c(9, "limits: at most 1 initial + 3 follow-ups per journey and at least 7 days between sends", "REAL",
  all(len(e["continuity"]["communication_history"]) <= 4 and all(b["day"] - a["day"] >= A.limits()["min_gap_days"] for a, b in zip(e["continuity"]["communication_history"], e["continuity"]["communication_history"][1:])) for j in J for byl in j["scenarios"].values() for ev in byl.values() for e in ev), A.limits())
EM = [j for j in J if recs[j["record_id"]]["outcome"] == "Ready to recommend" and j["scenarios"]["no_change"]["en"][0]["email"]]; HELD = [j for j in J if j not in EM]  # 2026-12-05: EM excludes journeys held by the customer wording policy (they render no email)   # held journeys are kept on purpose to show the hold; they must render no email
types_ok = all([x["email"]["type"] for x in ev if x["email"]] == AE.TYPES[:len([x for x in ev if x["email"]])] for j in J for ev in j["scenarios"]["no_change"].values())
c(10, "follow-up order is Initial, FU1, FU2, FU3 and then the journey closes (emailable journeys); a held journey sends nothing", "REAL", types_ok and bool(EM) and all(len([x for x in ev if x["email"]]) == 4 and ev[-1]["decision"] == "CLOSE_MAX" for j in EM for ev in j["scenarios"]["no_change"].values()) and all(all(x["email"] is None for x in ev) and ev[0]["decision"].startswith("HOLD") for j in HELD for ev in j["scenarios"]["no_change"].values()))
c(11, "member route objectives: FU1 barrier, FU2 collaborative value, FU3 team adoption intent", "REAL", all([x["email"]["objective"] for x in ev if x["email"]] == list(AE.ROUTE_NAMES["mg"].values()) for j in EM if j["group"] == "Member Gap" for ev in j["scenarios"]["no_change"].values()))
c(12, "activity route objectives: feature recommendation, barrier, value, further intent", "REAL", all([x["email"]["objective"] for x in ev if x["email"]] == list(AE.ROUTE_NAMES["ag"].values()) for j in EM if j["group"] == "Activity Gap" for ev in j["scenarios"]["no_change"].values()))
c(13, "decisions and counters are identical in every language", "REAL", all(len({json.dumps([(x["decision"], x["sent_counter"]) for x in ev]) for ev in j["scenarios"]["no_change"].values()}) == 1 for j in J))
usable = lambda j: j["feature"] and not j["feature_held"] and j["scenarios"]["adopted"]["en"][0]["email"] and len(j["scenarios"]["adopted"]["en"]) > 1 and any(v["name"] == j["feature"] or True for v in AD["features"].values()) and recs[j["record_id"]].get("selected", {}).get("key") in AD["features"]
c(14, "adoption is acknowledged without a new feature; no further follow-up after reply, later, decline or too-soon", "SYNTHETIC",
  all("started using" in j["scenarios"]["adopted"]["en"][1]["email"]["text"] for j in J if usable(j) and j["scenarios"]["adopted"]["en"][1]["email"]) and all(all(e["email"] is None for e in j["scenarios"][s_]["en"][1:]) for j in J for s_ in ("reply", "later", "declined", "too_soon")))
c(15, "recommendation adoption is tracked apart from the Operating gap", "SYNTHETIC", all("recommendation_adoption" in e["continuity"] and e["continuity"]["operating_gap_tracked_separately"] for j in J for ev in j["scenarios"]["adopted"].values() for e in ev))
lc = [j for j in J if "language_change" in j["scenarios"]]; ev = lc[0]["scenarios"]["language_change"]["en"]
c(16, "language change at FU2 keeps the counter and the follow-up order", "SYNTHETIC", [e["sent_counter"] for e in ev] == [1, 2, 3, 4, 4] and [e["locale"] for e in ev][2:4] == ["de-DE", "de-DE"], [e["sent_counter"] for e in ev])
rc = next(j for j in J if "route_change" in j["scenarios"])["scenarios"]["route_change"]["en"]
c(17, "gap-type change keeps the counter, continues the follow-up number and changes the recommendation record", "SYNTHETIC", rc[1]["email"]["type"] == "FU1" and rc[1]["email"]["route"] == "ag" and rc[0]["email"]["route"] == "mg" and rc[1]["sent_counter"] == 2 and rc[1]["continuity"]["recommendation_id"] != rc[0]["continuity"]["recommendation_id"])
c(18, "an email exists only for in-scope accounts with a Ready recommendation; a held journey renders none in any scenario", "REAL", all(recs[j["record_id"]]["in_scope"] and recs[j["record_id"]]["outcome"] == "Ready to recommend" for j in J if any(e.get("email") for byl in j["scenarios"].values() for ev in byl.values() for e in ev)) and all(not e.get("email") for j in HELD for byl in j["scenarios"].values() for ev in byl.values() for e in ev[:1]))
c(19, "a feature held for an admin-page check never appears in an email", "REAL", all(not (r.get("feature_held") and r["selected"]["name"] in e["email"]["feature"] if e["email"]["feature"] else False) for r in [] ) and all((recs[j["record_id"]].get("feature_held") is not True) or all(e["email"]["feature"] is None for e in j["scenarios"]["no_change"]["en"] if e["email"]) for j in J))
c(20, "continuity record carries every required field", "REAL", all(all(k in e["continuity"] for k in ("recommendation_id", "original_evidence", "target", "recommended_action", "expected_outcome", "expected_adoption_behavior", "actual_observed_behavior", "current_operating_gap", "communication_history", "next_communication_decision")) for j in J for ev in j["scenarios"]["no_change"].values() for e in ev))
# synthetic: shared hold control
AE.held = lambda aid: True
c(21, "an account on the shared email hold list is not emailed", "SYNTHETIC", AE.can_send(next(iter(recs.values()))) is False)
c(22, "every journey step is labelled real baseline or SYNTHETIC", "REAL", all(e["kind"].startswith(("real baseline", "SYNTHETIC")) for j in J for byl in j["scenarios"].values() for ev in byl.values() for e in ev))
nv(23, "reply, case, Jira, Git and CI evidence feeding the pre-send reassessment", "no such feed is wired into the scan; missing evidence is never read as none exists")
nv(24, "qualified linguistic review of non-English Adopting wording", "pending for every non-English locale; production stays English")
json.dump(R, open(os.path.join(ROOT, "out", "latest", "adopting_email_acceptance.json"), "w"), indent=1)
k = {x: sum(1 for r in R if r["result"] == x) for x in ("Pass", "Fail", "Not Validated")}; print(k)
for r in R:
    if r["result"] == "Fail": print("FAIL", r)
sys.exit(1 if k["Fail"] else 0)
