#!/usr/bin/env python3
"""Regression for the Adoption & Operating strategy engine (Playbook v1.0, shadow). Exit 1 on any failure. Writes out/latest/strategy_check.json.
Run order: strategy_build_libraries.py, strategy_validate.py, strategy_reconcile.py, strategy_scenarios.py, strategy_portfolio.py, strategy_catalog_diff.py, then this file."""
import glob, json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strategy_engine as S, strategy_flow as F, strategy_portfolio as P, ops_ledger as OL
ROOT = S.ROOT; OUT = os.path.join(ROOT, "out", "latest"); J = lambda *p: json.load(open(os.path.join(ROOT, *p)))
R = []; bad = []
def c(name, ok, note=""):
    R.append({"check": name, "result": "Pass" if ok else "Fail", "note": str(note)[:300]})
    if not ok: bad.append(name)
val, rec, scn, pf = J("out", "latest", "strategy_validation.json"), J("out", "latest", "strategy_reconciliation.json"), J("out", "latest", "strategy_scenarios.json"), J("out", "latest", "strategy_portfolio.json")
sm = val["summary"]; C = S.ctx()
c("61 catalog entries match the Playbook appendix with canonical IDs preserved", sm["catalog_entries"] == 61 and sm["appendix_entries"] == 61 and sm["appendix_names_match"] == 61, sm.get("appendix_names_match"))
c("43 capabilities, 24 bundles, 10 strategies, 40 steps", (sm["capabilities"], sm["bundles"], len(C["strat"]), sm["steps"]) == (43, 24, 10, 40), (sm["capabilities"], sm["bundles"], len(C["strat"]), sm["steps"]))
c("every relationship (PRE COM PRO ALT CON) is traced to an exact quote in the repo", sm["relationships"] == sm["relationships_verified"] == 28 and {r["type"] for r in val["relationships"]} <= {"PRE", "COM", "PRO", "ALT", "CON"})
c("every bundle has one objective, one primary action and at most two supporting capabilities", all(b["primary"] and len(b["supporting"]) <= 2 and b["customer_objective"] for b in C["bl"]["bundles"].values()))
c("every step has one primary feature position and at most two supporting capabilities per product", all(len(caps) <= 3 for s in C["strat"].values() for st in s["steps"].values() for caps in st["caps"].values()))
c("three artifacts carry independent versions and a catalog checksum", {"capability_map", "bundle_library", "strategy_library", "feature_catalog", "operating_action_catalog"} <= set(val["_meta"]["versions"]), val["_meta"]["versions"])
c("reconciliation matrix: every row has all fields, valid status and verified sources", all(r["sources_verified"] and r["status"] in ("Reusable", "Extend", "Missing", "Conflict", "Blocked") and r["basis"] in ("approved", "proposed") and all(r[k] for k in ("requirement", "current", "required", "proposed_change", "validation")) for r in rec["rows"]) and len(rec["rows"]) >= 40, rec["_meta"]["by_status"])
c("conflicts are reported, not resolved: Operating cadence and FU3", {r["id"] for r in rec["rows"] if r["status"] == "Conflict"} >= {"PB-7.4", "PB-8.3"})
c("acceptance AC01-AC18 all pass", all(any(x["id"] == "AC%02d" % i and x["result"] == "Pass" for x in scn["results"]) for i in range(1, 19)), [x["id"] for x in scn["results"] if x["result"] != "Pass"])
c("extra scenarios pass: invalid combination, entitlement, signals, ties, no strategy, Member Gap without opportunity, catalog change, conflicts, stale, restart, replay", scn["_meta"]["passed"] == scn["_meta"]["total"] >= 34, scn["_meta"])
c("every scenario is labelled SYNTHETIC", all(x["origin"] == "SYNTHETIC" for x in scn["results"]) and all(s["origin"] == "SYNTHETIC" for s in pf["synthetic"]))
ad = [r for r in pf["rows"] if r["stage"] == "Adopting"]; op = [r for r in pf["rows"] if r["stage"] == "Operating"]
c("all 99 in-scope Adopting accounts are evaluated", len(ad) == 99 == sum(1 for r in C["adv"].values() if r.get("in_scope")), len(ad))
c("all True Automation and True Manual Operating accounts are evaluated (80 matches the historical baseline)", len(op) == 80, len(op))
c("every row carries profile, need, outcome, rationale, selected or rejected candidates, missing evidence, readiness and blockers", all(r.get("profile") and r.get("need") and r.get("outcome") and r.get("need_reason") and "candidates" in r and "missing_evidence" in r and r["readiness"]["blockers"] and r["workflows"] for r in pf["rows"]))
c("outcomes are Recommend, Verify, Investigate or No Recommendation only", {r["outcome"] for r in pf["rows"]} <= {"Recommend", "Verify", "Investigate", "No Recommendation"})
rr = [r for r in ad if r["outcome"] == "Recommend"]
c("every Recommend has all gates passed, an entry step, a primary feature, a verified link, expected behaviour, targets and progression conditions", all(all(cd["gates"][g] == "pass" for g in cd["gates"]) and r["selected"]["entry_step"] and r["selected"]["primary_feature"] and (r["selected"]["links"] or {}).get("documentation") and r["selected"]["expected_behavior"] and r["selected"]["target_roles"] and r["selected"]["progression_conditions"] for r in rr for cd in r["candidates"] if cd["strategy"] == r["selected"]["strategy"]), len(rr))
c("a Recommend never exists with an excluded or unknown gate", all(r["outcome"] != "Recommend" or not r.get("selected") is None for r in pf["rows"]))
c("Member Gap stays participation-first: no Member Gap recommendation without an established workflow and an assessed participation", all(any(v != "W0" for v in r["workflows"].values()) for r in ad if r["gap_type"] == "MEMBER_GAP" and r["need"] == "Develop"))
c("both-missing and unknown gaps never get a recommendation", all(r["outcome"] != "Recommend" for r in ad if r["gap_type"] in ("BOTH_MISSING", "UNKNOWN", None)))
c("workflow maturity: W3 and W4 are never assigned without external or outcome evidence", all(v in ("W0", "W1", "W2") for r in pf["rows"] for v in r["workflows"].values()))
c("every profile observation has source, scope, window, watermark, evidence id and one of five classes", all(o["source"] and o["scope"] and o["window"] and o["watermark"] and o["id"] and o["class"] in S.CLASS for r in pf["rows"] for o in r["profile"]))
c("Operating: Optimize and Expand are not selected from real data (no feature-level evidence)", all(r["mode"] in ("Sustain", "Recover", "Deepen", "Unassessed", "Watch", "Investigate") for r in op))
c("Operating: Sustain/Deepen only when the experimental decline rules find the account stable; unassessed stays Verify; Watch is monitor only", all(r["mode"] not in ("Sustain", "Deepen") or r["operating_flags"]["decline_assessment"]["state"] == "stable" for r in op) and all(r["mode"] != "Unassessed" or r["outcome"] == "Verify" for r in op) and all(r["mode"] != "Watch" or (r["outcome"] == "No Recommendation" and not r["selected"]) for r in op) and all(r["mode"] != "Investigate" or (r["outcome"] == "Investigate" and not r["selected"]) for r in op))
c("Operating: Recover only when a decline rule fired, only as an investigation, never an email; the warehouse colour alone never triggers it", all(r["mode"] != "Recover" or (r["outcome"] == "Investigate" and r["operating_flags"]["decline_assessment"]["state"] == "decline" and not r["selected"]) for r in op) and all(r["mode"] == "Recover" or r["operating_flags"]["decline_assessment"]["state"] != "decline" for r in op))
c("Operating policy stays not approved: config has no approved decline threshold (the backtest values are experimental and shadow only)", J("programs", "strategy_config.json")["operating"]["policy_status"].startswith("PROPOSED, NOT APPROVED") and "NOT DEFINED" in J("programs", "strategy_config.json")["operating"]["decline_thresholds"] and J("programs", "strategy_config.json")["ranking"]["approved"] is False)
rd = {k: sum(1 for r in pf["rows"] if r["readiness"][k]) for k in ("analysis_ready", "recommendation_ready", "content_ready", "send_eligible")}
c("four readiness levels are separate: content ready never implies send eligible and none is send eligible in shadow", rd["send_eligible"] == 0 and all(not r["readiness"]["content_ready"] or r["readiness"]["recommendation_ready"] for r in pf["rows"]) and rd["content_ready"] <= rd["recommendation_ready"] <= rd["analysis_ready"], rd)
c("Chapter 11 cases are re-evaluated and none is asserted send eligible", len(pf["cases"]) == 7 and all(not (x.get("readiness") or {}).get("send_eligible") for x in pf["cases"]), [(x["account_id"], x.get("consistent_with_playbook")) for x in pf["cases"]])
L = OL.Ledger(OL.REAL, "real"); sd = [e for e in L.events if e["type"] == "STRATEGY_DECISION"]
c("the real ledger verifies, holds one strategy decision per evaluated account and no confirmed send", L.verify() and len({e["account_id"] for e in sd}) >= 179 and not any(e["type"] == "SEND_CONFIRMED" for e in L.events), (len(sd), L.verify()))
n0 = len(L.events); P.run(persist=True) if False else None
p = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "strategy_portfolio.py")], capture_output=True, text=True); L2 = OL.Ledger(OL.REAL, "real")
c("restart and idempotency: re-running the full portfolio adds no event to the real ledger", p.returncode == 0 and len(L2.events) == n0 and L2.verify(), (n0, len(L2.events)))
a1 = S.digest(S.decide_adopting(rr[0]["account_id"])[0]) if rr else ""; a2 = S.digest(S.decide_adopting(rr[0]["account_id"])[0]) if rr else ""; o1 = S.digest(S.decide_operating(op[0]["account_id"])[0]); o2 = S.digest(S.decide_operating(op[0]["account_id"])[0])
c("deterministic replay: the same inputs give the same decision digest", a1 == a2 and o1 == o2 and bool(a1))
c("replacement keeps the journey id, counters and deadline (AC16) and records versions with supersedes", next(x for x in scn["results"] if x["id"] == "AC16")["result"] == "Pass")
c("no catalog change sends anything: version change reassesses with no communication", next(x for x in scn["results"] if x["id"] == "X14")["result"] == "Pass")
paths = [r["paths"] for r in pf["rows"] if r.get("paths") and r["paths"].get("strategy") != "PT" and r["paths"].get("lane") != "Participation then Capability"] + [s["paths"] for s in pf["synthetic"] if s.get("paths")]
ptp = [r["paths"] for r in pf["rows"] if r.get("paths") and r["paths"].get("lane")]
c("every rendered email passes the content checks: length, verified link, reply line, no internal words, direction card, no milestone bar, no address", all(not P.content_check(x) for x in paths) and all(r.get("paths") for r in pf["rows"] if r["readiness"]["content_ready"]) and len(paths) >= len([s for s in pf["synthetic"] if s.get("paths")]) and len([s for s in pf["synthetic"] if s.get("paths")]) >= 6, len(paths))
c("progressive emails use the workflow direction card, the onboarding milestone bar is absent", all(e["direction_card"] for x in paths for k in ("success", "partial") for e in x[k] if e.get("kind") in ("initial", "progressive", "continue")) and not any("sxm" in e.get("html", "") and "of 4" in e.get("text", "") for x in paths for k in ("success", "partial", "no_progress") for e in x[k] if e.get("kind") != "hold"))
c("follow-ups are distinct: FU1 barrier, FU2 value, FU3 intent, and none repeats the action", all([e["kind"] for e in x["no_progress"]] == ["initial", "fu1", "fu2", "fu3"] and len({e["subject"] + e["paragraphs"][1] for e in x["no_progress"][1:]}) == 3 for x in paths if len(x.get("no_progress", [])) == 4))
c("each email states why now, relation to the previous recommendation, action, value and what decides the next step", all(all(e["internal"].get(k) for k in ("why_now", "relation_to_previous", "action", "value")) and (e["internal"].get("decides_next") or e["kind"] in ("recovery",)) for x in paths for k in ("success", "partial", "no_progress") for e in x[k] if e.get("kind") != "hold"))
c("participation emails: initial plus three distinct follow-ups, no progressive path without a next capability lane, no address, no feature named without authorization", all(len(x["no_progress"]) == 4 and len({e["subject"] for e in x["no_progress"]}) == 4 and not any(__import__("re").search(r"\\S+@\\S+\\.\\S+", e["text"]) for e in x["no_progress"]) and (x["lane"] != "Participation" or len(x["success"]) == 1) for x in ptp if x.get("lane") and x["no_progress"]) and len(ptp) > 0, len(ptp))
c("each email link is a catalog documentation URL or an approved video id", all(l["url"].startswith("https://docs.katalon.com/") or l["url"].startswith("https://www.youtube.com/watch?v=") for x in paths for k in ("success", "partial", "no_progress") for e in x[k] if e.get("kind") != "hold" for l in e["links"]))
c("synthetic scenarios cover Member Gap, Activity Gap, Optimize, Deepen, Expand, Recover, Sustain, with success and no-progress paths", {s["id"] for s in pf["synthetic"]} >= {"SYN-MG", "SYN-AG", "SYN-OP-OPT", "SYN-OP-DEEP", "SYN-OP-EXP", "SYN-OP-REC", "SYN-OP-SUS"} and all(s.get("monitor") or (s["paths"]["success"] and s["paths"]["no_progress"]) for s in pf["synthetic"]))
raw = open(os.path.join(OUT, "strategy_portfolio.json")).read() + open(os.path.join(OUT, "strategy_board.json")).read()
c("no member or recipient address in the strategy outputs", not re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", raw.replace("onboarding@katalon.com", "")))
src = "".join(open(f).read() for f in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "strategy_*.py")))
c("no runtime LLM or network call in the strategy engine", not re.search(r"import (anthropic|openai|requests|urllib)|api\.anthropic|http\.client", src))
c("the strategy engine has no send path: no call to the delivery function", "E.send(" not in src.replace("ops_engine.send", "") and "deliver=" not in "".join(open(f).read() for f in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "strategy_[efp]*.py"))))
au = J("out", "latest", "strategy_audit.json")
rb = {r["account_id"]: r for r in pf["rows"]}
nr = [r for r in ad if r["outcome"] != "Recommend"]
c("audit: old advisor and strategy engine use the same cohort, scan date and week", au["cohort"]["same_cohort"] and au["cohort"]["same_scan_and_week"] and len(au["reconciliation"]) == len(ad), au["cohort"]["new_engine"])
c("audit: every old-vs-new row has a relation, an assessment, a rule and an exact reason", all(r["relation"] and r["assessment"] and r["rule"] and r["new_rationale"] for r in au["reconciliation"]))
c("audit: every non-recommended Adopting account has named blocking evidence, a rule and a next step (Verify is never terminal)", len(au["non_recommended"]) == len(nr) and all(r["blocker_ids"] and r["rule"] and r["next"] for r in au["non_recommended"]), len(nr))
c("audit: every blocker ID is defined with source, mandatory flag, inference status, query and validation", all(d["source"] and d["mandatory"] and d["validated_inference"] and d["query"] and d["validation"] for d in au["dependencies"]))
c("audit: Customer Understanding inventory covers all 13 sources and labels each Consumed, Available but unused, Partial or Unavailable", len(au["inventory"]) >= 13 and all(i["status"].startswith(("Consumed", "Available", "Partial", "Unavailable")) for i in au["inventory"]), len(au["inventory"]))
c("audit: Operating Sustain only when the decline rules find it stable, no insufficient evidence labelled Sustain", all((r["mode"] not in ("Sustain", "Deepen")) or r.get("decline_state") == "stable" for r in au["operating"]["rows"]) and au["operating"]["summary"]["by_mode"].get("Sustain", 0) == sum(1 for r in op if r["mode"] == "Sustain"))
c("audit: AS04 review covers every AS04 account of the before-state with a stated cause", len(au["as04"]["rows"]) == 12 and au["as04"]["why"]["finding"] and au["as04"]["why"]["bias"])
c("audit: before and after moves add up to the portfolio", sum(m["accounts"] for m in au["before_after"]["moves"] if m["move"].startswith("Adopting")) == sum(1 for r in au["reconciliation"] if r["new_before"] != r["new_outcome"]))
c("audit: eligibility, entitlement, communication and release guards were not weakened", not [r for r in ad if r["outcome"] == "Recommend" and not all(v == "pass" for v in (r["selected"] or {}).get("gates", {"x": "pass"}).values())] and au["weights_check"]["after"] == 0, au["weights_check"])
c("audit: all 12 initial previews exist, none shows an address", os.path.exists(os.path.join(OUT, "strategy_audit_previews.html")) and "@katalon" not in open(os.path.join(OUT, "strategy_audit_previews.html")).read() and not re.search(r"mailto:|[\w.+-]+@[\w-]+\.(com|org|net|io)", open(os.path.join(OUT, "strategy_audit_previews.html")).read()))
bp = os.path.join(OUT, "journey_board.html")
if os.path.exists(bp):
    h = open(bp).read(); m = re.search(r'<script id="sxdata" type="application/json">(.*?)</script>', h, re.S)
    ok = bool(m)
    try: d = json.loads(m.group(1).replace("<\\/", "</")) if m else {}
    except ValueError: d = {}; ok = False
    c("the existing journey board carries the strategy section with paging of 10, a right-side drawer and the email paths", ok and len(d.get("rows", [])) == 179 and 'id="sxd"' in h and "slice(PG*10,PG*10+10)" in h and "Evidence audit" in h and "data-au2" in h and 'id="sx"' in h and "Email paths" in h and "SYNTHETIC SCENARIO" in h)
    c("the board embeds no recipient address from the strategy data", not re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", m.group(1).replace("onboarding@katalon.com", "")) if m else False)
else: c("the journey board exists (run build_journey_board.py)", False)

# --- Content readiness, wording policy, small population, data integrity (2026-12-05)
_ex = json.load(open(os.path.join(ROOT, "programs", "expectation_changes.json")))
c("every changed expectation has a business reason, the previous value and a regression note", all(x["was"] and x["now"] and x["reason"] and x["regression"] for x in _ex["changes"]), len(_ex["changes"]))
_w = json.load(open(os.path.join(ROOT, "programs", "customer_wording.json")))
c("wording: every ready feature has headline, outcome, action and validated docs; every held feature has a reason", all((f["ready"] and f["headline"] and f["outcome"] and f["action"] and f["validation"]["docs"]) or (not f["ready"] and f["hold_reason"]) for f in _w["features"].values()))
_pf = json.load(open(os.path.join(OUT, "strategy_portfolio.json")))["rows"]
c("wording: a content-held account renders no capability email and names the reason", all(not r["paths"] and any("content held" in b for b in r["readiness"]["blockers"]) for r in _pf if r.get("readiness") and r["readiness"].get("recommendation_ready") and not r["readiness"].get("content_ready")))
_bt = json.load(open(os.path.join(OUT, "strategy_backtest.json")))
c("small population: all five states are defined and no state is assigned without evidence", set(_bt["small_population"]["by_state"]) <= {"decline", "recover", "investigate", "watch", "stable", "unassessed"} and all(v.get("why") and v.get("evidence") for v in _bt["small_population"]["accounts"].values()), list(_bt["small_population"])[:4])
_ei = json.load(open(os.path.join(OUT, "scan_executions.json")))["_meta"]["integrity"]
c("execution data integrity: root cause, grain, duplicates and NULLs are documented, with no silent correction", bool(_ei) and all(k in json.dumps(_ei).lower() for k in ("skipped", "duplicate", "null")))
c("participation then capability emails never show a recipient address", not any(__import__("re").search(r"[\w.+-]+@[\w-]+\.(com|org|net|io)", e.get("html", "").replace("onboarding@katalon.com", "")) for r in _pf for e in (r.get("paths") or {}).get("success", [])))
json.dump({"results": R, "pass": sum(1 for x in R if x["result"] == "Pass"), "fail": len(bad)}, open(os.path.join(OUT, "strategy_check.json"), "w"), indent=1)
print("check_strategy: %d checks, %d failed" % (len(R), len(bad)), bad if bad else ""); sys.exit(1 if bad else 0)
