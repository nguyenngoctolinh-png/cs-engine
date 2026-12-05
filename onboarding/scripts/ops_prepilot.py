#!/usr/bin/env python3
"""Pre-pilot acceptance run (Linh, 4 Dec 2026): real-data dry run for Onboarding and Adopting, source audit, history reconciliation, recipient planning, guard coverage, known-hold validation,
INCB Turboself analysis, provisional technical-design conformance and a proposed English pilot shortlist. Writes out/latest/prepilot_acceptance.json and the real ledger (shadow decisions and imported history).
Reads existing authorized data only. Nothing is sent, published or enabled. No account is ever labelled production eligible: the authorization record does not exist."""
import collections, copy, datetime, hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adopting_advisor as A
import journey_engine as je
import model_route as mr
import ops_engine as E
import ops_facts as F
import ops_foundation as OF
import ops_guards as G
import ops_history as H
import ops_entitlement as EN
import ops_flow as FL
import ops_resolution as RS
import adopting_email as AE
import ops_ledger as OL
R = je.R; OUT = os.path.join(R, "out", "latest")
MODEL = mr.load_model(); SS = F.J("out", "latest", "stage_scan.json"); SC = F.J("out", "latest", "step_check.json"); ACC = F.J("data", "accounts.json"); BD = {c["id"]: c for c in F.J("data", "board_data.json")["cohort"]}
ADV = OF.ADV; BY = OF.BY
def short_sku(s): return (s or "")[:70]
def flags(i): b = BD[i]; return {"ks": b.get("ks"), "tup": b.get("tup"), "rw": b.get("rw"), "id": i}

def onboarding_ready():
    out = []
    for i in sorted(F.PLAN_ON["accounts"]):
        if i in BD and i in SS and i in SC and i in ACC:
            try:
                rt = mr.route(MODEL, ACC[i]["program"], copy.deepcopy(SS[i]), copy.deepcopy(SC[i]), flags(i))
                if rt and not rt["fx"]: out.append(i)
            except Exception: pass
    return out

def build_onboarding(L, now, ids):
    res = {}
    for i in ids:
        b = BD[i]; rt = mr.route(MODEL, ACC[i]["program"], copy.deepcopy(SS[i]), copy.deepcopy(SC[i]), flags(i)); st = mr.statuses(MODEL, mr.PROG[ACC[i]["program"]], SC[i], flags(i))
        ctx = je.new_context(i, ACC[i]["program"], b.get("lic") or 1, MODEL, rt, SC[i]["steps"], st, now[:16], "2026-11-29", synthetic=False); e = ctx["emails"][0]
        sub = "re-onboarding" if F.SCOPE["accounts"][i]["group"] == "Re-onboarding" else "new account"
        jid, new = L.open_journey(i, "onboarding", "Re-Onboarding" if sub == "re-onboarding" else "New Account", "onb:%s:2026-11-23" % i, "weekly_scan", "step_check 2026-11-23", False, now, None)
        rid = "ONB-%s-W20261123" % i; steps = ",".join(e["recommended_steps"])
        L.append("RECOMMENDATION_RECORDED", jid, i, "onboarding", {"rec_id": rid, "version": 1, "kind": ACC[i]["program"], "gap_type": "ONBOARDING", "action": "milestone %d: steps %s" % (e["target_milestone"], steps),
                 "evidence": [{"id": "E1", "source": "stage_scan, step_check", "value": "stage %s, program %s, licences %s, recommended steps %s for milestone %d" % (F.SCOPE["accounts"][i]["stage"], ACC[i]["program"], b.get("lic"), steps, e["target_milestone"]), "observed_at": "2026-12-03"}],
                 "expected_behavior": "the team completes steps %s of milestone %d, which step_check can see in the next weekly scan" % (steps, e["target_milestone"]), "synthetic": False}, "rec:" + rid, now)
        cid = "%s-E1" % rid
        L.append("COMMUNICATION_PLANNED", jid, i, "onboarding", {"comm_id": cid, "seq_no": 1, "type": "E1", "objective": "milestone %d email" % e["target_milestone"], "rec_id": rid, "locale": "en", "synthetic": False}, "plan:" + cid, now)
        er = EN.onboarding_matrix(i, e["recommended_steps"], F.PLAN_ON["accounts"].get(i)); es = EN.state_of(er)
        f = F.facts_for(L, i, "onboarding", now, F.PLAN_ON["accounts"].get(i), entitlement=dict(es, as_of=F.mt("data", "accounts.json")))
        d = E.decide(L, jid, now, f, None, None, 0, mode="shadow")
        res[i] = {"ent_rows": er, "ent": es, "jid": jid, "rid": rid, "target": e["target_milestone"], "steps": steps, "ctx": ctx, "decision": d, "facts": f, "sub": sub, "rt": rt}
    return res

