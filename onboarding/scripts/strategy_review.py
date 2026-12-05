"""Customer Strategy Review materials (read-only, shadow). Consumes existing evidence; changes no engine rule, threshold or email template.
Writes out/latest/strategy_review.json, strategy_review.html and docs/strategy_review.md (aggregate only)."""
import json, os, re, html, collections, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strategy_engine as E
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); LAT = os.path.join(ROOT, "out", "latest")
J = lambda *p: json.load(open(os.path.join(ROOT, *p)))
S = J("out", "latest", "strategy_portfolio.json"); R = {x["account_id"]: x for x in S["rows"]}
ACC = J("data", "accounts.json"); PROF = J("data", "account_profile.json"); SC = J("out", "latest", "step_check.json")
AD = J("out", "latest", "scan_adopting.json")["accounts"]; EX = J("out", "latest", "scan_executions.json")["accounts"]; WK = J("out", "latest", "scan_weeks.json")["accounts"]
OPA = J("out", "latest", "scan_operating_activity.json")["accounts"]; LIB = J("programs", "strategy_library.json")["strategies"]; MODEL = J("programs", "model.json")
WORD = J("programs", "customer_wording.json"); CAPAV = {c["id"]: c for c in J("out", "latest", "capability_availability.json")["capabilities"]}
AUD = J("out", "latest", "strategy_audit.json"); GS = J("data", "history", "gmail_sent_2026-12-04.json")["messages"]; IB = J("data", "history", "gmail_inbox_scan_adopting_2026-12-04.json")
SI = J("out", "latest", "support_issues.json")["accounts"]; DOM = J("data", "history", "adopting_account_domains_2026-12-04.json")["domains_by_account"]
NAMED = ["116473", "167701", "629950", "41024", "208764", "115847", "1589078", "1662617", "1666336", "1290458", "1720444", "1695391"]
WF = {"execution": "Test execution", "authoring": "Test authoring", "review": "Results review", "ai": "AI-assisted work", "coverage": "Coverage and traceability", "release": "Release review", "failure": "Failure investigation", "environment": "Execution environments"}
WL = {"W0": "unknown, no evidence either way", "W1": "weak or occasional evidence", "W2": "established use", "W3": "deep, repeated use"}
AS_WF = {"AS01": "authoring", "AS02": "execution", "AS03": "authoring", "AS04": "review", "AS05": "failure", "AS06": "coverage", "AS07": "release", "AS08": "ai", "AS09": "ai", "AS10": "environment"}
TXT = lambda h: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(h or ""))).strip()
NOADDR = lambda s: re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "[address hidden]", s or "")
def nm(a): return (R.get(a, {}).get("account") or {}).get("name") or ACC.get(a, {}).get("name") or a
def members(a):
    ms = (PROF.get(a) or {}).get("members") or []; roles = collections.Counter(); lic = collections.Counter(); admins = 0
    for m in ms:
        roles[m.get("account_role") or "unknown"] += 1
        t = (m.get("licence_status") or {}); tp = t.get("true_platform") or "unknown"; lic[tp if tp in ("none", "unknown") else "licensed (%s)" % tp] += 1
        if "Admin" in (m.get("account_role") or ""): admins += 1
    return {"members": len(ms), "account_roles": dict(roles), "admins": admins, "true_platform_licence_status": dict(lic), "note": "per-user licence status is from the warehouse and portal; some rows say pending data-team confirmation, so seat assignment is not verified"}
def steps_plain(a):
    pl = "true_manual" if E.program_of(a) == "tm" else "true_automation"; out = []
    for k, v in (SC.get(a, {}).get("steps") or {}).items():
        d = (MODEL[pl].get(k) or {}).get("do") or k
        out.append({"step": k, "what": TXT(d)[:110], "status": v["status"], "evidence": v["evidence"][:200]})
    return out
def sent_history(a):
    ms = [m for m in GS if m.get("account_id") == a]; hits = [h for d in DOM.get(a, []) for h in (IB.get("hits") or {}).get(d, [])]
    return {"emails_sent_by_this_programme": len(ms), "last_sent": max([m["sent_ts"][:10] for m in ms], default=None), "kinds": sorted({m.get("objective") for m in ms if m.get("objective")}), "inbound_messages_from_account_domains_found": len(hits), "limit": "Mail from other mailboxes, Mandrill or an AM is not in this mailbox"}
def support(a):
    s = SI.get(a)
    return {"scanned": bool(s), "open_cases": (s or {}).get("groups"), "may_block_outreach": bool(s and (s.get("may_block_auto") or s.get("may_block_before_cap") or s.get("may_block_issue"))), "note": None if s else "Adopting accounts are outside the support scan scope (Not Started and Onboarding only): open cases are unknown, not absent"}
def usage(a):
    u = AD.get(a) or {}; us = u.get("us") or [None] * 5
    return {"licensed": us[0], "best_weekly_qualified_users_4w": us[1], "qualified_users_now": us[2], "close_to_qualifying": us[3], "licensed_with_no_counted_action_4w": us[4], "weekly_active_users_12w": u.get("u"), "weekly_counted_actions_12w": u.get("t"), "actions_by_type_ai_suite_create_edit_run_report_dash": u.get("a")}
