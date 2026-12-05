#!/usr/bin/env python3
"""Checks the corrective acceptance output (Linh, 4 Dec 2026): the counts, access-first not unconditional, the semantic validation finds nothing in the rendered emails, every 4-email journey is distinct per intervention,
readiness states are separate and never Send Eligible, no unsupported claim, chains present, history kept. A passing check is not by itself proof that an issue is resolved: the matrix lists how each row was verified."""
import os, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); a = json.load(open(os.path.join(ROOT, "out", "latest", "adopting_acceptance.json"))); bad = []
mb = a["member_gap"]; er = a["email_review"]
if mb["total"] != 91 or len(a["activity_gap"]) != 8: bad.append("population counts")
if a["entitlements"]["total"] != 34: bad.append("entitlement total %s" % a["entitlements"]["total"])
for k, v in a["accounts"].items():
    if v["readiness"]["send"]["state"] != "No": bad.append("send eligible " + k)
    if len(v["chain"]) != 7: bad.append("chain " + k)
    if "before_after" not in v: bad.append("before_after " + k)
if len(a["accounts"]) != 109: bad.append("109 accounts expected")
if er["after"]["counts"]: bad.append("semantic validation finds %s" % er["after"]["counts"])
if not er["before"]["counts"]: bad.append("before state shows no findings: the validator is not exercising anything")
if mb["after_access_first"] >= mb["before_access_first"] and mb["before_access_first"]: bad.append("access-first still unconditional")
if sum(v["after"] for v in mb["situations"].values()) != 91 or sum(v["before"] for v in mb["situations"].values()) != 91: bad.append("situation totals")
fd = er["fu_distinct"]
if fd["distinct_FU2_texts"] < len(fd["interventions_present"]) or fd["distinct_FU3_texts"] < len(fd["interventions_present"]): bad.append("follow-ups not intervention-specific")
if set(er["kind_variants"]) != {"license_assignment", "access", "approaching_qualification", "activation", "dormant_usage", "broaden_usage"}: bad.append("kind variants")
for k, v in er["kind_variants"].items():
    if "emails" not in v or len(v["emails"]) != 4 or v["findings"]: bad.append("variant " + k)
if not all(r["history_kept"] for r in a["continuity"]): bad.append("continuity history")
if len({r["scenario"] for r in a["continuity"]}) < 12: bad.append("scenario coverage")
if len(er["journey_review"]) != 10: bad.append("journey review count")
ag = {x["account_id"]: x for x in a["activity_gap"]}
if "Release" in ((ag["1290458"]["selected"] or {}).get("name") or "") and not (ag["1290458"].get("comparison") or {}).get("close_call"): bad.append("1290458 Deeper Use priority")
if not a["draft"] or a["draft"]["status_counts"].get("DRAFT") != 906: bad.append("draft investigation")
if len(a["matrix"]) < 20 or any(m["status"] == "Unresolved" for m in a["matrix"]): bad.append("matrix")
# closure (Linh, 4 Dec 2026)
adv = {r["account_id"]: r for r in json.load(open(os.path.join(ROOT, "out", "latest", "adopting_advice.json")))["records"]}
if (ag["1290458"]["selected"] or {}).get("name") != "Scheduling automated test runs" or (ag["1290458"].get("comparison") or {}).get("close_call") or not adv["1290458"].get("considered_not_retained"): bad.append("1290458 decision or its recorded alternative")
ro = a["roles"]
if ro["total"] != 38 or sum(ro["by_status"].values()) != 38 or ro["access_changes_recommended"] != 0 or ro["participation_eligible"] + ro["held_other_reason"] != 38: bad.append("role observations %s" % ro["by_status"])
for x in ro["rows"]:
    if not (x["warehouse"].get("snapshot") and x["portal"].get("fetched_at") and x["definitions"] and x["verification"] and x["impact"]): bad.append("role record incomplete " + x["account_id"])
cv = a["caveats"]
if cv["previous_total"] != 19 or len(cv["rows"]) != 19 or set(cv["kinds"]) != {"non_invalidating", "missing_evidence", "partial", "needs_verification"}: bad.append("caveat resolution")
for x in cv["rows"]:
    for c in x["caveats"]:
        if c["kind"] == "partial" and not ("remaining" in c and "contribution" in c): bad.append("partial caveat without remaining gap " + x["account_id"])
q = a["q5"]["counts"]
if q["member_gap_after_actionable"] + q["member_gap_held"] != 91 or q["activity_gap_actionable"] + q["activity_gap_held"] != 8: bad.append("q5 counts")
for k, v in a["accounts"].items():
    rd = v["readiness"]; r = adv[k]
    if rd["content"]["state"].startswith("Yes"):
        if rd["recommendation"]["state"] == "No": bad.append("content ready without a recommendation " + k)
        if r["gap_type"] == "MEMBER_GAP" and not (r["participation"].get("first_task") or {}).get("key"): bad.append("content ready without an action " + k)
    if rd["recommendation"]["state"] == "No" and rd["content"]["state"] != "No": bad.append("held recommendation with content " + k)
if "Send Eligible" not in a["criteria"] or any(v["readiness"]["send"]["state"] != "No" for v in a["accounts"].values()): bad.append("send eligible")
fr = a.get("final_review") or {}
if fr.get("emails") != 36 or fr.get("journeys") != 9: bad.append("final review scope")
if any(v != 36 for v in (fr.get("passed") or {}).values()): bad.append("final review checks not all passed: %s" % fr.get("passed"))
if fr.get("tiles_after") != 9 or fr.get("mechanical_after") != 0: bad.append("final review tiles or mechanical wording")
if fr.get("scsk_vs_momentum_fu2_identical_after") or fr.get("distinct_fu2_texts") != fr.get("distinct_actions"): bad.append("follow-ups are not tied to the recommended action")
if [x["account_id"] for x in fr.get("held") or []] != ["1016751"] or adv["1016751"]["outcome"] == "Ready to recommend": bad.append("held journey 1016751 not preserved")
if len(fr.get("examples") or []) != 4: bad.append("before and after examples")
fa = a.get("final_acceptance") or {}
if fa.get("fu2_states_outcome") != 9 or fa.get("fu2_repeats_action") != 0: bad.append("FU2 must state the outcome and not repeat the Initial action")
if any(x.get("roles_named") or x.get("individual_usage_shown") for x in fa.get("participation") or []) or not fa.get("participation"): bad.append("participation guidance names roles or individual usage")
if [x["name"] for x in (fa.get("release") or {}).get("statuses") or []] != ["Recommendation readiness", "Customer-facing content readiness", "Technical validation readiness", "Production sending readiness"]: bad.append("four release statuses")
if (fa.get("release") or {}).get("statuses", [{}])[-1].get("status") != "Not ready" or len(fa.get("failures") or []) != 4: bad.append("production not ready or failure reports")
if "check_adopting_emails.py" not in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "run_checks.py")).read(): bad.append("email checks missing from run_checks")
print("check_adopting_acceptance:", "OK" if not bad else bad); sys.exit(1 if bad else 0)