def guards_for(f, rec_ok, now, phase="readiness"):
    ff = dict(f); ff["rec"] = {"persisted": True, "active_rec": "r", "comm_rec": "r"} if rec_ok else {"persisted": False}; ff["locale"] = "en"
    return G.evaluate(ff, now, phase)

def conditional(f, now):
    """What the guards would say if the 24-hour sources were refreshed now and the history were complete: used only to rank pilot candidates, never as eligibility."""
    c = copy.deepcopy(f)
    for k in ("lifecycle",):
        if k in c: c[k]["as_of"] = now; c[k]["observed_at"] = now
    if "recipient" in c: c["recipient"]["license_observed_at"] = now
    if "reply" not in c: c["reply"] = {"unresolved": False, "as_of": now, "observed_at": now}   # closable: a Gmail reply check per account at release
    c["history"]["complete_through"] = now[:10]; c["history"]["total_sent"] = c["history"]["total_sent"] or 0
    c["history"]["as_of"] = now
    return c

def earliest(f, st_last, hold_until, now):
    d = datetime.date.fromisoformat(now[:10]); notes = ["production authorization exists", "send-time revalidation passes"]
    if st_last: d = max(d, datetime.date.fromisoformat(st_last[:10]) + datetime.timedelta(days=A.limits()["min_gap_days"]))
    if hold_until: d = max(d, datetime.date.fromisoformat(hold_until))
    return d.isoformat()

def row_of(aid, fam, name, stage, jid, rec_text, f, d, guards, plan, rec_ok, now, behavior, outcome, extra=None):
    rd = G.readiness(guards); rl = G.release(guards); hs = f["history"]; cond = G.readiness(guards_for(conditional(f, now), rec_ok, now))
    held = f["hold"]["listed"]; hd = f["hold"].get("detail") or {}; hu = hd.get("expiry_date") if hd.get("state") == "active" else None
    blockers = [b for b in rd["blockers"]]
    kinds = {b["guard"] for b in blockers}
    if not rec_ok: grp = "Recommendation not ready"
    elif held or "hold" in kinds and any(b["state"] == "fail" for b in blockers if b["guard"] == "hold"): grp = "Held: customer or Linh"
    elif plan and plan.get("held_for_renewal"): grp = "Held: renewal"
    elif not blockers: grp = "Ready excluding authorization"
    elif kinds <= {"lifecycle", "recipient", "cap", "freshness"} and all(b["state"] != "fail" or b["guard"] in ("lifecycle", "recipient") for b in blockers) and not (plan and plan.get("held_for_renewal")): grp = "Waiting for 24-hour sources and complete history"
    else: grp = "Blocked by missing data"
    r = {"account_id": aid, "family": fam, "name": name, "stage": stage, "sku": short_sku(ACC.get(aid, {}).get("sku")), "expiry": (ACC.get(aid, {}).get("subscription_end") or "")[:10], "journey_id": jid, "recommendation": rec_text,
         "history": {"verified_countable": hs["historical_verified"], "uncertain": hs["historical_uncertain"], "new_sends": hs["new_sends"], "last_sent": hs["last_sent"], "complete": False,
                     "items": [{"date": e["ts"][:10], "objective": e["data"]["objective"], "verification": e["data"]["verification"], "counts": e["data"]["counts_toward_caps"]} for e in OL.Ledger(OL.REAL, "real").events if e["type"] == "HISTORICAL_SEND" and e["account_id"] == aid]},
         "recipients": ({"layout": plan.get("layout"), "people": plan.get("recipients_total"), "leader": (plan.get("leader") or {}).get("leader_source"), "held_for_renewal": bool(plan.get("held_for_renewal")), "hold_unknown": plan.get("hold_unknown"), "flagged": len(plan.get("flagged_for_linh") or [])} if plan else None),
         "guards": [{"id": g["id"], "name": g["name"], "state": g["state"], "why": g["why"], "times": g.get("times") or {}, "pending": g.get("revalidate_pending")} for g in guards],
         "decision": {"decision": d["decision"], "intended": d.get("intended"), "rule": d["rule"], "reason": d["reason"]},
         "recommendation_eligible": rec_ok, "ready_excluding_authorization": rd["ready_excluding_authorization"] and rec_ok, "blockers": blockers, "revalidate_at_release": rd["revalidate_at_release"],
         "production_eligible": False, "production_eligible_reason": "authorization record does not exist: no account can be production eligible",
         "conditional_ready": cond["ready_excluding_authorization"] and rec_ok, "group": grp, "earliest": earliest(f, hs["last_sent"], hu, now),
         "earliest_condition": "not before production authorization, complete send history, fresh 24-hour sources and send-time revalidation",
         "expected_behavior": behavior, "expected_outcome": outcome, "observable_vs_value": "Behavior is what product data can show (the next weekly scan). Business value (for example the team trusting one place for results) is not observable from product data and is never claimed.",
         "monitoring": "After a send, the next weekly scan at about +7 days checks the six items (action done, behavior changed, gap open, recommendation still relevant, Operating reached, reply or case); no causality is claimed. Adopting: deadline 28 days after the first confirmed Initial send, then the journey closes and monitoring goes on. Journeys are never reopened automatically."}
    if extra: r.update(extra)
    return r