def runs(a):
    u = AD.get(a) or {}; rm = u.get("rm") or {}; e = EX.get(a)
    return {"runs_12w": {"manual_started_in_true_platform": rm.get("m"), "automated_started_in_true_platform": rm.get("a"), "uploaded_from_studio_or_runtime_engine": rm.get("up"), "testcloud": rm.get("tc"), "local_agent": rm.get("la")}, "executions": ({k: e.get(k) for k in ("total_12w", "passed", "failed", "error", "skipped", "incomplete_or_not_run", "unknown", "total_4w", "failed_or_error_4w", "last_execution", "integrity")} if e else None), "weekly_result_series_12w": (u.get("pr") or {}).get("s"), "weeks_with_results_of_12": sum(1 for x in ((u.get("pr") or {}).get("s") or []) if x), "weeks_with_counted_actions_of_12": sum(1 for x in (u.get("t") or []) if x)}
def facts(a):
    r = R[a]; buckets = {"observed": [], "supported_inference": [], "hypothesis": [], "unknown": []}
    for o in r["profile"]:
        (buckets["observed"] if o["class"] == "Observed Fact" else buckets["unknown"]).append({"id": o["id"], "claim": o["claim"][:230], "source": o["source"][:80], "window": o["window"]})
    for x in r.get("unknown") or []: buckets["unknown"].append({"claim": x})
    buckets["supported_inference"] = [{"claim": "Existing workflow level %s for %s: %s" % (r["workflows"][k], WF[k], WL[r["workflows"][k]])} for k in WF if r["workflows"][k] != "W0"]
    buckets["hypothesis"] = [{"claim": "No hypothesis about customer need is stated. The engine holds no confirmed customer need for this account, so none is invented.", "status": "none"}]
    return buckets
# ------------------------------------------------------------------ 1 participation
KINDS = {"activation": ("inactive users", "Licensed users with no counted action in 4 weeks do one first saved action in an existing workflow.", "Their first counted action; the number of licensed users with at least 1 counted action rises"),
         "dormant_usage": ("previously active users who stopped", "Users who were active earlier return to the workflow they used.", "Counted actions from those users resume in a later week"),
         "approaching_qualification": ("existing active users close to the weekly mark", "Users near 15 counted actions add a few more saved actions in the same week.", "The users reach 15 counted actions in one week (qualified)")}
def participation_rows():
    out = []
    for a, r in R.items():
        if not r["readiness"]["participation_ready"]: continue
        pp = r["participation"]; op = pp["opportunity"]; kd = KINDS[op["kind"]]; u = usage(a); sc = SC.get(a, {}); ac = r["account"]; mem = members(a)
        em = ((r.get("paths") or {}).get("success") or [{}])[0]; how = re.search(r"Recommended next step (.*?) How this could help", TXT(em.get("html")))
        zero = u["licensed_with_no_counted_action_4w"]; act = (u["licensed"] or 0) - (zero or 0)
        fam = [x["kind"] for x in pp["assessed"] if x["kind"] != op["kind"]]
        row = {"account_id": a, "account": ac["name"], "package": ac["sku"], "program": E.program_of(a), "seats_purchased": ac.get("purchased"), "seats_assigned": ac.get("licensed"), "activated_users": act, "activated_definition": "licensed users with at least one counted action in the 4-week window (account or portal activation itself is not observed)",
               "qualified_users": u["qualified_users_now"], "best_weekly_qualified_4w": u["best_weekly_qualified_users_4w"], "required_qualified_for_adopting": sc.get("need_adopting"), "required_qualified_for_operating": sc.get("need_operating"), "users_needed": sc.get("users_needed"),
               "gap_type": "Member Gap: %s" % op["kind"].replace("_", " "), "gap_evidence": op["evidence"], "also_assessed": fam, "target_population": "%d %s" % (op["affected"], kd[0]), "audience_note": op["audience"],
               "observed_roles": mem["account_roles"], "access_status": mem["true_platform_licence_status"], "existing_workflow": {WF[k]: r["workflows"][k] for k in WF if r["workflows"][k] != "W0"} or "none established", "recipient_basis": pp["recipient_basis"],
               "recommended_action": how.group(1) if how else "see the rendered participation email", "first_task": op["first_task"]["key"],
               "by_audience": {"administrators": ("%d of %d members hold an Account Admin role. No administrator-only action is assigned; the admin recipient is asked to share the step. Per-user activity is not joined to role in this data, so whether the inactive users are the admins themselves is unknown." % (mem["admins"], mem["members"])) if not op["admin_action"] else "Administrator action required.",
                               "inactive_users": "Target of the action: %d licensed users with no counted action." % zero if op["kind"] == "activation" else "Not the target of this action.",
                               "existing_active_users": "Target: %s" % kd[0] if op["kind"] in ("approaching_qualification", "dormant_usage") else "Not the target. An active user doing another feature action does not close this gap.",
                               "team_leads": "Not observed as a role in the data; the lead is addressed only through the recipient. Project roles per user are unknown."},
               "why_it_addresses_the_gap": "The gap is %s. The action asks %s to do one saved action that counts toward the weekly mark." % (op["kind"].replace("_", " "), kd[0]),
               "closes_gap_alone": op["closes_gap_alone"], "gap_closure_check": ("Closing needs %s more qualified users; this action targets %s users, so it %s the gap alone." % (sc.get("users_needed"), op["affected"], "can close" if op["closes_gap_alone"] else "cannot close")) if sc.get("users_needed") is not None else "required users unknown",
               "expected_change_in_behaviour": kd[1], "evidence_to_confirm_success": kd[2] + ". Counted actions are read from the warehouse; an email open or reply is not evidence.", "intervention": r["intervention"], "content_ready": r["readiness"]["content_ready"]}
        out.append(row)
    return out
