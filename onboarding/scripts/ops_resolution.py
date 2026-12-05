#!/usr/bin/env python3
"""Builders for the dependency-resolution report (Linh, 4 Dec 2026): history coverage per rule, design-based conformance, dependency register and pilot candidate reviews.
Pure functions over the rows and facts produced by ops_prepilot. No address leaves this module: recipients appear only as counts and roles."""
import collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ops_history as H
import ops_entitlement as EN
import ops_guards as G

def history_coverage(L, now, ad_ids, on_ids):
    cls = collections.Counter(); ub = collections.Counter(); shared = []; nodom = []; pressure = []; cc = 0; bulk = 0
    for a in ad_ids:
        c = H.coverage(a, now); cls[c["state"]] += 1
        if c["state"] == "complete_mailbox":
            ub[c["mailbox_mails_upper_bound"]] += 1; cc += c["cc_only_threads"]; bulk += c["bulk_survey_threads"]
            if c["mailbox_mails_upper_bound"] >= 3: pressure.append({"account_id": a, "mails": c["mailbox_mails_upper_bound"], "last_mail": (c["last_mail"] or "")[:10]})
        elif c.get("shared_domains"): shared.append(a)
        else: nodom.append(a)
    conf = G.CFG["history"]
    sim = collections.Counter()
    H.CHAN["counted_channels_confirmed"] = True
    try:
        import ops_facts as F
        for a in ad_ids:
            h = H.history_for(L, a, now); hh = dict(h, as_of=h["complete_through"])
            sim["cap_would_pass_readiness"] += 1 if (h["complete_through"] and h["total_sent"] < 6 and (not h["last_sent"] or (G.D(now) - G.D(h["last_sent"])).days >= 7)) else 0
    finally: H.CHAN["counted_channels_confirmed"] = False
    return {
        "method": "Gmail search by member domain (to: or cc:), five batched queries for 134 domains of 99 accounts; send time derived from the message id (id >> 20 = milliseconds), checked on 5 messages within 3 seconds; window scan 20 Nov to 4 Dec for recipient gap. No per-message read was needed.",
        "per_message_reads_avoided": "104 hits dated without opening a message; only 5 were read to validate the method",
        "rules": [
            {"rule": "Journey-level cap (4 proactive per Adopting journey)", "needs": "Confirmed sends of this journey", "source": "Real ledger", "coverage": "Complete", "evidence": "No send has ever been confirmed in the ledger; counters start at 0 and read SEND_CONFIRMED only", "remaining": "None"},
            {"rule": "Account-level history (6 proactive over the account's life)", "needs": "Every proactive email to the account, any journey, any year", "source": "Gmail sent mail by member domain, plus ledger",
             "coverage": "Complete for the mailbox on %d of %d Adopting accounts; %d uncertain (%d shared domain, %d no domain). Onboarding: not yet scanned (239 accounts, about 10 batched queries, existing access)" % (cls["complete_mailbox"], len(ad_ids), cls["uncertain"], len(shared), len(nodom)),
             "evidence": "Mail counts are an upper bound: a hit may be a support reply or an invitation; type was not read", "remaining": "Linh confirms which channels count (mailbox only, or also Account Manager and Mandrill mail, which no authorized source shows)"},
            {"rule": "Recipient-level rolling frequency (7 days)", "needs": "Last proactive mail per recipient", "source": "Window scan of the mailbox, ledger hashed recipient references",
             "coverage": "Complete for the mailbox for every account at 4 Dec: no proactive mail left the mailbox from 20 Nov to 4 Dec (one support reply is not proactive), so every recipient has been quiet at least 14 days", "evidence": "gmail_window_scan_2026-12-04.json, message 1a234241aff6c54b dated 2 Dec 00:25 UTC from its id", "remaining": "Re-run the window scan at release; recipients on other channels are not visible"},
            {"rule": "Cross-journey overlap", "needs": "All open journeys of one account", "source": "Real ledger", "coverage": "Complete", "evidence": "One leading journey per account (arbitration); the others hold with ARBITRATION_NOT_LEAD", "remaining": "None"},
            {"rule": "cc-only visibility", "needs": "Threads where the account's domain appears only in cc", "source": "Gmail", "coverage": "Counted, not attributed: %d cc-only threads across complete accounts" % cc, "evidence": "A cc is cross-account visibility, not mail to the account; it is never added to the account's count", "remaining": "None"}],
        "adopting_accounts": {"complete_mailbox": cls["complete_mailbox"], "uncertain": cls["uncertain"], "uncertain_shared_domain": shared, "uncertain_no_domain": nodom, "mailbox_mail_counts": {str(k): v for k, v in sorted(ub.items())},
                              "highest_counts": sorted(pressure, key=lambda x: -x["mails"]), "bulk_survey_threads_2023_excluded": bulk},
        "counted_channels": {"confirmed": bool(conf["counted_channels_confirmed"]), "assumed": conf["counted_channels"], "pending": conf["excluded_channels_pending_confirmation"], "effect": "The cap guard stays unknown on every account until Linh confirms; no blocker was removed without it"},
        "if_confirmed": {"adopting_accounts_cap_guard_would_pass_readiness": sim["cap_would_pass_readiness"], "of": len(ad_ids), "note": "simulation only; the flag in programs/ops_guards.json is unchanged"}}