def known_holds(L, now):
    out = []
    for aid, label in (("1645681", "Cumberland Insurance Group"), ("114340", "Justitiële ICT Organisatie (JIO)")):
        h = F.hold_state(aid); hs = H.history_for(L, aid, now); rp = F.reply_state(L, aid); fam = "adopting" if aid == "1645681" else "onboarding"
        plan = (F.PLAN_AD["accounts"] if fam == "adopting" else F.PLAN_ON["accounts"]).get(aid)
        f = F.facts_for(L, aid, fam, now, plan, entitlement={"state": "unverified", "why": "not verified"}); g = {x["id"]: x for x in guards_for(f, True, now)}
        out.append({"account_id": aid, "name": label, "family": fam, "board_hold_list": aid in F.HOLDS["holds"], "hold_record": F.OPS_HOLDS.get(aid), "hold_guard": g["hold"]["state"], "hold_why": g["hold"]["why"], "reply_guard": g["reply"]["state"], "reply_why": g["reply"]["why"],
                    "entitlement_guard": g["entitlement"]["state"], "entitlement_why": g["entitlement"]["why"], "history": {k: hs[k] for k in ("historical_verified", "historical_uncertain", "last_sent", "sent_dates")},
                    "finding": ("Hold is active (stated by Linh) but was missing from the board hold list; the ops hold record now blocks release. Gmail shows two proactive emails (16 and 23 Oct) and one automatic out-of-office reply, no human reply. Needs a date or source from Linh." if aid == "1645681" else
                                "Verified from the customer's reply of 23 Oct: busy with a release, asked for 3 to 4 weeks, Katalon confirmed the pause. The pause ran out on 20 Nov, so the hold guard passes, but the customer said AI and cloud features are restricted by policy, so the entitlement guard fails until the customer says otherwise. Two proactive emails went out one day apart (22 and 23 Oct), which broke the 7-day gap before the ledger existed.")})
    return out

def incb(L, now):
    r = BY["1016751"]; aid = "1016751"; st = F.SCOPE["accounts"][aid]
    return {"account_id": aid, "name": "INCB Turboself", "recommendation_eligible": False, "recommendation_outcome": r["outcome"], "reason": r.get("reason"), "gap_type": r["gap_type"], "feature_authorized": r.get("feature_authorized"),
            "core_entitlement": "Valid: Enterprise True Platform, stage %s, subscription ends %s." % (st["stage"], st["end"][:10]),
            "why_it_is_not_enough": "A valid core entitlement shows the account may use True Platform. It does not show that this specific recommendation fits the account: the advisor held it because the feature, its prerequisites or its package line are not verified.",
            "two_questions": {"recommendation_eligibility": "Is this the right next action for this account? No: held, no emails were built.", "release_eligibility": "May an approved email go out now? Not asked: it cannot be, because there is no approved email. It would also fail authorization, complete history and fresh 24-hour sources."},
            "history": H.history_for(L, aid, now)["sent_dates"], "next": "Admin-page check of package, feature and prerequisites; then the advisor can rebuild the record. Turboself got a usage recap on 27 Oct, so the earliest next proactive email is 3 Nov, after the 7-day gap."}