# ------------------------------------------------------------------ 3 strategy comparison
def strat_cell(a, c):
    r = R[a]; s = c["strategy"]; lib = LIB[s]; wfk = AS_WF[s]; lv = r["workflows"][wfk]; first = lib["steps"][sorted(lib["steps"])[0]]
    reasons = c.get("reasons") or []; gates = c.get("gates") or {}; unk = [k for k, v in gates.items() if v != "pass"]
    miss_t = [x for x in reasons if "unknown" in x or "no signal" in x or "not observable" in x or "missing" in x]
    v = {"eligible": "Suitable: every engine gate passes", "verify": "Requires investigation: evidence is missing, not disproved", "excluded": "Unsuitable or not applicable", "complete": "Already complete: no further step"}.get(c["status"], c["status"])
    cause = "Missing telemetry, not lack of need" if c["status"] == "verify" else "Evidence points to no fit" if c["status"] == "excluded" else "Customer need is not confirmed: no customer-stated need is available" if c["status"] == "eligible" else "n/a"
    feats = sorted({k for st in lib["steps"].values() for cp in [(st.get("bundle") or {}).get(E.program_of(a))] if cp for k in [cp]}) 
    return {"strategy": s, "name": lib["name"], "verdict": v, "decision_status": c["status"], "relevant_evidence": (c.get("entry_condition") or {}).get("why") or "no entry-condition evidence", "entry_condition": (c.get("entry_condition") or {}).get("state"),
            "potential_outcome": first["rationale"] + " → " + lib["steps"][sorted(lib["steps"])[-1]]["rationale"], "capability_maturity": "%s: %s %s" % (WF[wfk], lv, WL[lv]), "step_states": c.get("step_states"),
            "candidate_features": c.get("capability_refs"), "bundles": feats or None, "missing_prerequisites": [x for x in reasons if "prerequisite" in x] or ("none recorded" if "technical_prerequisites" not in unk else "unknown"),
            "availability_and_entitlement": {"engine_gates_not_passing": {k: gates[k] for k in unk}, "capability_availability_register": {x: CAPAV[x]["current_availability"] for x in (c.get("capability_refs") or []) if x in CAPAV}, "account_level_entitlement": "not verified: admin page not read", "user_level_entitlement": "not verified: checked per recipient at send time"},
            "reasons": reasons, "missing_vs_need": cause, "why": "%s. %s" % (v, "; ".join(reasons[:2]) if reasons else "")}
def strategies(a):
    r = R[a]; cands = r.get("candidates") or []
    if not cands: return {"evaluated": False, "why": "No strategy was evaluated: %s" % (r.get("need_reason") or r.get("outcome_reason")), "cells": []}
    return {"evaluated": True, "cells": [strat_cell(a, c) for c in cands], "selected": (r.get("capability_selected") or {}).get("strategy"), "only_supported": [c["strategy"] for c in cands if c["status"] == "eligible"], "note": "Only strategies with every gate passing are suitable. Several valid candidates are never forced."}
# ------------------------------------------------------------------ 4 journeys
def journeys():
    out = []
    for a, r in R.items():
        if r.get("intervention") != "Both": continue
        p = r["paths"]; cs = [c for c in r["candidates"] if c["strategy"] == p["strategy"]][0]; lib = LIB[p["strategy"]]; pl = E.program_of(a); emails = []
        sel = r["capability_selected"]; roles = sel.get("target_roles"); used = {}
        for cp in ("DEEP", "ANALYTICS_TRENDS"): used[cp] = E.cap_state(a, cp, pl)[0]
        for i, e in enumerate(p["success"]):
            it = e["internal"]; first = i == 0; fu = None
            if first:
                fu = [x["subject"] for x in p["no_progress"][1:]]
            step = lib["steps"].get("S1" if i == 1 and p["start"] == "S1" else "S2" if i == 1 else "S2" if p["start"] == "S1" else "S1", {}) if i else {}
            wf = (WORD["features"].get("%s|%s" % (pl, "Core Dashboards for %s" % ("automation health (Live Monitor, Analytics & Trends)" if pl == "ta" else "manual status (Live Monitor, Analytics & Trends)"))) or {}) if False else {}
            emails.append({"n": i + 1, "label": e["label"], "state": "PLANNED: first email, not sent" if first else "CONDITIONAL / SIMULATED: only if the previous step is completed; not sent and not an observed response",
                           "customer_objective": it.get("objective") or lib["steps"][p["start"]]["rationale"] if first else (step.get("rationale") or lib["name"]), "target_audience": ("teammates who already have access (reached through the recipient)" if first else "/".join(roles or [])),
                           "primary_feature": (it.get("primary_feature") or {}).get("name") or r["participation"]["opportunity"]["first_task"]["key"], "why_now": it.get("why_now") or "Participation gap: " + r["participation"]["why"], "connection_to_previous": it.get("relation_to_previous") or "First email in the journey.",
                           "practical_value": it.get("value") or "More teammates take part in an existing workflow.", "expected_behaviour": step.get("expected_behavior") or r["participation"]["opportunity"]["expected_behavior"],
                           "completion_evidence": ("Counted actions by more licensed users in a later week (warehouse)" if first else "Observed use of the capability after the send date (catalog signal for %s); a page view from before the send does not count" % ((it.get("primary_feature") or {}).get("name"))),
                           "next_if_successful": (p["success"][i + 1]["subject"] if i + 1 < len(p["success"]) else "No further supported step: continue participation guidance or close and monitor"),
                           "follow_up_if_no_progress": ("; ".join(fu) if first else "Capability follow-up FU1 barrier, FU2 value, FU3 intent (wording file); the engine plans these only after this email is sent"),
                           "subject": e["subject"], "words": e["words"], "links": e["links"], "rendered_text": NOADDR(TXT(e["html"])), "rendered_html": NOADDR(e["html"])})
        flags = []
        names = [x["primary_feature"] for x in emails[1:]]
        if used["ANALYTICS_TRENDS"] == "used" and "Analytics & Trends" in names: flags.append("Recommends Analytics & Trends although a use signal for it already exists (S2 completed). Review: the step is already done, or the signal is too weak to count as use.")
        if used["DEEP"] == "used" and "Test results reports" in names: flags.append("Recommends Test results reports although a use signal for them already exists (S1 completed). Review the same way.")
        why_order = ("Test results reports first: the Playbook entry step S1 applies because no use signal for the reports exists." if p["start"] == "S1" else "Analytics & Trends first: reports already carry a use signal, so the entry step is S2 and Test results reports come back as the shared-review step.")
        out.append({"account_id": a, "account": nm(a), "program": pl, "strategy": p["strategy"], "start_step": p["start"], "lane": p["lane"], "sequence_reason": why_order, "capability_signals": used, "step_states": cs["step_states"], "emails": emails, "review_flags": flags,
                    "simulated_note": "Emails 2 and 3 are simulated: they exist only as planned content. Any use of the capabilities seen today predates every email and is not a response to one."})
    return out