def conformance(counts):
    S = lambda agent, status, impl, gap, note=None: {"agent": agent, "status": status, "implemented": impl, "gap": gap, "note": note}
    agents = [
        S("1 Trigger", "Partly", "Weekly scans open journeys once per trigger key; a repeated trigger opens nothing; a deadline-closed Adopting journey is never reopened.", "Scheduled scan and seat or SKU events are run by hand. Migration eligibility and the six trigger events are open business decisions in the design.", "No scheduler is introduced: automation stays off."),
        S("2 Guard", "Implemented", "guard_assess returns Suppress, Close or Hold with a reason for lifecycle, communication hold, open case with its status, and human reply. Case status is now read from SFDC.", "Reply feed covers the onboarding mailbox only. Re-run on reply or case change depends on the Monitor wake, which has no scheduler."),
        S("3 Recipient", "Implemented", "recipient_assess returns Suppress for opt-out or bounce and Hold for renewal or no recipient; a recipient-level 7-day gap is now checked from hashed references.", "Licence assignment source is 11 days old; visibility policy and cross-account checks rely on the plan files."),
        S("4 Evidence", "Implemented", "evidence_assess holds late data using source watermarks; history now comes from the send log plus the Gmail scan.", "Usage watermark expires on 6 Dec; evidence is weekly."),
        S("5 Planner", "Implemented, confirm", "Waits for all three assessments, applies the seven-step precedence, records the outcome, the agent that produced it and every other finding. One leading journey per account (arbitration).", "Two readings of the design need Linh's confirmation: early stops are aggregated after all assessments return (not by skipping them), and Suppress is produced by Guard or Recipient and only recorded by the Planner.", "Contract clarification on page 4 of the design."),
        S("6 Content", "Unchanged", "English only; four-email Adopting sequences build for %d of 99 accounts." % counts["content_ready_99"], "Email length limit is an open business decision in the design; six locales wait for linguistic review."),
        S("7 Release", "Implemented", "Twelve guards, authorization, two-phase send, the only send path is ops_engine.send, recipient references recorded on confirmation.", "No delivery channel by design; nothing can send."),
        S("8 Monitor", "Implemented, no scheduler", "wake_reasons covers the four conditions (7 days per recipient, new evidence, reply or case or hold change, deadline); record_wakes writes each wake once.", "Nothing calls it by itself. No send has happened, so outcome tracking has no real data.")]
    cross = [
        {"item": "Guard, Recipient and Evidence in parallel", "type": "Execution optimization", "status": "Not introduced, deliberately", "detail": "The three are independent pure functions; the test runs them in all six orders with one identical result. Running them one after another costs milliseconds and avoids concurrent ledger access, so correctness does not need parallelism."},
        {"item": "Planner waits for all three", "type": "Functional", "status": "Implemented", "detail": "Every run evaluates all three before the aggregation picks the outcome."},
        {"item": "Rule precedence", "type": "Functional", "status": "Implemented", "detail": "Lifecycle and suppression, case, reply, recipients, data freshness, progress, limits. Case now ranks before reply (it did not before). A same-rank finding keeps the accepted rule code."},
        {"item": "Account-level versus individual journeys", "type": "Functional", "status": "Implemented", "detail": "One leading journey per account by stage; an account-level journey beats an individual one; others hold and are reconsidered when the lead closes."},
        {"item": "Persistent decision history", "type": "Functional", "status": "Implemented", "detail": "Every DECISION keeps its trace, evidence watermark and reply, case and hold snapshot."},
        {"item": "Monitor wake-up", "type": "Functional", "status": "Logic implemented, trigger missing", "detail": "The conditions are code and tested. Calling them on a schedule is a scheduler decision; automation stays disabled."}]
    return {"basis": "Technical design and requirements, 4 Dec 2026 (supplied PDF, 5 pages), checked against the code", "agents": agents, "cross": cross}

