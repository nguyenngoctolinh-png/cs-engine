#!/usr/bin/env python3
"""Regression for the shared operational foundation (Linh, 4 Dec 2026). Exit 1 on any failure. Re-runs every synthetic scenario, rebuilds the real ledger a second time to prove idempotency,
and reads the ledger from a fresh process to prove persistence. Writes out/latest/ops_check.json.
Run order: ops_scenarios.py, ops_foundation.py, then this file."""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import journey_engine as je
import ops_ledger as OL, ops_guards as G, ops_scenarios as S, ops_foundation as F
bad = []; R = []
def c(name, ok, note=""):
    R.append({"check": name, "result": "Pass" if ok else "Fail", "note": note})
    if not ok: bad.append(name)
summary, scen = S.run_all()
c("every synthetic scenario passes (%d scenarios, %d checks)" % (summary["scenarios"], summary["checks"]), all(x["pass"] for x in scen) and summary["scenarios"] >= 16, [x["id"] for x in scen if not x["pass"]])
need = {"S01": "first communication", "S02": "duplicate trigger", "S03": "failed delivery", "S04": "human reply", "S05": "open case", "S06": "hold", "S07": "action completed", "S08": "operating via other action", "S09": "gap type changed",
        "S10": "superseded", "S11": "cap reached", "S12": "deadline", "S13": "stale evidence", "S14": "restart"}
c("all fourteen required scenarios exist", all(k in {x["id"] for x in scen} for k in need))
c("the synthetic ledger verifies and holds both families", summary["chain_valid"] and summary["families"] == ["adopting", "onboarding"])
L = OL.Ledger(OL.SYN, "synthetic"); c("every synthetic event is labelled synthetic", all(e["origin"] == "synthetic" and e["data"].get("synthetic") is True for e in L.events))
r1 = F.build(); n1 = r1["real_ledger"]["events"]; r2 = F.build(); n2 = r2["real_ledger"]["events"]
c("rebuilding the real ledger adds nothing (idempotent)", n1 == n2, "%d vs %d" % (n1, n2))
RL = OL.Ledger(OL.REAL, "real")
c("the real ledger verifies and holds no synthetic event", RL.verify() and all(e["origin"] == "real" and e["data"].get("synthetic") is False for e in RL.events))
c("no email was sent: the real ledger has no send intent, confirmation or reconciliation", not [e for e in RL.events if e["type"] in ("SEND_INTENT", "SEND_CONFIRMED", "SEND_RECONCILED")])
c("rendered emails are not sent emails: counters are zero while emails are rendered", all(RL.state(j)["counters"]["sent"] == 0 for j in RL.journeys()) and sum(RL.state(j)["counters"]["rendered_not_sent"] for j in RL.journeys()) >= 36)
reviewed = {a["account_id"] for a in F.build_accounts_view()} if hasattr(F, "build_accounts_view") else set()
c("at least ten journeys are persisted with their trigger, recommendation, decision and outcome", len(RL.journeys()) >= 10 and sum(1 for j in RL.journeys() if RL.state(j)["trigger"] and RL.state(j)["active_rec"] and RL.state(j)["decisions"] and RL.state(j)["outcomes"]) >= 10)
adv = F.BY; recs_ok = True
for j in F.JR["journeys"]:
    st = RL.state([x for x in RL.journeys() if RL.state(x)["account_id"] == j["account_id"]][0])
    for ev in j["scenarios"]["no_change"]["en"]:
        if ev.get("email") and ev["email"]["recommendation_id"] not in st["recs"]: recs_ok = False