# ------------------------------------------------------------------ 5 operating
def operating():
    dp = []; pot = []
    for a, r in R.items():
        if not r.get("mode"): continue
        sc = SC.get(a, {}); act = OPA.get(a) or {}; sel = r.get("selected")
        base = {"account_id": a, "account": nm(a), "mode": r["mode"], "program": E.program_of(a), "workflows": {WF[k]: r["workflows"][k] for k in WF}, "activity_12w": act, "steps": steps_plain(a)}
        if r["mode"] == "Deepen":
            cs = [c for c in r["candidates"] if sel and c["strategy"] == sel["strategy"]]
            base.update({"selected_strategy": sel["strategy"] + " " + sel["strategy_name"], "primary_feature": sel["primary_feature"]["name"], "why_deepen": r["need_reason"], "step_states": cs[0]["step_states"] if cs else None, "entry_condition": (cs[0]["entry_condition"] if cs else None), "customer_objective": sel["customer_objective"], "facts": facts(a), "decline": (r.get("operating_flags") or {}).get("decline_assessment")})
            dp.append(base)
        lv = r["workflows"]
        for c in r.get("candidates") or []:
            ec = (c.get("entry_condition") or {})
            if ec.get("state") != "pass" or c["status"] not in ("verify", "eligible") or (sel and c["strategy"] == sel["strategy"]): continue
            w = AS_WF[c["strategy"]]; kind = "Optimize (potential)" if lv[w] != "W0" else "Expand (potential)"
            pot.append({"account_id": a, "account": nm(a), "mode": r["mode"], "strategy": c["strategy"] + " " + c["name"], "kind": kind, "workflow": WF[w], "workflow_level": lv[w], "entry_evidence": ec.get("why"), "blocked_by": [x for x in (c.get("reasons") or [])][:3], "evidence_status": "Entry evidence exists; the opportunity is not confirmed. Missing items are listed in blocked_by. Entitlement is not verified. Not a recommendation."})
    return dp, pot
def operating_cause(pot):
    ops = [r for r in R.values() if r.get("mode")]; w0 = sum(1 for r in ops if all(v == "W0" for k, v in r["workflows"].items() if k not in ("execution", "review")))
    c = collections.Counter(p["kind"] for p in pot); accs = {p["kind"]: len({q["account_id"] for q in pot if q["kind"] == p["kind"]}) for p in pot}
    blk = collections.Counter(); 
    for p in pot:
        t = " ".join(p["blocked_by"]).lower()
        for k, w in (("availability not verified", "availability"), ("prerequisite not verified", "prerequisite"), ("completion signal not pulled", "completion of")):
            if w in t: blk[k] += 1
    return {"potential_pairs": len(pot), "blocked_by_counts_among_potential_pairs": dict(blk), "operating_accounts": len(ops), "accounts_with_potential_expand": accs.get("Expand (potential)", 0), "accounts_with_potential_optimize": accs.get("Optimize (potential)", 0),
            "assessment": [{"cause": "Missing evidence", "verdict": "Main cause", "detail": "Operating accounts have account-level weekly counted actions only. Entry evidence exists for some strategies (%d account-strategy pairs) but each is blocked by missing availability, prerequisite or completion evidence, and no adjacent-need or avoidable-effort signal exists, so Optimize and Expand can be neither supported nor ruled out." % len(pot)},
                           {"cause": "Restrictive rules", "verdict": "Partly", "detail": "Rules require a verified adjacent need (Expand) or evidence of avoidable effort (Optimize). That is intended. The availability register (13 of 15 established) is not yet read by the availability gate, which keeps part of these pairs at Verify."},
                           {"cause": "Insufficient product knowledge", "verdict": "Partly", "detail": "Catalog knowledge covers about 8 features validated against docs; the rest are 'needs additional knowledge' (EV10)."},
                           {"cause": "Genuine lack of opportunity", "verdict": "Not shown", "detail": "Nothing in the data shows that suitable opportunities do not exist. The portfolio cannot support that conclusion."}]}