def dependency_register(c):
    D = lambda dep, aff, st, ev, rem, own: {"dependency": dep, "affected": aff, "status": st, "evidence": ev, "remaining": rem, "owner": own}
    return [
        D("Send history: Adopting mailbox coverage", "99 Adopting; 93 complete, 6 uncertain", "Resolved for 93, partly for 6", "Domain scan: 134 domains, 104 dated hits, 65 domains with no mail", "Attribute shared-domain mail for 5 accounts and find a contact domain for 1 (existing Gmail access)", "Claude, no new permission"),
        D("Send history: Onboarding mailbox coverage", "239 Onboarding", "Resolvable, not yet run", "Same method works; 288 domains need about 10 batched queries", "Run the batch scan and record counts", "Claude, existing Gmail access"),
        D("Counted communication channels", "All accounts", "Needs a decision", "Account Manager mail, Mandrill and support-tool mail are not visible to any authorized source", "Confirm that the caps count only mail sent from the onboarding and amelia mailbox, or name the other channels and how to read them", "Linh"),
        D("Reply feed", "99 Adopting; 91 clear, 3 held, 5 unknown", "Resolved for the mailbox", "Inbound scan by member domain, 134 domains, 37 hits dated from message ids", "Read the 3 held accounts' customer messages; scan Onboarding domains; AM and support mailboxes are not visible", "Claude (existing Gmail access); Linh for the 3 messages"),
        D("Recipient 7-day gap", "All accounts", "Resolved for the mailbox at 4 Dec", "Window scan 20 Nov to 4 Dec: no proactive mail; one support reply on 2 Dec", "Re-run at release", "Claude"),
        D("Support-case status and owner", "%d in-scope accounts with a case waiting for Katalon" % c["cases_waiting"], "Resolved", "SFDC Status and record type read on 4 Dec; waiting, parked and non-support cases separated", "Confirm that Pending on a ticket is Katalon-side; re-read at release", "Linh (one word), Claude"),
        D("Communication holds register", "Cumberland (internal), JIO (customer, expired)", "Resolved as record; two items need Linh", "data/ops_holds.json with type, source, reason, owner, dates, review rule", "Give Cumberland an effective date and review date; review JIO's expired hold. JIO AI and cloud restriction stays as a separate constraint", "Linh"),
        D("Entitlement: core purchased capabilities", "%d of 239 Onboarding verified at account level" % c["ent_verified_on"], "Resolved for core steps", "SKU, True Platform licence type, subscription and admin membership per step", "Admin-page check at send time (the guard keeps it pending revalidation)", "Claude at release"),
        D("Entitlement: add-ons, AI and admin settings", "%d Onboarding and 7 Adopting feature accounts" % c["ent_unverified_on"], "Needs admin-page read", "Warehouse can miss add-ons; AI is an organisation setting", "Read the admin page for the exact line before the step is suggested", "Account admin page via Chrome, or Linh"),
        D("Licence assignment freshness (24 hours)", "All", "Needs refresh at release", "Portal export is 11 days old", "Refresh from dim_license_allocation through the Databricks connector just before release", "Claude at release"),
        D("Lifecycle and subscription freshness (24 hours)", "All", "Needs refresh at release", "Scope file has a date and no watermark", "Same refresh at release", "Claude at release"),
        D("Usage evidence watermark", "All", "Expires 6 Dec 23:59", "Watermark 29 Nov, limit 7 days", "Run the weekly scan after Sunday 6 Dec", "Claude"),
        D("Recipient eligibility and opt-out at send time", "All", "Needs send-time check", "SFDC flags read 3 Dec; Gmail bounces not read", "Read HasOptedOutOfEmail and bounces within 30 minutes of release", "Claude at release"),
        D("Production authorization", "All", "Not given, by design", "No authorization record exists", "Explicit authorization from Linh", "Linh"),
        D("Language for non-English accounts", "Accounts with a non-English preference", "Awaiting review", "Six locales are machine-drafted", "Qualified linguistic review", "Linh / reviewers"),
        D("Scheduler for scans and wake-ups", "All", "Not built, automation off", "Monitor logic exists; nothing calls it", "Decide whether to schedule scans and wake-ups after the pilot", "Linh")]

