#!/usr/bin/env python3
"""Operational foundation build (Linh, 4 Dec 2026): writes the REAL ledger for the Adopting journeys from existing outputs (idempotent: running it twice adds nothing), evaluates the twelve release guards
against the real data files, records the monitoring result, and writes out/latest/operational_readiness.json with the audit of the eight logical agents and the per-account chain.
Reads only existing outputs and data files. Nothing is sent, published or enabled. Real events are shadow decisions: no email was sent."""
import datetime, hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adopting_advisor as A
import adopting_email as AE
import journey_engine as je
import ops_ledger as OL
import ops_guards as G
import ops_monitor as M
import ops_engine as E
import ops_scenarios as S
import ops_facts as F
ROOT = je.R; J = A.J; OUT = os.path.join(ROOT, "out", "latest")
ADV = J("out", "latest", "adopting_advice.json"); BY = {r["account_id"]: r for r in ADV["records"]}
JR = J("out", "latest", "adopting_journeys.json"); SCAN = J("out", "latest", "scan_adopting.json"); SCOPE = J("data", "recipients", "scope_2026-12-03.json"); CASES = J("data", "recipients", "sfdc_open_cases_2026-12-03.json")
PLAN_AD = F.PLAN_AD; HOLDS = J("data", "email_holds.json"); SCAN_DATE = SCAN["_meta"]["date"]
AUTH_P = os.path.join(ROOT, "data", "production_authorization.json")

def real_facts(L, aid, now):
    """Facts from the real sources (ops_facts): four times per source, recipient plan of the Adopting accounts, Gmail history and replies, verified holds."""
    r = BY[aid]
    ent = ({"state": "verified" if r.get("feature_authorized") else "unverified", "why": "advisor validated package, prerequisites and entitlement for the selected feature" if r.get("feature_authorized") else "feature not authorized", "as_of": F.mt("out", "latest", "adopting_advice.json")} if r["gap_type"] == "ACTIVITY_GAP"
           else {"state": "not_needed", "why": "participation task on core True Platform pages; no add-on needed"})
    return F.facts_for(L, aid, "adopting", now, (PLAN_AD["accounts"] if PLAN_AD else {}).get(aid), entitlement=ent)

def portfolio_items(full):
    """(account, planned emails). The ten reviewed journeys keep their reviewed emails; with full=True every other in-scope Adopting account gets its four English emails built from its own record, or none when content cannot be built."""
    items = [(j["account_id"], [e["email"] for e in j["scenarios"]["no_change"]["en"] if e.get("email")]) for j in JR["journeys"]]
    if full:
        have = {a for a, _ in items}
        for r in ADV["records"]:
            if r.get("in_scope") and r["account_id"] not in have: items.append((r["account_id"], AE.build_sequence(r, "en", "Account") if AE.content_status(r)[0] else []))
    return items