# ------------------------------------------------------------------ 6 evidence status
EVS = {
 "EV01": ("Capability availability", True, True, "15 of 15 re-checked in docs on 5 Dec; 13 established, 1 partial, 1 unverified", "docs level only: current availability, not account or user level", False, "Production Insights and manual-run scheduling UI have no page"),
 "EV02": ("Completion signals", True, True, "step_check a to u pulled; catalog use signals from page views", "no: signal window and user level not validated", True, "per-capability signal is missing for most capabilities"),
 "EV03": ("Role, licence, activation", True, True, "members, account roles and licence status pulled; portal rows pending data-team confirmation", "partial: portal differs or is pending for some members", True, "project role per user (bridge_account_user not run)"),
 "EV04": ("AI setting", True, False, "not retrieved", "no", False, "admin page only"),
 "EV05": ("Requirement need", True, False, "not retrieved", "no", False, "needs a customer statement or a new source"),
 "EV06": ("Release review need", True, False, "page views exist but cannot show a release process", "no", False, "release or sprint in Plan is not observable"),
 "EV07": ("Failure evidence", True, True, "pass, fail and error counts pulled for 99 Adopting accounts", "yes: reconciled for 8 discrepancy accounts (SKIPPED status)", False, "not read by any decision rule; Operating accounts not pulled"),
 "EV08": ("Technical prerequisites", True, True, "step_check pulled; docs prerequisites recorded for 15 capabilities", "partial: docs prerequisites not account-verified", True, "Jira or ADO and Release or Sprint prerequisites are recorded but not read by the gates"),
 "EV09": ("Jira or ADO connection", True, False, "no source identified", "no", False, "connection state is not observable"),
 "EV10": ("Product knowledge", True, True, "docs read for about 8 features", "yes for those features (docs, dated)", True, "other features remain 'needs additional knowledge'"),
 "EV11": ("Missing capabilities and aliases", True, True, "aliases TM-30/TA-05 and TM-35/TA-11 recorded", "docs level", False, "TestCloud browser selection still has no catalog entry"),
 "EV12": ("Browser or device need", True, False, "runs observed, need not observable", "no", False, "need is not observable"),
 "EV13": ("Authoring evidence", True, True, "step_check q, n and counted create or edit", "yes", True, ""), "EV14": ("Established workflow", True, True, "step_check and run mix", "partial", True, ""),
 "EV15": ("AI task and permission", True, False, "not retrieved", "no", False, "admin page"), "EV16": ("Result type mismatch", True, True, "run mix manual, automated, uploaded", "yes", True, ""), "EV17": ("Communication guard", True, True, "recipient plan, support and email holds", "yes", True, "")}
def evidence_status():
    cnt = {d["id"]: d["accounts_affected"] for d in AUD["dependencies"]}; rows = []
    for k, (n, doc, src, got, val, mapped, un) in EVS.items():
        rows.append({"id": k, "name": n, "requirement_documented": doc, "source_identified": src, "retrieved": got, "validated": val, "mapped_to_decision_rules": mapped, "unavailable": un or "none", "accounts_affected": cnt.get(k)})
    rd = S["summary"]["readiness"]; ad = [r for r in R.values() if r["gap_type"] in ("MEMBER_GAP", "ACTIVITY_GAP")]
    elig = sum(1 for r in R.values() if any(c["status"] == "eligible" for c in (r.get("candidates") or [])))
    layers = {"strategy_candidates_eligible_accounts": elig, "engine_recommendations": rd["recommendation_ready"], "content_ready": rd["content_ready"], "send_eligible": rd["send_eligible"],
              "entitlement": {"account_level_verified": 0, "user_level_verified": 0, "note": "No account or user entitlement is verified. Engine gate labels 'pass' mean no contrary evidence was found, not verification from the admin page."}}
    return rows, layers
# ------------------------------------------------------------------ build
def profile(a):
    r = R[a]; ac = r["account"]; own = (ACC.get(a) or {}).get("owns")
    caps = sorted({c for k in ("candidates",) for x in (r.get(k) or []) for c in (x.get("capability_refs") or [])})
    return {"account_id": a, "account": ac["name"], "arr": ac.get("arr"), "expiry": ac.get("expiry"), "sku": ac["sku"], "program": E.program_of(a), "stage": r["stage"], "intervention": r["intervention"], "overall_outcome": r["overall_outcome"],
            "entitlement": {"purchased_package": ac["sku"], "seats": {"purchased": ac.get("purchased"), "assigned": ac.get("licensed")}, "owned_add_ons_warehouse": own, "capabilities_in_scope": {c: CAPAV.get(c, {}).get("name") for c in caps}, "account_level_verified": False, "user_level_verified": False, "note": "Capability scope comes from the package and the catalog, not from the admin page"},
            "participation": dict(members(a), usage=usage(a)), "assets_and_projects": {"true_platform_projects": ac.get("true_platform_projects"), "project_count": ac.get("project_count"), "steps": [s for s in steps_plain(a) if s["step"] in ("a", "c", "e", "e2", "e3", "n", "q", "r", "s", "t")]},
            "execution": runs(a), "reports_and_dashboards": {"actions_by_type_ai_suite_create_edit_run_report_dash": (AD.get(a) or {}).get("a"), "users_viewing_reports_or_dashboards": [o["value"] for o in r["profile"] if o["claim"].startswith("Workflow 'Results review'")], "capability_signals": {c: E.cap_state(a, c, E.program_of(a)) for c in ("DEEP", "ANALYTICS_TRENDS", "LIVE_MONITOR")}, "note": "A view event merges Reports, Dashboards, Trends, Release health and Live monitor"},
            "scheduling_and_integration": {"steps": [s for s in steps_plain(a) if s["step"] in ("f", "g", "h", "i", "j", "k", "l", "m", "mt", "o", "p", "s", "u")], "jira_ado": "not observable", "git_or_ci": "not observable"},
            "support_and_communication": dict(support(a), **sent_history(a)), "facts": facts(a), "workflows": {WF[k]: r["workflows"][k] for k in WF}, "strategies": strategies(a)}