def pilot_reviews(rows, F, BY, plan_ad):
    import csv
    adm = EN.ADMIN; out = []
    mem = collections.defaultdict(list)
    for r in csv.DictReader(open(os.path.join(F.R, "data", "members", "members.csv"), encoding="utf-8")): mem[r["account_id"]].append(r)
    R = {r["account_id"]: r for r in rows if r["family"] == "adopting"}
    why = {"101004": "Four licensed users have never done a counted action while results are uploaded from Studio. This is the cleanest first-action test: nothing earlier to confuse the result.",
           "102328": "Five users were active earlier and none in the last four weeks. It tests whether a reminder brings people back, which is a different behavior from a first action.",
           "1041884": "Five users have never started and the account also has a manual-testing feature fit. It tests the first action with a clear next feature after it.",
           "1250251": "Two users are close to the weekly mark and 677 results are uploaded. The smallest ask, a few more saved actions, gives the quickest readable result."}
    risks = {"101004": ["Renewal thread unknown for every account: confirm with the AM before release."],
             "102328": ["Recipient layout is BCC to separate visibility between users; the portal could not read project roles for 7 members, so who can act is uncertain.", "English only is authorized; the account's preferred language is not known."],
             "1041884": ["The leader is the account admin by fallback, not a senior role, so the decision-maker may not see the email.", "English only is authorized; the account's preferred language is not known."],
             "1250251": ["One personal-domain address is flagged for Linh and must be confirmed or dropped before release.", "BCC layout hides recipients from each other."]}
    for aid in ("101004", "102328", "1041884", "1250251"):
        r = R[aid]; b = BY[aid]; p = plan_ad["accounts"][aid]; ms = mem.get(aid, [])
        em = lambda k: [e.get("email") if isinstance(e, dict) else e for e in (p.get(k) or [])]
        recips = {a.lower() for k in ("to", "cc", "bcc") for a in em(k) if a}
        cov = r["history"].get("coverage") or {}
        out.append({"account_id": aid, "name": r["name"], "family": "adopting", "gap_type": b["gap_type"], "stage": r["stage"], "sku": r["sku"], "expiry": r["expiry"],
            "evidence": (b.get("facts") or [])[:3] + ["workflow: " + str(b.get("workflow")), "roles not used: " + ", ".join(b.get("roles_not_used") or [])],
            "recommendation": b.get("reason"), "recommendation_kind": b.get("recommendation_kind"),
            "recipient_plan": {"layout": p.get("layout"), "to": len(em("to")), "cc": len(em("cc")), "bcc": len(em("bcc")), "leader_source": (p.get("leader") or {}).get("leader_source"), "excluded": len(p.get("excluded") or []), "flagged_for_linh": len(p.get("flagged_for_linh") or []),
                               "members_known": len(ms), "admins_known": sum(1 for m in ms if m.get("is_admin") == "1"), "admins_in_plan": len([a for a in recips if a in adm.get(aid, set())]), "renewal_thread": "unknown"},
            "history": {"mailbox_state": cov.get("state"), "mailbox_mails": cov.get("mailbox_mails_upper_bound"), "ledger_sends": 0, "last_mail": cov.get("last_mail"), "reading": "No earlier proactive mail from the mailbox, so the first email is a clean test"},
            "guards": [{"id": g["id"], "state": g["state"], "why": g["why"][:170]} for g in r["guards"]], "decision": r["decision"], "statuses": r.get("statuses"),
            "expected_behavior": r["expected_behavior"], "expected_outcome": r["expected_outcome"],
            "monitoring": "Next weekly scan about 7 days after the send: counted actions by the baseline cohort, newly qualified members, reply or case. A wake fires on a reply, a case change, new evidence or after 7 days. The journey closes 28 days after the first confirmed send; no causality is claimed.",
            "why_suitable": why[aid], "risks": risks[aid], "must_clear": ["production authorization", "channel confirmation", "24-hour sources refreshed", "send-time check of reply, case, hold, opt-out, entitlement"]})
    return out