CONF = [
 {"agent": "Trigger", "input": "Weekly scan output (scan_adopting, step_check) and, by design, events such as seat changes", "decides": "Whether a journey opens; a repeated trigger never opens a second one", "output": "JOURNEY_OPENED with trigger identity, or TRIGGER_DUPLICATE", "when": "Only when a person runs the scan and the foundation; no scheduler or event listener",
  "depends": "Evidence scans, ledger", "stops_early": "Duplicate trigger; since this run, a deadline-closed journey is not reopened by a later scan (reopen_refused)", "history": "Trigger key, scan date, duplicates counter persisted",
  "gaps": ["No event-driven or scheduled trigger", "Onboarding and Adopting triggers come from different scans with no arbitration when an account could qualify for both"]},
 {"agent": "Guard", "input": "A facts dict of twelve sources with observation, ingestion, watermark and check times", "decides": "Pass, fail or unknown per guard; release only when all pass and nothing is pending revalidation", "output": "Twelve guard results with why, source and the four times", "when": "Inside every decision that would send",
  "depends": "Recipient, Evidence, history and hold sources", "stops_early": "Decision rules for closed, unconfirmed, suppressed and deadline run before the guards; the guards themselves always compute all twelve", "history": "DECISION events keep the pass, fail and unknown lists",
  "gaps": ["Guards run one after another in one function, not in parallel with Recipient and Evidence", "Reply, bounce and case-owner feeds are partial", "Revalidation at send time is specified but no feed exists to perform it"]},
 {"agent": "Recipient", "input": "Members, SFDC contacts, owners, cases and holds per account", "decides": "Layout, To, BCC, CC, leader, holds for the AM", "output": "A plan record per account without addresses in the ledger", "when": "On demand (build_recipient_plan.py); now also for the 99 Adopting accounts",
  "depends": "Portal export (23 Nov), SFDC reads (3 Dec)", "stops_early": "Excluded recipients, held renewal, no recipients", "history": "Plan files only; not in the ledger",
  "gaps": ["License assignment source is 11 days old", "Active renewal thread is unknown for every account", "Not re-run at send time"]},
 {"agent": "Evidence", "input": "Databricks, Salesforce and Gmail reads", "decides": "What the account did, with dates and a watermark", "output": "Scan files and a baseline stored on each recommendation", "when": "Weekly by hand",
  "depends": "Authorized connectors", "stops_early": "Insufficient evidence holds a follow-up", "history": "Baseline in RECOMMENDATION_RECORDED",
  "gaps": ["No scheduled collection", "Reply and send-history evidence is Gmail only for searched accounts"]},
 {"agent": "Planner", "input": "Evidence and the accepted transition rules", "decides": "Next communication, objective and journey rule", "output": "Versioned recommendation, planned communications, decisions", "when": "Inside decide()",
  "depends": "Guards for release", "stops_early": "Close at the four-email limit or the 28-day deadline; Hold on reply, case or hold", "history": "RECOMMENDATION_RECORDED, COMMUNICATION_PLANNED, DECISION",
  "gaps": ["Decision precedence is encoded as rule order, not as an explicit precedence list: case and reply come first inside the transition rules, but consolidated account email versus seat email has no arbitration", "Onboarding emails are planned but not rendered in the ledger"]},
 {"agent": "Content", "input": "A planned communication and the recommendation", "decides": "The English text and its semantic checks", "output": "Content hash only", "when": "After the plan", "depends": "Planner", "stops_early": "Content checks failing means no email is built", "history": "COMMUNICATION_RENDERED (hash)",
  "gaps": ["Six locales wait for qualified linguistic review", "Onboarding content is not rendered into the ledger yet"]},
 {"agent": "Release", "input": "A decision, the guards and an authorization", "decides": "Whether a send may start", "output": "SEND_BLOCKED, or SEND_INTENT then SEND_CONFIRMED or SEND_FAILED", "when": "Only through ops_engine.send", "depends": "Guard, Content, delivery channel", "stops_early": "Any guard not pass, shadow mode, no authorization",
  "history": "Two-phase send, atomic reservation under a file lock, reconciliation of unconfirmed intents", "gaps": ["No delivery channel and no provider lookup exist (by design); reconcile() takes a lookup function that is not connected"]},
 {"agent": "Monitor", "input": "A baseline and a later snapshot", "decides": "Six checks before every follow-up; no causality", "output": "OUTCOME_OBSERVED with a class", "when": "Called inside decide() when a snapshot is supplied; no wake-up",
  "depends": "Evidence", "stops_early": "Not assessable or stale evidence holds the follow-up", "history": "OUTCOME_OBSERVED per step; monitoring continues after a close",
  "gaps": ["No wake-up: nothing runs 7 days after a send unless a person runs the scan", "No real post-send snapshot exists yet, so every real result is 'not assessable'"]}]
