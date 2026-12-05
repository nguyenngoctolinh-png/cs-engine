#!/usr/bin/env python3
"""28 acceptance scenarios (SYNTHETIC inputs built in the scan_adopting shape) plus REAL-data checks on out/latest/adopting_advice.json."""
import json, os, sys, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adopting_advisor as A
ROOT = A.ROOT
fc = A.J("adopting", "feature_catalog.json"); know = A.J("adopting", "feature_knowledge.json"); sit = A.J("data", "board_blocks", "sd.json")
cat = {p + "|" + r["name"]: r for p in ("ta", "tm", "st", "tc") for r in fc[p]}
K = lambda n: "ta|" + n
SCH, ORCH, DASH, REL = K("Scheduling automated test runs"), K("Automated Test Run orchestration"), K("Core Dashboards for automation health (Live Monitor, Analytics & Trends)"), K("Release Readiness dashboard & MCP entity management")
def ent(ty="A", us=(6, 1, 1, 0, 4), a=(0, 0, 0, 0, 2, 0, 0), rm=None, pk="TA", used=()):
    sig = {k: "not used" for k in know["features"]}
    for u in used: sig[u] = "used"
    return {"ty": ty, "us": list(us), "a": list(a), "tt": list(a), "rm": rm or {"m": 0, "a": 10, "tc": 0, "la": 10, "ot": 0, "up": 5, "ctc": 0, "cla": 1, "co": 0}, "pk": pk, "feat_sig": sig,
            "next_feature": {"row": 1, "best_practice": "Get dormant users to their first action", "send_to": "Account Admin", "options": {"without_ai": {"text": "x", "video": "none"}, "with_ai": "no AI version"}}}
def sc(steps=None, purchased=8, licensed=6):
    base = {x: {"status": "done"} for x in "abcflmnopghijk"}; base.update({k: {"status": v} for k, v in (steps or {}).items()})
    return {"purchased": purchased, "licensed": licensed, "steps": base, "next": {"first": [{"step": "o", "text": "Run a suite from True Platform"}]}}
dec = lambda e, s=None: A.decide("T1", e, s if s is not None else sc(), cat, know, sit, {k: 1 for k in know["features"]})
R = []
def t(n, name, src, exp, act, ok=None):
    ok = (exp == act) if ok is None else ok
    R.append({"n": n, "scenario": name, "source": src, "expected": str(exp), "actual": str(act), "result": "Pass" if ok else "Fail"})