c("every recommendation an email names is persisted in the ledger", recs_ok)
acc = r2["accounts"]
c("every real account is blocked from release", all(not a["release"]["eligible"] for a in acc.values()))
c("incomplete history is never a pass: the cap guard stays unknown on every emailable account", all("cap" in set(a["release"]["unknown"]) for a in acc.values() if a["outcome"] == "Ready to recommend"))
c("the production authorization guard fails while no authorization record exists", not os.path.exists(F.AUTH_P) and all("authorization" in a["release"]["fail"] for a in acc.values() if a["outcome"] == "Ready to recommend"))
c("the audit covers the eight logical agents", [a["agent"] for a in r2["audit"]] == ["Trigger", "Guard", "Recipient", "Evidence", "Planner", "Content", "Release", "Monitor"])
c("every reviewed account shows the full chain", all(all(k in a for k in ("evidence", "recommendation", "history", "guards", "decision", "expected_outcome", "monitoring")) for a in acc.values()))
raw = open(OL.REAL).read() + open(OL.SYN).read()
c("the ledgers hold no address-like string or email body", "@" not in raw and not [x for x in RL.events + L.events if je.lint(x["data"])])
p = subprocess.run([sys.executable, "-c", "import sys,json;sys.path.insert(0,%r);import ops_ledger as O;L=O.Ledger(O.REAL,'real');print(json.dumps([L.verify(),len(L.events),len(L.journeys())]))" % os.path.dirname(os.path.abspath(__file__))], capture_output=True, text=True)
c("a fresh process reads the same real history (persistence across restarts)", json.loads(p.stdout.strip().splitlines()[-1]) == [True, len(RL.events), len(RL.journeys())], p.stderr[-120:])
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ops_engine.py")).read()
c("only ops_engine.send writes real SEND_CONFIRMED events (no other build module appends one)", not any('append("SEND_CONFIRMED"' in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), fn)).read() for fn in ("ops_foundation.py", "ops_guards.py", "ops_monitor.py")))