def build_real(L, now, full=False):
    out = {}
    for aid, mails in portfolio_items(full):
        r = BY[aid]; gap = r["gap_type"]
        tk = "adopting:%s:%s:%s" % (aid, gap, SCAN_DATE)
        jid = L.find_trigger(tk) or L.open_journey(aid, "adopting", "Adopting", tk, "adopting_scan", SCAN_DATE, False, now, gap)[0]   # a rebuild from the same scan is not a duplicate trigger
        c = r["continuity"]; pp = r.get("participation") or {}
        base = dict(c.get("current_operating_gap") or {}, as_of=SCAN_DATE, watermark=SCAN_DATE)
        L.append("RECOMMENDATION_RECORDED", jid, aid, "adopting", {"rec_id": r["record_id"], "version": 1, "kind": pp.get("primary") or "feature", "gap_type": gap, "action": c.get("recommended_action"), "outcome": r["outcome"],
                 "evidence": [{"id": "E%d" % (i + 1), "source": "scan_adopting, step_check, feature scan", "value": t, "observed_at": SCAN_DATE} for i, t in enumerate(c.get("original_evidence") or [])],
                 "expected_behavior": c.get("expected_adoption_behavior") or r.get("expected_behavior"), "expected_outcome": c.get("expected_outcome"), "target": c.get("target"), "baseline": base, "synthetic": False}, "rec:" + r["record_id"], now)
        for i, m in enumerate(mails, 1):
            cid = "%s-E%d" % (r["record_id"], i)
            L.append("COMMUNICATION_PLANNED", jid, aid, "adopting", {"comm_id": cid, "seq_no": i, "type": m["type"], "objective": m["objective"], "rec_id": r["record_id"], "locale": "en", "synthetic": False}, "plan:" + cid, now)
            L.append("COMMUNICATION_RENDERED", jid, aid, "adopting", {"comm_id": cid, "content_hash": hashlib.sha256(m["text"].encode()).hexdigest()[:16], "synthetic": False}, "render:" + cid, now)
        f = real_facts(L, aid, now)
        if mails: d = E.decide(L, jid, now, f, None, None, 0, mode="shadow")
        else:
            d = {"decision": "Hold", "intended": None, "rule": "HOLD_NOT_READY", "reason": "recommendation is not ready: " + (r.get("reason") or r["outcome"]), "comm_id": None, "mode": "shadow", "synthetic": False, "guards": None}
            L.append("DECISION", jid, aid, "adopting", d, "decision:%s:notready" % jid, now); d = dict(d, guards_detail=None, monitor=None)
        mon = M.reassess(None, None, {"gap_type": gap, "kind": pp.get("primary")})
        L.append("OUTCOME_OBSERVED", jid, aid, "adopting", {"step": 0, "class": mon["klass"], "progress": mon["progress"], "performed_action": mon["performed_action"], "gap_open": mon["gap_open"], "reached_operating": mon["reached_operating"], "relevant": mon["relevant"], "intervention": None, "summary": mon["summary"], "causality": "not claimed", "synthetic": False}, "outcome:%s:0" % jid, now)
        nxt = E.next_comm(L.state(jid)); ff = dict(f); ff["rec"] = {"persisted": True, "active_rec": r["record_id"], "comm_rec": r["record_id"]}; ff["locale"] = "en"
        guards = G.evaluate(ff, now); st = L.state(jid)
        out[aid] = {"account_id": aid, "account": AE.name_of(aid), "gap_type": gap, "journey_id": jid, "outcome": r["outcome"], "origin": "REAL (shadow: nothing sent)",
                    "evidence": [x for x in st["recs"][r["record_id"]]["evidence"]], "recommendation": {"rec_id": r["record_id"], "version": 1, "kind": pp.get("primary") or "feature", "action": c.get("recommended_action"), "supersedes": None, "status": st["recs"][r["record_id"]]["status"]},
                    "history": {"events": st["events"], "comms": [{"comm_id": x["comm_id"], "type": x["type"], "objective": x["objective"], "status": x["status"], "rendered": x["rendered"]} for x in sorted(st["comms"].values(), key=lambda y: y["seq_no"])],
                                "counters": st["counters"], "deadline": st["deadline"], "decisions": len(st["decisions"])},
                    "guards": [{k: g[k] for k in ("id", "name", "state", "why", "source", "as_of")} for g in guards], "release": G.release(guards) if mails else {"eligible": False, "blockers": [{"guard": "recommendation", "name": "Recommendation not ready", "state": "fail", "why": r.get("reason") or r["outcome"]}], "pass": [], "fail": ["recommendation"], "unknown": []},
                    "decision": {"decision": st["decisions"][-1]["decision"], "intended": st["decisions"][-1]["intended"], "rule": st["decisions"][-1]["rule"], "reason": st["decisions"][-1]["reason"]},
                    "expected_outcome": {"behavior": st["recs"][r["record_id"]]["expected_behavior"], "outcome": c.get("expected_outcome"), "tracked_separately": "Recommendation adoption and Operating achievement are tracked apart"},
                    "monitoring": {"class": mon["klass"], "summary": mon["summary"], "causality": mon["causality"]}}
    return out

AUDIT = [
 {"agent": "Trigger", "status": "Partially implemented", "existing": "adopting_advisor.build (gap type and situation per account), journey_engine (New Account contexts), seat_events.json", "added": "Trigger identity (kind, id, key) on every journey; a repeated trigger opens no second journey (ops_ledger.open_journey)",
  "missing": "Event-driven triggers (seat events, first results) and a scheduled run; today triggers come from the weekly scan"},
 {"agent": "Guard", "status": "Partially implemented", "existing": "email_holds.json, journey_transitions rules T02 to T10, adopting_advisor.limits, recipient_rules", "added": "Twelve guards in one evaluator (ops_guards); missing or stale data is unknown and blocks release",
  "missing": "Complete send history, reply and bounce feeds, case status and owner, and send-time revalidation"},
 {"agent": "Recipient", "status": "Partially implemented", "existing": "recipient_rules.plan_account and build_recipient_plan for the 406 Onboarding accounts, with 23 golden cases", "added": "Recipient plan and suppression read as guards",
  "missing": "Plans exist for all 99 Adopting accounts (ops_prepilot); opt-out and bounce still need a send-time revalidation feed"},
 {"agent": "Evidence", "status": "Implemented for scans; partial overall", "existing": "scan_adopting, step_check, feature_scan, support and SFDC case reads, with dates", "added": "Source-specific freshness with four times per source (observation, ingestion, watermark, evaluation)",
  "missing": "Reply, Jira, Git and CI evidence; send history only partly imported; evidence is weekly, not event-driven"},
 {"agent": "Planner", "status": "Implemented", "existing": "adopting_advisor (recommendation, journey_step), journey_transitions.json and journey_engine (Onboarding)", "added": "Persistent plan: planned communications with objectives, tied to a versioned recommendation; superseding records void unsent emails",
  "missing": "Deadline accepted (28 days from the first confirmed Initial Email, max four emails); no arbitration when an account fits both families"},
 {"agent": "Content", "status": "Implemented", "existing": "adopting_email with 20 semantic checks, localization packs for six locales", "added": "Rendered emails are recorded by content hash only and never count as sent",
  "missing": "Qualified linguistic review for the non-English packs"},
 {"agent": "Release", "status": "Was missing; now implemented in shadow", "existing": "adopting_email.can_send meant only 'content can be built'", "added": "ops_engine.send: the only send path; needs all twelve guards, production mode and an authorization id; two-phase send with restart safety",
  "missing": "Production mode, authorization record, delivery channel (none exists, by design)"},
 {"agent": "Monitor", "status": "Was simulated; now implemented, no real evidence yet", "existing": "adopting_email.journey with SYNTHETIC post-send behaviour; journey_engine.assess for Onboarding", "added": "ops_monitor.reassess: six checks before every follow-up; separates gap-member participation from qualified-member activity; Activity Gap adoption from Operating",
  "missing": "A later snapshot after a real send; until then every real monitoring result is 'not assessable'"}]