def nv(n, name, why): R.append({"n": n, "scenario": name, "source": "NOT VALIDATED", "expected": "-", "actual": why, "result": "Not Validated"})
has = lambda r, txt: any(txt in x for x in r.get("member_factors", []))
t(1, "member gap: unassigned licences", "SYNTHETIC", True, has(dec(ent(), sc(purchased=10, licensed=6)), "not all assigned"))
t(2, "member gap: licensed, no project role", "SYNTHETIC", True, has(dec(ent(), sc({"c": "missing"})), "without a project role"))
t(3, "member gap: access but no usage", "SYNTHETIC", True, has(dec(ent(us=(6, 1, 1, 0, 4))), "no counted action"))
t(4, "member gap: using but not qualified", "SYNTHETIC", True, has(dec(ent(us=(6, 1, 1, 2, 2))), "close to 15"))
t(5, "insufficient capacity (both missing)", "SYNTHETIC", ("BOTH_MISSING", "No suitable recommendation"), (lambda r: (r["gap_type"], r["outcome"]))(dec(ent(ty="F"))))
r6 = dec(ent(ty="B", us=(6, 3, 3, 2, 1), a=(0, 1, 0, 0, 3, 0, 0), rm={"m": 0, "a": 10, "tc": 0, "la": 10, "ot": 0, "up": 5, "ctc": 0, "cla": 1, "co": 0}, used=[DASH]), sc({"p": "missing", "i": "done"}))
t(6, "activity gap: workflow optimization, Deeper Use and Situations are equal sources", "SYNTHETIC", ("Workflow Optimization", True), ((r6.get("selected") or {}).get("type"), SCH in [c["key"] for c in r6.get("candidates", []) if c.get("eligible")] and bool(r6.get("comparison"))))
r7 = dec(ent(ty="B", us=(6, 3, 3, 2, 1), a=(0, 0, 0, 0, 3, 3, 3), used=[SCH, DASH, REL, K("Deep Reports & sharing for automation"), K("Failure Triage, Root Cause & Bug Reporter agents")]), sc({"p": "done", "j": "done", "i": "done", "g": "done", "h": "done"}))
t(7, "activity gap: workflow expansion", "SYNTHETIC", "Workflow Expansion", (r7.get("selected") or {}).get("type"))
old = A.J("programs", "operating_actions.json"); new = copy.deepcopy(old); new["actions"].append({"action_id": "OA-08", "action_name": "x"}); d = A.catalog_diff(old, new)
t(8, "catalog add: no email, reset or progress", "SYNTHETIC", (["OA-08"], False, False, False), (d["added"], d["effects"]["email"], d["effects"]["journey_reset"], d["effects"]["customer_progress"]))
n2 = copy.deepcopy(old); n2["actions"].pop(); d2 = A.catalog_diff(old, n2)
t(9, "catalog remove: detected, no effect", "SYNTHETIC", (["OA-07"], False), (d2["removed"], d2["effects"]["email"]))
t(10, "Operating definition change, behaviour unchanged: not progress", "SYNTHETIC", "Stalled", A.progress({"at_15": 1, "near": 2, "zero": 5}, {"at_15": 1, "near": 2, "zero": 5}, "ACTIVITY_GAP"))
e11 = ent(); e11["feat_sig"] = {k: "not owned" for k in know["features"]}
t(11, "no entitlement: nothing selected", "SYNTHETIC", None, dec(e11).get("selected"))
r12 = dec(ent(rm={"m": 0, "a": 0, "tc": 0, "la": 0, "ot": 0, "up": 9, "ctc": 0, "cla": 0, "co": 0}), sc({"l": "missing", "m": "missing", "mt": "missing", "o": "missing", "p": "missing"}))
t(12, "unmet prerequisites: orchestration not recommended", "SYNTHETIC", True, (r12.get("selected") or {}).get("key") != ORCH)
r13 = dec(ent(used=list(know["features"])), sc({x: "done" for x in "abcflmnopghijk"}))
t(13, "all features in use: only deeper usage can be offered, never a new feature", "SYNTHETIC", True, (r13["selected"] is None) or r13["selected"]["type"] == "Deeper usage of an existing feature")
t("13b", "member gap: participation is Ready without any feature", "SYNTHETIC", ("Ready to recommend", "activation"), (lambda r: (r["outcome"], r["participation"]["primary"]))(dec(ent(us=(6, 1, 1, 0, 4)), sc({x: "done" for x in "abcflmnopghijk"}))))
t("13c", "member gap: licences not assigned needs verification first", "SYNTHETIC", ("Needs additional verification", "license_assignment"), (lambda r: (r["outcome"], r["participation"]["primary"]))(dec(ent(us=(2, 0, 0, 0, 2)), dict(sc(purchased=10, licensed=2), need_operating=6))))
e14 = ent(); e14["ty"] = None
t(14, "insufficient evidence", "SYNTHETIC", ("INSUFFICIENT", "No suitable recommendation"), (lambda r: (r["gap_type"], r["outcome"]))(dec(e14)))
nv(15, "external integration already addresses the need", "no integration signal in scan_adopting or step_check")
t(16, "progress after initial email", "SYNTHETIC", "REASSESS_NO_AUTO_FOLLOWUP", A.journey_step({"sent": 1, "days_since_last": 8, "progress": "Progressing"}))
t(17, "no progress across the sequence closes", "SYNTHETIC", "CLOSE_MAX", A.journey_step({"sent": 4, "days_since_last": 8, "progress": "Stalled"}))
t(18, "feature adopted, Operating not reached: follow-up continues", "SYNTHETIC", "SEND_FU1", A.journey_step({"sent": 1, "days_since_last": 8, "progress": "Stalled"}))
t(19, "Operating reached early exits", "SYNTHETIC", "EXIT", A.journey_step({"sent": 1, "both_conditions_met": True}))
t(20, "gap type change keeps the counter", "SYNTHETIC", "SEND_FU2", A.journey_step({"sent": 2, "days_since_last": 9, "progress": "Stalled", "gap_changed": True}))
t(21, "no longer qualifies: stop and reroute", "SYNTHETIC", "STOP_REROUTE", A.journey_step({"sent": 1, "no_longer_qualifies": True}))
t(22, "reply before follow-up pauses outreach", "SYNTHETIC", "PAUSE_OUTREACH", A.journey_step({"sent": 1, "reply": True, "days_since_last": 9}))
t(23, "relevant later is respected", "SYNTHETIC", "WAIT_RESPECT_LATER", A.journey_step({"sent": 1, "later": True, "days_since_last": 9}))
t(24, "decline stops that recommendation", "SYNTHETIC", "STOP_RECOMMENDATION", A.journey_step({"sent": 1, "declined": True}))
t(25, "support-case hold", "SYNTHETIC", "HOLD", A.journey_step({"sent": 1, "hold": True, "days_since_last": 9}))
t(26, "cross-journey cap blocks", "SYNTHETIC", "BLOCK_CROSS_JOURNEY_CAP", A.journey_step({"sent": 1, "sent_total": A.limits()["total_proactive"], "days_since_last": 9}))
nv(27, "language fallback and continuity in sent emails", "route email content for Initial and FU1-3 not rendered yet")
a1 = dec(ent(), sc()); know2 = copy.deepcopy(know); know2["features"][SCH]["outcome"] = "changed text"
a2 = A.decide("T1", ent(), sc(), cat, know2, sit, {k: 1 for k in know["features"]})
t(28, "weekly knowledge or catalog update keeps the record id and counters", "SYNTHETIC", (a1["record_id"], 0), (a2["record_id"], a2["communication"]["sent"]))
real = A.J("out", "latest", "adopting_advice.json"); S = A.J("out", "latest", "scan_adopting.json")["accounts"]; P = real["portfolio"]; RC = real["records"]
def rr(n, name, ok, exp, act): R.append({"n": n, "scenario": name, "source": "REAL", "expected": str(exp), "actual": str(act), "result": "Pass" if ok else "Fail"})
tot = P["member_gap"] + P["activity_gap"] + P["both_missing"] + P["insufficient_evidence"]
rr("R1", "gap groups sum to the scan_adopting accounts", tot == len(S) == P["total_adopting"], len(S), tot)
rr("R2", "gap counts equal scan_adopting ty (A, B, F)", (P["member_gap"], P["activity_gap"], P["both_missing"]) == tuple(sum(1 for e in S.values() if e["ty"] == k) for k in "ABF"), "A,B,F counts", (P["member_gap"], P["activity_gap"], P["both_missing"]))
rr("R3", "shadow: nothing sent, no counters", real["_meta"]["nothing_sent"] and all(r["communication"]["sent"] == 0 for r in RC), True, True)
rd = [r for r in RC if r["outcome"] == "Ready to recommend"]
rr("R4", "every Ready record has a recommendation that can be sent: participation evidence, or an eligible feature with approved video or docs and no admin-page dependency", all((r["selected"] and r["checks"]["entitlement"] == "none required" and (r["video_ok"] or r["selected"]["docs"])) if r["gap_type"] == "ACTIVITY_GAP" else (r.get("participation") and r["participation"]["evidence"] and (not r["selected"] or r["checks"]["entitlement"] == "none required" or r.get("feature_held"))) for r in rd), len(rd), len(rd))
def cand(r): return next(c for c in r["candidates"] if c["key"] == r["selected"]["key"])
rr("R5", "a feature already in use is recommended only as deeper usage, with the reason stated", all((not any("already" in x for x in cand(r)["reasons"])) and (cand(r)["type"] != "Deeper usage of an existing feature" or r["selected"]["deeper"]) for r in rd if r["selected"]), True, True)
rr("R6", "every record has facts, unknowns and an existing-recommendation reference", all(r["facts"] and r["unknowns"] and "existing_recommendation" in r for r in RC), True, True)
rr("R7", "no Drive link or admin-page dependent feature in a Ready record", all("drive.google.com" not in str(r["selected"].get("video")) and not cand(r).get("needs_admin_check", False) for r in rd if r["selected"]), True, True)
rr("R8", "member gap records keep the existing people lever", all(r.get("people_lever") for r in RC if r["gap_type"] == "MEMBER_GAP" and r.get("selected")), True, True)
FK = A.J("adopting", "feature_knowledge.json"); FC = A.J("adopting", "feature_catalog.json"); fk = FK["features"]
rr("R9", "feature knowledge covers every catalog row (88) with a class, problem, workflows and needs", len(fk) == sum(len(FC[p]) for p in ("ta", "tm", "st", "tc")) == 88 and all(v.get("class") in FK["_meta"]["classes"] and v.get("problem") and v.get("workflows") is not None and v.get("additional_needs") is not None for v in fk.values()), 88, len(fk))
rr("R10", "only complete or entitlement-pending features can be candidates", all(c["klass"] in FK["_meta"]["candidate_classes"] for r in RC for c in r.get("candidates", [])), True, True)
rr("R11", "every Member Gap record states a participation intervention first", all(r.get("participation") and r["participation"]["primary"] for r in RC if r["gap_type"] == "MEMBER_GAP"), 91, sum(1 for r in RC if r["gap_type"] == "MEMBER_GAP" and r.get("participation")))
rr("R12", "all 8 Activity Gap accounts are present with a chain and a recorded outcome", sum(1 for r in RC if r["gap_type"] == "ACTIVITY_GAP" and r.get("chain") and r["outcome"]) == 8, 8, sum(1 for r in RC if r["gap_type"] == "ACTIVITY_GAP"))
rr("R13", "out-of-scope accounts (both conditions missing) are flagged and never routed", all((not r["in_scope"]) and r["continuity"]["next_communication_decision"] == "OUT_OF_CAMPAIGN" for r in RC if r["gap_type"] == "BOTH_MISSING"), 10, sum(1 for r in RC if not r["in_scope"]))
rr("R14", "every record carries the continuity fields", all(all(k in r["continuity"] for k in ("recommendation_id", "original_evidence", "target", "recommended_action", "expected_outcome", "expected_adoption_behavior", "actual_observed_behavior", "current_operating_gap", "communication_history", "next_communication_decision")) for r in RC), True, True)
json.dump(R, open(f"{ROOT}/out/latest/adopting_advice_acceptance.json", "w"), indent=1)
c = {k: sum(1 for r in R if r["result"] == k) for k in ("Pass", "Fail", "Not Validated")}; print(c)
for r in R:
    if r["result"] == "Fail": print("FAIL", r)
sys.exit(1 if c["Fail"] else 0)