import ops_history as H, ops_prepilot as PP
n_before = len(OL.Ledger(OL.REAL, "real").events); H.run(OL.Ledger(OL.REAL, "real")); n_after = len(OL.Ledger(OL.REAL, "real").events)
c("re-importing the sent history adds nothing (stable provider ids)", n_before == n_after, "%d vs %d" % (n_before, n_after))
RL = OL.Ledger(OL.REAL, "real"); hs = [e for e in RL.events if e["type"] == "HISTORICAL_SEND"]
c("historical sends are distinguishable from new sends and carry a provider id", all(e["data"].get("provider_message_id") and e["data"].get("verification") in ("verified", "uncertain") for e in hs) and not [e for e in RL.events if e["type"] == "SEND_CONFIRMED"])
c("an uncertain historical send does not count toward limits", all(not e["data"].get("counts_toward_caps") for e in hs if e["data"].get("verification") == "uncertain"))
pol = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "programs", "ops_guards.json")))
c("business decisions are configured: 28-day deadline, four emails, no auto reopen, English only", pol["adopting"]["deadline_days"] == 28 and pol["adopting"]["max_proactive_per_journey"] == 4 and pol["adopting"]["auto_reopen"] is False and pol["languages_authorized"] == ["en"])
sp = pol["source_policies"]
c("source policies: usage and recommendation 168 h with watermark, lifecycle 24 h", sp["usage_evidence"]["max_age_hours"] == 168 and sp["recommendation_evidence"]["max_age_hours"] == 168 and sp["lifecycle"]["max_age_hours"] == 24)
pj = json.load(open(os.path.join(je.R, "out", "latest", "prepilot_acceptance.json")))
c("no journey is production eligible while authorization is absent", not os.path.exists(F.AUTH_P) and all(r["production_eligible"] is False for r in pj["rows"]) and all(f["production_eligible"] == 0 for f in pj["families"].values()))
c("the pre-pilot report covers 99 Adopting recipient plans and both families", pj["recipients"]["accounts"] == 99 and set(pj["families"]) == {"adopting", "onboarding"})
c("the pre-pilot report holds no address and no email body", "@" not in json.dumps(pj) and not [r for r in pj["rows"] if je.lint(r["recommendation"] or "")])
c("the shortlist is English only, proposed only and never marked eligible", all(x["family"] in ("adopting", "onboarding") for x in pj["shortlist"]) and "nothing sent" in pj["shortlist_note"].lower())
c("the conformance is checked against the supplied Technical Design, not provisional", "Technical design" in pj["conformance"]["basis"] and not pj["conformance"]["basis"].startswith("PROVISIONAL") and len(pj["conformance"]["agents"]) == 8)
import ops_flow as FL, ops_facts as FA
c("precedence runs lifecycle and suppression, case, reply, recipients, freshness, progress, limits", FL.PRECEDENCE == ["lifecycle_suppression", "case", "reply", "recipients", "freshness", "progress", "limits"])
c("a Gmail message id decodes to its send time within a second (validated example)", H.msg_ts("1a234241aff6c54b") == "2026-12-02T00:25:10" or H.msg_ts("1a234241aff6c54b") == "2026-12-02T00:25:11")
hc = pj["history_coverage"]
c("history coverage: 93 of 99 Adopting complete at mailbox level, 6 uncertain with reasons, and the cap guard still unknown until channels are confirmed", hc["adopting_accounts"]["complete_mailbox"] == 93 and hc["adopting_accounts"]["uncertain"] == 6 and not hc["counted_channels"]["confirmed"] and all(g["state"] == "unknown" for r in pj["rows"] for g in r["guards"] if g["id"] == "cap"))
c("a release blocker is not removed without positive evidence: no row is operationally ready while authorization, freshness and recipient guards fail", all(r["statuses"]["production_eligible"] is False for r in pj["rows"]) and sum(1 for r in pj["rows"] if r["statuses"]["operational_ready_excluding_authorization"]) == 0)
c("every row carries four separate readiness levels", all(set(r["statuses"]) == {"recommendation_ready", "content_ready", "operational_ready_excluding_authorization", "production_eligible"} for r in pj["rows"]) and len(pj["rows"]) == 99 + 239)
c("entitlement is computed per step, not blanket: Onboarding has both verified and unverified accounts", pj["entitlement_summary"]["onboarding"].get("verified", 0) > 0 and pj["entitlement_summary"]["onboarding"].get("unverified", 0) > 0 and all(r["entitlement"]["rows"] or r["entitlement"]["state"] == "unverified" for r in pj["rows"]))
c("the dependency register has the six required fields on every entry", len(pj["dependency_register"]) >= 14 and all(set(d) == {"dependency", "affected", "status", "evidence", "remaining", "owner"} for d in pj["dependency_register"]))
c("four pilot candidates are reviewed one by one with evidence, recipients, history, guards, outcome, monitoring and risks", [p["account_id"] for p in pj["pilot_reviews"]] == ["101004", "102328", "1041884", "1250251"] and all(all(p.get(k) for k in ("evidence", "recommendation", "recipient_plan", "history", "guards", "expected_behavior", "expected_outcome", "monitoring", "why_suitable", "risks")) for p in pj["pilot_reviews"]))
c("holds: Cumberland stays an active internal hold; JIO's expired hold still blocks until reviewed and its AI and cloud restriction is a separate constraint", FA.hold_state("1645681")["type"] == "internal_business" and FA.hold_state("1645681")["state"] == "active" and FA.hold_state("114340")["state"] == "expired_pending_review" and FA.hold_state("114340")["listed"] and "114340" in FA.JIO_CONSTRAINT)
cs = FA.case_state("x", "none"); c("case status: parked and non-support cases are not read as waiting for Katalon", cs["needs_katalon"] is False and sum(1 for a, v in FA.SCOPE["accounts"].items() if FA.case_state(a, v["sfdc"])["needs_katalon"]) > 0)
json.dump({"results": R, "pass": sum(1 for x in R if x["result"] == "Pass"), "fail": len(bad)}, open(os.path.join(je.R, "out", "latest", "ops_check.json"), "w"), indent=1)
print("check_operations: %d checks, %d failed" % (len(R), len(bad)), bad if bad else ""); sys.exit(1 if bad else 0)