def build():
    part = participation_rows(); prof = {a: profile(a) for a in dict.fromkeys(NAMED + [x for x, r in R.items() if r.get("intervention") == "Both"])}; jr = journeys(); dp, pot = operating(); ev, layers = evidence_status()
    out = {"date": "2026-12-05", "mode": "shadow review", "nothing_sent": True, "participation": part, "profiles": prof, "journeys": jr, "operating": {"deepen": dp, "potential_optimize_expand": pot, "cause_analysis": operating_cause(pot)}, "evidence_status": ev, "layers": layers,
           "findings": findings(part, jr, prof, layers)}
    s = json.dumps(out); assert not re.search(r"[\w.+-]+@[\w-]+\.(com|org|net|io|mx|fr)", s.replace("onboarding@katalon.com", "")), "address in review data"
    json.dump(out, open(os.path.join(LAT, "strategy_review.json"), "w"), indent=1); return out
def findings(part, jr, prof, layers):
    adm = sum(1 for p in part if p["observed_roles"] and all("Admin" in k for k in p["observed_roles"]))
    f = []; c = collections.Counter(p["gap_type"] for p in part); ncl = sum(1 for p in part if not p["closes_gap_alone"])
    f.append("Participation: %d accounts; gap kinds %s. %d actions cannot close the gap alone." % (len(part), dict(c), ncl))
    f.append("%d of %d participation accounts have only admin-role members, so the 'inactive users' are likely the admins themselves; per-user activity is not joined to role." % (adm, len(part)))
    f.append("Recommended participation actions ask one task of the whole team through one recipient; no email targets a named inactive user or a team lead, and project roles per user are unknown.")
    fl = [j for j in jr if j["review_flags"]]
    f.append("Journeys: %d of %d recommend a capability that already carries a use signal (%s)." % (len(fl), len(jr), ", ".join(j["account"] for j in fl)))
    nw = sum(1 for p in part if p["existing_workflow"] == "none established")
    f.append("%d of %d participation accounts have no established workflow (the Playbook says to invite users into an existing valuable workflow); their action is a first task, not a join into existing work." % (nw, len(part)))
    a8 = sum(1 for r in R.values() if any(c["strategy"] == "AS08" and c["status"] == "complete" for c in (r.get("candidates") or [])))
    f.append("AS08 AI-assisted productivity is 'complete' for %d accounts from a single capability signal while the AI setting is unknown; this hides any AI opportunity and should be reviewed." % a8)
    f.append("Use signals (catalog 'used') are account-level and not dated to a window, so 'completed' may reflect old or single-user use.")
    f.append("The capability availability register (13 of 15 established) and the execution integrity data are retrieved and validated but not read by any decision rule yet.")
    f.append("Account-level and user-level entitlement is not verified for any account; engine 'pass' gates are the absence of contrary evidence.")
    f.append("Optimize and Expand are absent mainly because Operating accounts have no feature-level or failure evidence; a genuine lack of opportunity is not shown.")
    return f
if __name__ == "__main__":
    o = build(); print(json.dumps({"participation": len(o["participation"]), "profiles": len(o["profiles"]), "requested_profiles": len(NAMED), "journeys": len(o["journeys"]), "deepen": len(o["operating"]["deepen"]), "potential": len(o["operating"]["potential_optimize_expand"]), "findings": o["findings"]}, indent=1)[:2500])