CONF_CROSS = [
 {"item": "Parallel Guard, Recipient and Evidence evaluation", "status": "Gap", "detail": "The three read independent sources and have no ordering dependency, so they can run in parallel, but the code runs them one after another (recipient plan and scans are prebuilt files, then guards run in one function)."},
 {"item": "Decision precedence", "status": "Partial", "detail": "Order in decide(): closed, unconfirmed send, suppressed, deadline, no record, gap changed, journey rules (reply, hold, case, caps), then release guards. Customer case and reply come before any email. Account email versus seat email precedence is not implemented."},
 {"item": "Monitor wake-up", "status": "Gap", "detail": "Nothing wakes the Monitor after a send. A scheduled run at +7 days, and at the deadline, is needed; it is a scheduler dependency, not a logic gap."}]

def run():
    now = F.utcnow(); L = OL.Ledger(OL.REAL, "real")
    imp = H.run(L)
    acc_ad = OF.build_real(L, now, full=True)
    on_ids = onboarding_ready(); on = build_onboarding(L, now, on_ids)
    # ---- rows
    rows = []
    for aid, a in acc_ad.items():
        r = BY[aid]; jid = a["journey_id"]; plan = F.PLAN_AD["accounts"].get(aid); f = OF.real_facts(L, aid, now); rec_ok = a["outcome"] == "Ready to recommend"
        gd = guards_for(f, rec_ok, now); d = E.decide(L, jid, now, f, None, None, 0, mode="shadow") if rec_ok else {"decision": "Hold", "intended": None, "rule": "HOLD_NOT_READY", "reason": "recommendation is not ready: " + (r.get("reason") or r["outcome"])}
        c = r["continuity"]
        rows.append(row_of(aid, "adopting", a["account"], F.SCOPE["accounts"][aid]["stage"], jid, c.get("recommended_action") or r["outcome"], f, d, gd, plan, rec_ok, now, c.get("expected_adoption_behavior") or r.get("expected_behavior"), c.get("expected_outcome"), {"gap_type": r["gap_type"]}))
    for aid, o in on.items():
        plan = F.PLAN_ON["accounts"].get(aid); gd = guards_for(o["facts"], True, now); c = o["ctx"]["emails"][0]
        rows.append(row_of(aid, "onboarding", ACC[aid]["name"], F.SCOPE["accounts"][aid]["stage"], o["jid"], "Milestone %d: steps %s (%s)" % (o["target"], o["steps"], o["sub"]), o["facts"], o["decision"], gd, plan, True, now,
                           "the team completes steps %s of milestone %d, visible in the next weekly scan" % (o["steps"], o["target"]), "the team reaches milestone %d" % o["target"], {"gap_type": "ONBOARDING"}))
    # ---- four statuses, entitlement and history coverage per row
    for r in rows:
        aid = r["account_id"]
        if r["family"] == "adopting": er = EN.adopting_matrix(BY[aid]); ce = AE.content_status(BY[aid]); r["content_ready"] = ce[0]; r["content_note"] = ce[1] or "four English emails build complete from the validated record"
        else: er = on[aid]["ent_rows"]; r["content_ready"] = True; r["content_note"] = "route resolved: steps, videos and ownership rules; text is rendered at planning, not stored per account"
        es = EN.state_of(er, "recommended step" if r["family"] == "adopting" else "first-email step")
        r["entitlement"] = {"state": es["state"], "why": es["why"], "rows": [{k: v for k, v in x.items() if k in ("step", "action", "product", "class", "purchased_sku", "account_level", "user_level", "evidence", "state", "remaining", "ai_option")} for x in er]}
        r["statuses"] = {"recommendation_ready": bool(r["recommendation_eligible"]), "content_ready": bool(r["content_ready"]), "operational_ready_excluding_authorization": bool(r["ready_excluding_authorization"]), "production_eligible": False}
        hc = H.history_for(L, aid, now)["coverage"]; r["history"]["coverage"] = {k: hc.get(k) for k in ("state", "why", "mailbox_mails_upper_bound", "last_mail", "first_mail", "cc_only_threads", "scanned")}
    # ---- coverage of all 99 Adopting accounts (guards by source)
    cov = collections.defaultdict(lambda: collections.Counter()); n99 = 0; plan_sum = collections.Counter(); overlap = collections.Counter()
    ad_ids = [x["account_id"] for x in ADV["records"] if x.get("in_scope")]
    seen = collections.defaultdict(set)
    for p_ in (F.PLAN_AD["accounts"], F.PLAN_ON["accounts"]):
        for aid, p in p_.items():
            for e in (p.get("to") or []) + (p.get("bcc") or []) + (p.get("cc") or []):
                em = e.get("email") if isinstance(e, dict) else e
                if em and not em.lower().endswith("@katalon.com"): seen[em.lower()].add(aid)
    for aid in ad_ids:
        n99 += 1; p = F.PLAN_AD["accounts"].get(aid); f = F.facts_for(L, aid, "adopting", now, p, entitlement={"state": "not_needed" if BY[aid]["gap_type"] != "ACTIVITY_GAP" else ("verified" if BY[aid].get("feature_authorized") else "unverified"), "why": "advisor"})
        for g in guards_for(f, BY[aid]["outcome"] == "Ready to recommend", now): cov[g["id"]][g["state"]] += 1
        plan_sum["planned"] += 1; plan_sum["eligible_recipients"] += 1 if p.get("to") else 0; plan_sum["held_for_renewal"] += 1 if p.get("held_for_renewal") else 0; plan_sum["no_recipients"] += 1 if p.get("layout") == "no_recipients" else 0
        plan_sum["no_leader"] += 0 if p.get("leader") else 1; plan_sum["individual_layout"] += 1 if p.get("layout") == "individual" else 0; plan_sum["flagged_for_linh"] += 1 if p.get("flagged_for_linh") else 0
        plan_sum["in_onboarding_plan_too"] += 1 if aid in F.PLAN_ON["accounts"] else 0
        plan_sum["recipient_visible_in_another_account"] += 1 if any(len(seen[(e.get("email") if isinstance(e, dict) else e).lower()]) > 1 for e in (p.get("to") or []) + (p.get("bcc") or []) + (p.get("cc") or []) if (e.get("email") if isinstance(e, dict) else e) and not (e.get("email") if isinstance(e, dict) else e).lower().endswith("@katalon.com")) else 0
    lay = collections.Counter(F.PLAN_AD["accounts"][a].get("layout") for a in ad_ids)
    # ---- shortlist (proposed, not sent): recommendation ready, English, recipients eligible, not held, no open case, 7-day gap respected, only closable blockers
    def cand(r):
        if r["family"] == "adopting" and not r["recommendation_eligible"]: return False
        if not r["conditional_ready"] or r["decision"]["rule"] == "HISTORY_NO_BASELINE": return False
        return True
    cl = [r for r in rows if cand(r)]
    cl.sort(key=lambda r: (r["history"]["verified_countable"], r["family"] != "adopting", r["account_id"]))
    short = [r for r in cl if r["family"] == "adopting"][:5] + [r for r in cl if r["family"] == "onboarding"][:5]
    kh = known_holds(L, now); ic = incb(L, now)
    fam = {}
    for k in ("adopting", "onboarding"):
        rr = [r for r in rows if r["family"] == k]; fam[k] = {"accounts": len(rr), "decisions": dict(collections.Counter("%s %s" % (r["decision"]["decision"], r["decision"]["rule"]) for r in rr)), "groups": dict(collections.Counter(r["group"] for r in rr)),
                                                           "ready_excluding_authorization": sum(1 for r in rr if r["ready_excluding_authorization"]), "conditional_ready": sum(1 for r in rr if r["conditional_ready"]), "production_eligible": sum(1 for r in rr if r["production_eligible"])}
    gcov = {k: {"name": dict(G.GUARDS)[k], **dict(v)} for k, v in cov.items()}
    res = {"date": now[:10], "evaluated_at": now, "mode": "shadow", "nothing_sent": True, "authorization": "absent: data/production_authorization.json does not exist", "business_decisions": {"production_sending": "not authorized", "adopting_deadline": "28 calendar days from the first confirmed Initial Email send", "adopting_max_proactive": 4,
           "onboarding_limits": "unchanged (journey_transitions.json)", "after_deadline": "close the journey, keep monitoring, never reopen automatically", "language": "English only; six locales await qualified linguistic review"},
           "history": {"imported_messages": sum(1 for e in L.events if e["type"] == "HISTORICAL_SEND"), "verified": sum(1 for e in L.events if e["type"] == "HISTORICAL_SEND" and e["data"]["verification"] == "verified"), "uncertain": sum(1 for e in L.events if e["type"] == "HISTORICAL_SEND" and e["data"]["verification"] != "verified"),
                       "expected_manual_onboarding_emails": 248, "not_imported": 248 - 3, "reason_not_imported": "Messages are not imported one by one any more: the domain scan dates every hit from its message id (no per-message read). The 8 imported messages are the type-verified ones; scan hits are an upper bound on proactive mail.", "duplicates_skipped_on_rerun": imp["duplicates_skipped"], "searched_without_result": imp["searched_without_result"], "blind_spots": imp["blind_spots"],
                       "release_blocker": "Counted channels are not confirmed and Onboarding mailbox history is not yet scanned, so the cross-journey cap guard stays unknown for every account", "signals": [e["data"]["kind"] for e in L.events if e["type"] == "SIGNAL" and e["family"] == "historical"]},
           "sources": F.sources(now), "recipients": {"accounts": n99, "summary": dict(plan_sum), "layouts": dict(lay), "note": "same recipient rules as Onboarding; addresses are never written to the ledger or the board"},
           "guard_coverage_adopting_99": gcov, "families": fam, "known_holds": kh, "incb_turboself": ic, "conformance": RS.conformance({"content_ready_99": sum(1 for r in rows if r["family"] == "adopting" and r["content_ready"])}),
           "history_coverage": RS.history_coverage(L, now, ad_ids, sorted(F.PLAN_ON["accounts"])),
           "dependency_register": RS.dependency_register({"cases_waiting": sum(1 for r in rows if (r["decision"].get("rule") or "") in ("HOLD", "CASE_WAITING_FOR_KATALON") or any(g["id"] == "case" and g["state"] == "fail" for g in r["guards"])), "ent_verified_on": sum(1 for r in rows if r["family"] == "onboarding" and r["entitlement"]["state"] == "verified"), "ent_unverified_on": sum(1 for r in rows if r["family"] == "onboarding" and r["entitlement"]["state"] != "verified")}),
           "statuses_by_family": {k: {"recommendation_ready": sum(1 for r in rows if r["family"] == k and r["statuses"]["recommendation_ready"]), "content_ready": sum(1 for r in rows if r["family"] == k and r["statuses"]["content_ready"]), "operational_ready_excluding_authorization": sum(1 for r in rows if r["family"] == k and r["statuses"]["operational_ready_excluding_authorization"]), "production_eligible": 0, "accounts": sum(1 for r in rows if r["family"] == k)} for k in ("adopting", "onboarding")},
           "entitlement_summary": {k: dict(collections.Counter(r["entitlement"]["state"] for r in rows if r["family"] == k)) for k in ("adopting", "onboarding")},
           "pilot_reviews": RS.pilot_reviews(rows, F, BY, F.PLAN_AD),
           "shortlist": [{k: r[k] for k in ("account_id", "family", "name", "stage", "recommendation", "group", "earliest", "blockers")} | {"must_clear": ["production authorization", "complete send history", "fresh 24-hour sources", "send-time revalidation of reply, case, hold, opt-out and entitlement"], "history_items": r["history"]["items"]} for r in short],
           "shortlist_note": "Proposed, English only, nothing sent. Ranked by fewest earlier proactive emails, then Adopting first. Candidates are conditional: they are ready only if the closable sources are refreshed and history is completed.",
           "rows": rows, "ledger": {"events": len(L.events), "journeys": len(L.journeys()), "chain_valid": L.verify(), "by_family": dict(collections.Counter(e["family"] for e in L.events)), "sends_confirmed": sum(1 for e in L.events if e["type"] == "SEND_CONFIRMED"),
                                    "historical_sends": sum(1 for e in L.events if e["type"] == "HISTORICAL_SEND")}}
    json.dump(res, open(os.path.join(OUT, "prepilot_acceptance.json"), "w"), indent=1, ensure_ascii=False)
    return res
if __name__ == "__main__":
    r = run(); print(json.dumps({"ledger": r["ledger"], "families": r["families"], "shortlist": len(r["shortlist"])}, indent=1)[:2500])