def build():
    now = OL.now_iso(); L = OL.Ledger(OL.REAL, "real"); acc = build_real(L, now)
    sc = json.load(open(os.path.join(OUT, "ops_scenarios.json"))) if os.path.exists(os.path.join(OUT, "ops_scenarios.json")) else None
    ev = L.events; types = {}
    for e in ev: types[e["type"]] = types.get(e["type"], 0) + 1
    g_states = {}
    for a in acc.values():
        for g in a["guards"]: g_states.setdefault(g["id"], {"name": g["name"], "pass": 0, "fail": 0, "unknown": 0})[g["state"]] += 1
    blockers = [
     {"blocker": "Explicit production authorization", "kind": "business decision", "affects": "All %d emailable journeys" % sum(1 for a in acc.values() if a["release"]["blockers"] and a["outcome"] == "Ready to recommend"), "needs": "Linh creates the authorization record after her review"},
     {"blocker": "Human-reply feed", "kind": "authorized data access", "affects": "Every journey: stop-on-reply cannot be seen", "needs": "A reply feed (Gmail threads) with a date"},
     {"blocker": "Send-history completeness", "kind": "authorized data access", "affects": "Every journey: only a few of about 248 earlier manual emails are imported", "needs": "Each remaining message read for its send time and mapped to an account (see the pre-pilot section)"},
     {"blocker": "Recipient plan freshness", "kind": "authorized data access", "affects": "Plans for 99 Adopting accounts depend on licence data that ages past 24 hours", "needs": "Refresh the member and licence export before release"},
     {"blocker": "Opt-out and bounce check", "kind": "authorized data access", "affects": "Every email", "needs": "SFDC HasOptedOutOfEmail and Gmail bounces read at send time"},
     {"blocker": "Support-case status and owner", "kind": "authorized data access", "affects": "Accounts with open cases (%d of %d reviewed)" % (sum(1 for a in acc.values() if any(g["id"] == "case" and g["state"] != "pass" for g in a["guards"])), len(acc)), "needs": "Case status and owner so 'waiting for Katalon' can be read"},
     {"blocker": "Language authorization", "kind": "business decision", "affects": "fr-FR, es-ES, de-DE, nl-NL, zh-Hans, zh-Hant (English passes)", "needs": "Qualified linguistic review and your sign-off"},
     {"blocker": "Freshness limits", "kind": "business decision", "affects": "Guards that read a feed", "needs": "Usage and recommendation 7 days, subscription and licence 24 hours; confirmed rules are in programs/ops_guards.json"},
          {"blocker": "Held records", "kind": "verification", "affects": "%d accounts are held for verification and have no emails (for example 1016751 INCB Turboself)" % sum(1 for r in ADV["records"] if r.get("in_scope") and r["outcome"] != "Ready to recommend"), "needs": "Admin-page checks of package, features and access"},
     {"blocker": "Technical design document", "kind": "dependency", "affects": "The conformance check is provisional: it uses the 17-step spec, not the approved design file", "needs": "Linh resends the Technical Design file"}]
    res = {"date": "2026-12-04", "mode": "shadow", "nothing_sent": True, "audit": AUDIT, "accounts": acc, "guard_summary": g_states, "blockers": blockers,
           "real_ledger": {"path": "out/operational/ledger.jsonl (git-ignored)", "events": len(ev), "journeys": len(L.journeys()), "by_type": types, "sends_confirmed": types.get("SEND_CONFIRMED", 0), "chain_valid": L.verify(), "families": sorted({e["family"] for e in ev})},
           "synthetic": {"summary": sc["summary"] if sc else None, "scenarios": sc["scenarios"] if sc else [], "note": sc["origin"] if sc else None},
           "separation": "Real and synthetic history live in two files; the ledger refuses to write across them. A rendered email is never a sent email: counters read SEND_CONFIRMED only."}
    json.dump(res, open(os.path.join(OUT, "operational_readiness.json"), "w"), indent=1, ensure_ascii=False)
    return res
if __name__ == "__main__":
    r = build(); print(json.dumps({"events": r["real_ledger"]["events"], "journeys": r["real_ledger"]["journeys"], "sends": r["real_ledger"]["sends_confirmed"], "chain": r["real_ledger"]["chain_valid"]}))
    for a in r["accounts"].values(): print(a["account_id"], a["decision"]["decision"], a["decision"]["rule"], a["release"]["unknown"], a["release"]["fail"])