CSS_EXTRA = """body{font:14px/1.5 Inter,system-ui,sans-serif;margin:0;background:#f6f7fb;color:#1b1f3b}header{background:#1b1f3b;color:#fff;padding:14px 24px}header h1{margin:0;font-size:18px}main{display:flex}#left{flex:1;padding:16px 24px;min-width:0}nav button,.pg button{border:1px solid #c9cdf0;background:#fff;border-radius:6px;padding:6px 12px;margin:0 6px 6px 0;cursor:pointer}nav button[aria-pressed=true]{background:#4f46e5;color:#fff;border-color:#4f46e5}table{width:100%;border-collapse:collapse;background:#fff;border:1px solid #dfe2f0}th,td{text-align:left;padding:8px 10px;border-bottom:1px solid #eceef8;vertical-align:top;font-size:13px}tr.row{cursor:pointer}tr.row:hover{background:#eef0fa}#drawer{position:fixed;top:0;right:0;width:min(720px,94vw);height:100%;background:#fff;box-shadow:-4px 0 18px rgba(0,0,0,.15);overflow:auto;padding:16px 20px;transform:translateX(100%);transition:.2s}#drawer.open{transform:none}.x{float:right}h3{margin:16px 0 6px;font-size:14px;color:#4f46e5}dl{display:grid;grid-template-columns:190px 1fr;gap:4px 12px;margin:0}dt{color:#5b6082}dd{margin:0}.tag{display:inline-block;padding:1px 8px;border-radius:10px;background:#eef0fa;font-size:12px;margin:0 4px 4px 0}.sim{background:#fff4e5;color:#9a3412}.ok{background:#e6f6ee;color:#0f8461}.flag{background:#fdecec;color:#b42318;padding:6px 10px;border-radius:6px;margin:6px 0}iframe{width:100%;height:420px;border:1px solid #dfe2f0;border-radius:6px}.sub{color:#5b6082;margin:4px 0 12px}.f li{margin:6px 0}"""
def write_html(o):
    import html as H
    data = json.dumps(o).replace("</", "<\\/")
    js = r"""
var D=DATA,PG={},TAB='find',cur=null;var e=function(x){return String(x==null?'':x).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})};
var J=function(x){return e(typeof x==='string'?x:JSON.stringify(x))};
function kv(o){return '<dl>'+Object.keys(o).map(function(k){return '<dt>'+e(k.replace(/_/g,' '))+'</dt><dd>'+J(o[k])+'</dd>'}).join('')+'</dl>'}
var TABS=[['find','Findings'],['part','Participation (78)'],['acc','Accounts and journeys'],['op','Operating'],['ev','Evidence status']];
function rowsFor(t){
 if(t==='part')return {h:['Account','Package','Seats (bought/assigned)','Qualified / needed','Gap','Intervention'],r:D.participation.map(function(p){return {id:'p:'+p.account_id,c:[p.account,p.package.slice(0,40),p.seats_purchased+' / '+p.seats_assigned,p.qualified_users+' / '+p.required_qualified_for_adopting,p.gap_type.replace('Member Gap: ',''),p.intervention]}})};
 if(t==='acc'){var req={};return {h:['Account','Program','Intervention','Journey','Requested'],r:Object.keys(D.profiles).map(function(a){var p=D.profiles[a],j=D.journeys.filter(function(x){return x.account_id===a})[0];return {id:'a:'+a,c:[p.account,p.program,p.intervention,j?j.emails.length+' emails ('+j.lane+')':'none',D.requested.indexOf(a)>=0?'yes':'journey only']}})}}
 if(t==='op')return {h:['Account','Mode / kind','Strategy','Workflow','Status'],r:D.operating.deepen.map(function(d){return {id:'d:'+d.account_id,c:[d.account,d.mode,d.selected_strategy,d.primary_feature,'Deepen: verified next step']}}).concat(D.operating.potential_optimize_expand.map(function(d,i){return {id:'o:'+i,c:[d.account,d.kind,d.strategy,d.workflow+' '+d.workflow_level,'potential, blocked']}}))};
 if(t==='ev')return {h:['ID','Requirement','Documented','Source','Retrieved','Validated','Mapped to rules'],r:D.evidence_status.map(function(x){return {id:'e:'+x.id,c:[x.id,x.name,x.requirement_documented?'yes':'no',x.source_identified?'yes':'no',x.retrieved,x.validated,x.mapped_to_decision_rules?'yes':'no']}})};
}
function draw(){
 var h='<nav>'+TABS.map(function(t){return '<button data-t="'+t[0]+'" aria-pressed="'+(TAB===t[0])+'">'+e(t[1])+'</button>'}).join('')+'</nav>';
 if(TAB==='find'){h+='<p class="sub">Shadow review for business-owner strategy design. Nothing is sent. Candidates, engine recommendations, content readiness and send eligibility are separate layers.</p><h3>Layers</h3>'+kv(D.layers)+'<h3>Findings</h3><ul class="f">'+D.findings.map(function(x){return '<li>'+e(x)+'</li>'}).join('')+'</ul><h3>Operating: why no Optimize or Expand</h3><dl>'+D.operating.cause_analysis.assessment.map(function(a){return '<dt>'+e(a.cause)+' ('+e(a.verdict)+')</dt><dd>'+e(a.detail)+'</dd>'}).join('')+'</dl>'}
 else{var R=rowsFor(TAB),n=R.r.length,p=PG[TAB]||0;h+='<table><thead><tr>'+R.h.map(function(x){return '<th>'+e(x)+'</th>'}).join('')+'</tr></thead><tbody>'+R.r.slice(p*10,p*10+10).map(function(r){return '<tr class="row" data-id="'+e(r.id)+'">'+r.c.map(function(c){return '<td>'+e(c)+'</td>'}).join('')+'</tr>'}).join('')+'</tbody></table><div class="pg"><button data-p="-1">Prev</button><span> Page '+(p+1)+' of '+Math.max(1,Math.ceil(n/10))+' &middot; '+n+' rows </span><button data-p="1">Next</button></div>'}
 document.getElementById('left').innerHTML=h}
function email(x){return '<h4>'+e(x.label)+' &middot; '+e(x.subject)+'</h4><span class="tag sim">'+e(x.state)+'</span>'+kv({customer_objective:x.customer_objective,target_audience:x.target_audience,primary_feature:x.primary_feature,why_now:x.why_now,connection_to_previous:x.connection_to_previous,practical_value:x.practical_value,expected_behaviour:x.expected_behaviour,completion_evidence:x.completion_evidence,next_if_successful:x.next_if_successful,follow_up_if_no_progress:x.follow_up_if_no_progress})+'<iframe sandbox srcdoc="'+e(x.rendered_html)+'"></iframe>'}
function account(a){var p=D.profiles[a],j=D.journeys.filter(function(x){return x.account_id===a})[0];var h='<h2>'+e(p.account)+' &middot; '+a+'</h2><span class="tag">'+e(p.sku.slice(0,60))+'</span><span class="tag">'+e(p.intervention)+'</span>';
 ['entitlement','participation','assets_and_projects','execution','reports_and_dashboards','scheduling_and_integration','support_and_communication'].forEach(function(k){h+='<h3>'+e(k.replace(/_/g,' '))+'</h3>'+kv(p[k])});
 h+='<h3>Observed facts</h3><ul>'+p.facts.observed.map(function(x){return '<li>'+e(x.claim)+'</li>'}).join('')+'</ul><h3>Supported inferences</h3><ul>'+p.facts.supported_inference.map(function(x){return '<li>'+e(x.claim)+'</li>'}).join('')+'</ul><h3>Hypotheses</h3><ul>'+p.facts.hypothesis.map(function(x){return '<li>'+e(x.claim)+'</li>'}).join('')+'</ul><h3>Unknowns</h3><ul>'+p.facts.unknown.map(function(x){return '<li>'+e(x.claim)+'</li>'}).join('')+'</ul>';
 h+='<h3>Strategy candidates</h3>';if(!p.strategies.evaluated)h+='<p>'+e(p.strategies.why)+'</p>';else h+=p.strategies.cells.map(function(c){return '<details><summary><b>'+e(c.strategy+' '+c.name)+'</b> &middot; '+e(c.verdict)+'</summary>'+kv({relevant_evidence:c.relevant_evidence,potential_outcome:c.potential_outcome,capability_maturity:c.capability_maturity,candidate_features:c.candidate_features,bundles:c.bundles,missing_prerequisites:c.missing_prerequisites,availability_and_entitlement:c.availability_and_entitlement,missing_vs_need:c.missing_vs_need,why:c.why})+'</details>'}).join('')+'<p class="sub">'+e(p.strategies.note)+' Supported now: '+e((p.strategies.only_supported||[]).join(', ')||'none')+'</p>';
 if(j){h+='<h3>Proposed feature sequence and journey</h3><p>'+e(j.sequence_reason)+'</p><p class="sub">'+e(j.simulated_note)+'</p>'+j.review_flags.map(function(f){return '<div class="flag">'+e(f)+'</div>'}).join('')+j.emails.map(email).join('')}
 return h}
function open_(id){var t=id.split(':'),k=t[0],v=t.slice(1).join(':'),h='';
 if(k==='p'){var p=D.participation.filter(function(x){return x.account_id===v})[0];h='<h2>'+e(p.account)+'</h2>'+kv(p)}
 else if(k==='a')h=account(v);
 else if(k==='d'){var dd=D.operating.deepen.filter(function(y){return y.account_id===v})[0];h='<h2>'+e(dd.account)+' &middot; '+v+'</h2><span class="tag">Deepen</span><h3>Observed facts</h3><ul>'+dd.facts.observed.map(function(x){return '<li>'+e(x.claim)+'</li>'}).join('')+'</ul><h3>Unknowns</h3><ul>'+dd.facts.unknown.map(function(x){return '<li>'+e(x.claim)+'</li>'}).join('')+'</ul>'}
 else if(k==='o'){h='<h2>Potential opportunity (not a recommendation)</h2>'+kv(D.operating.potential_optimize_expand[+v])}
 else if(k==='e'){var x=D.evidence_status.filter(function(y){return y.id===v})[0];h='<h2>'+e(x.id+' '+x.name)+'</h2>'+kv(x)}
 if(k==='d'){var d=D.operating.deepen.filter(function(y){return y.account_id===v})[0];h+='<h3>Deepen evidence</h3>'+kv({why:d.why_deepen,selected:d.selected_strategy,feature:d.primary_feature,step_states:d.step_states,entry_condition:d.entry_condition,workflows:d.workflows,weekly_activity_12w:d.activity_12w,decline:d.decline})+'<h3>Step evidence</h3><ul>'+d.steps.map(function(s){return '<li>'+e(s.what)+': <b>'+e(s.status)+'</b> &middot; '+e(s.evidence)+'</li>'}).join('')+'</ul>'}
 var dr=document.getElementById('drawer');dr.innerHTML='<button class="x" id="cl">Close</button>'+h;dr.classList.add('open')}
document.addEventListener('click',function(ev){var t=ev.target.closest('[data-t]'),r=ev.target.closest('tr.row'),p=ev.target.closest('[data-p]');
 if(ev.target.id==='cl'){document.getElementById('drawer').classList.remove('open');return}
 if(t){TAB=t.dataset.t;draw()}else if(p){var n=rowsFor(TAB).r.length,m=Math.ceil(n/10);PG[TAB]=Math.max(0,Math.min(m-1,(PG[TAB]||0)+(+p.dataset.p)));draw()}else if(r)open_(r.dataset.id)});
draw();"""
    h = '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Customer strategy review (shadow)</title><style>' + CSS_EXTRA + '</style></head><body><header><h1>Customer strategy review &middot; shadow &middot; 5 Dec 2026</h1></header><main><div id="left"></div></main><aside id="drawer"></aside><script>var DATA=' + data + ';DATA.requested=' + json.dumps(NAMED) + ';' + js.replace("var D=DATA,", "var D=DATA,") + '</script></body></html>'
    open(os.path.join(LAT, "strategy_review.html"), "w").write(h)
if __name__ == "__main__":
    write_html(o)
