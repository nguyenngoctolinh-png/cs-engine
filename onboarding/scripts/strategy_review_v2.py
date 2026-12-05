"""Evidence and Decision Integrity Correction (read-only, shadow). Consumes existing evidence; changes no engine rule, threshold or template.
Writes out/latest/strategy_review_v2.json, strategy_review.html (standalone) and docs/strategy_review_v2.md (aggregates only)."""
import json, os, re, math, collections, sys, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strategy_review as SR
import strategy_engine as E
R, SC, AD, LIB, CAPAV, WK, ACC = SR.R, SR.SC, SR.AD, SR.LIB, SR.CAPAV, SR.WK, SR.ACC
ROOT = SR.ROOT; LAT = SR.LAT
TODAY = datetime.date(2026, 12, 5)
CASES = ["41024", "116473", "167701", "208764", "115847", "629950"]
UL = json.load(open(os.path.join(ROOT, "data", "genie_raw", "user_level_six_cases_2026-12-05.json")))
PART = [a for a, r in R.items() if r["readiness"]["participation_ready"]]
nm = SR.nm
W4 = ["2 Nov", "9 Nov", "16 Nov", "23 Nov"]

# ------------------------------------------------------------------ 1 metric reconciliation
LINEAGE = [
    ("Purchased seats", "accounts.json purchased, from fct_account_usage_by_timeview true_platform_license_purchased", "Count on the subscription, last full week 23-29 Nov", "Seats the customer bought. The lifecycle threshold uses this number."),
    ("Assigned seats", "dim_license_allocation is_live, consumer USER (step b)", "Live now", "Seats given to a user. Can be below or above purchased."),
    ("Verified access", "Not available for most accounts. Six cases checked at user level (Genie, 5 Dec) against live allocation and project roles", "5 Dec 2026", "A user holds a live seat, a project role and can open the product. Unknown elsewhere."),
    ("Recently active users", "scan_adopting us[0] - us[4]: licensed users with at least 1 counted action", "4 weeks, 2-29 Nov", "Did something countable. Not 'activated': first-login and first-value are not observed."),
    ("Weekly qualified users (last full week)", "step_check users.at_15: licensed users flagged fct_user_usage.is_true_platform_active", "Mon-Sun 23-29 Nov", "Users at 15 or more counted actions in that one week. This feeds users_needed."),
    ("Best weekly qualified users", "scan_adopting us[1]: highest weekly count of flagged users", "Best of 4 weeks", "Account-level peak. Not the same people each week."),
    ("Qualified in any of 4 weeks", "scan_adopting us[2]: distinct users who reached the mark in their best week", "4 weeks, 2-29 Nov", "Counts a user once even if qualified in an earlier week. It is NOT a current figure."),
    ("Sustained qualified users", "Not retrievable from stored data: per-user weekly series are not kept", "n/a", "Users at 15 or more in at least 2 of the last 4 weeks. Unknown for 72 of 78 accounts; computed for the six cases."),
    ("Required users, next stage", "definitions/signals.md: need_adopting = max(1, ceil(10% of purchased)); need_operating = floor(50% of purchased) + 1", "Purchased seats, last full week", "Lifecycle threshold. Unchanged. See the stage definition conflict."),
    ("Users needed", "step_check users_needed = need_operating - at_15 (stage Adopting). users_needed_for_target uses need_adopting", "Last full week", "Gap to the next stage, never below 0."),
]


def metric_rows():
    out = []
    for a in PART:
        s = SC[a]; us = AD[a]["us"]; u = s["users"]; p, asg = s["purchased"], s["licensed"]; n_op = s["need_operating"]
        f_p = (int(p) // 2) + 1; f_a = (int(asg) // 2) + 1
        wk = [x for x in (WK.get(a) or []) if x[0] >= 20261102]; wk_watu = [x[1] for x in wk]
        ok_users_needed = s["users_needed"] == max(0, n_op - u["at_15"])
        flags = []
        if s["users_needed"] != n_op - us[2]: flags.append("review used qualified_any_4w (%s) instead of last-week qualified (%s)" % (us[2], u["at_15"]))
        if n_op != f_a: flags.append("required users follow purchased seats (%s), not assigned (%s)" % (p, asg))
        if u["at_15"] != u["at_15_by_actions"]: flags.append("flag %s vs counted-actions evidence %s" % (u["at_15"], u["at_15_by_actions"]))
        if asg < n_op: flags.append("assigned seats %s are below required users %s: the stage cannot be reached without more assigned seats" % (asg, n_op))
        out.append({"account_id": a, "account": nm(a), "program": s["program"], "purchased": p, "assigned": asg, "assignment_gap": asg - p,
                    "required_operating": n_op, "required_if_assigned_were_the_base": f_a, "required_adopting": s["need_adopting"],
                    "formula_check_purchased": n_op == f_p, "recently_active_4w": us[0] - us[4], "licensed_no_action_4w": us[4], "close_users_1_to_14": us[3],
                    "qualified_last_full_week": u["at_15"], "qualified_last_week_by_counted_actions": u["at_15_by_actions"], "best_weekly_qualified_4w": us[1], "qualified_in_any_week_4w": us[2],
                    "weekly_account_flag_series_4w": wk_watu, "weeks_at_or_above_required_4w": sum(1 for x in wk_watu if x >= n_op) if wk_watu else None,
                    "users_needed_engine": s["users_needed"], "users_needed_recomputed": max(0, n_op - u["at_15"]), "users_needed_for_adopting": s["users_needed_for_target"], "engine_arithmetic_consistent": ok_users_needed,
                    "stage_target": s["target"], "verified_access": "unknown" if a not in CASES else "checked at user level", "discrepancy_flags": flags})
    return out


def reconcile_summary(rows):
    d15 = [r for r in rows if r["users_needed_engine"] != max(0, r["required_operating"] - r["qualified_in_any_week_4w"])]
    d24 = [r for r in rows if r["required_operating"] != r["required_if_assigned_were_the_base"]]
    under = [r for r in d24 if r["assigned"] < r["purchased"]]; over = [r for r in d24 if r["assigned"] > r["purchased"]]
    elig = [r for r in R.values() if any(c["status"] == "eligible" for c in (r.get("candidates") or []))]
    adopt = [r for r in elig if r["stage"] == "Adopting" or r.get("mode") is None]; oper = [r for r in elig if r.get("mode")]
    cap_recs = [r for r in R.values() if (r.get("paths") or {}).get("strategy") not in (None, "PT")]
    return {"accounts": len(rows), "differences_users_needed_vs_review": len(d15), "differences_required_vs_assigned_formula": len(d24), "under_assigned": len(under), "over_assigned": [(r["account"], r["purchased"], r["assigned"]) for r in over],
            "assigned_below_required_users": sum(1 for r in rows if r["assigned"] < r["required_operating"]),
            "engine_arithmetic_inconsistent": sum(1 for r in rows if not r["engine_arithmetic_consistent"]), "flag_vs_action_evidence_differs": sum(1 for r in rows if r["qualified_last_full_week"] != r["qualified_last_week_by_counted_actions"]),
            "candidate_eligible_accounts": len(elig), "candidate_eligible_adopting": len(adopt), "candidate_eligible_operating": len(oper), "capability_recommendations": len(cap_recs),
            "explanations": [
                {"item": "15 differences (users needed)", "cause": "The business review took 'qualified users' from scan_adopting us[2], the distinct users who reached 15 in any of 4 weeks. The engine uses step_check at_15, users flagged in the last full week (23-29 Nov). Different source and window; the engine arithmetic is right in all 78.", "resolution": "v2 shows both, labelled. Users needed stays at need minus last-week qualified."},
                {"item": "24 differences (required vs assigned)", "cause": "The threshold is floor(50% of PURCHASED seats)+1 (signals.md). The reviewer used assigned seats. 23 accounts have assigned below purchased; 1 (account 99998) has more assigned than purchased.", "resolution": "Threshold unchanged. v2 shows purchased and assigned side by side and flags where assigned seats are below the required user count."},
                {"item": "11 vs 18 eligible candidate accounts", "cause": "11 Adopting accounts plus 7 Operating Deepen accounts have an eligible strategy: 18 in total. The earlier '11' counted Adopting only.", "resolution": "Both numbers are reported with their scope. Candidate eligibility is not a recommendation."}]}


# ------------------------------------------------------------------ 2 participation
KIND_STRAT = {"activation": "P03", "dormant_usage": "P04", "approaching_qualification": "P05"}
PNAME = {"P01": "License Allocation", "P02": "Access Enablement", "P03": "First Value", "P04": "Re-engagement", "P05": "Usage Development", "P06": "Team Workflow Development"}


def user_rows(a):
    return [u for u in UL["rows"] if u["account_id"] == a]


def user_summary(a):
    us = user_rows(a)
    if not us: return None
    wk = [sum(1 for u in us if u["weekly_actions_w1_to_w4"][i] >= 15) for i in range(4)]
    anyq = [u for u in us if max(u["weekly_actions_w1_to_w4"]) >= 15]; sust = [u for u in us if sum(1 for x in u["weekly_actions_w1_to_w4"] if x >= 15) >= 2]
    close = [u for u in us if 0 < max(u["weekly_actions_w1_to_w4"]) < 15]; zero = [u for u in us if u["total_4w"] == 0]
    lapsed = [u for u in anyq if u["weekly_actions_w1_to_w4"][3] < 15]; norole = [u for u in us if u["project_role_count"] == 0]
    return {"licensed_users": len(us), "weekly_users_at_15_by_counted_actions_w1_to_w4": wk, "qualified_any_week": len(anyq), "sustained_2_of_4_weeks": len(sust), "close_best_week_1_to_14": len(close), "no_action_4w": len(zero), "qualified_before_but_not_last_week": len(lapsed), "licensed_without_project_role": len(norole),
            "never_acted_in_12w": sum(1 for u in zero if not u["last_action_12w"]), "active_admins": sum(1 for u in us if "Admin" in u["account_role"] and u["total_4w"] > 0), "admins": sum(1 for u in us if "Admin" in u["account_role"]),
            "note": "Counts use SUM(usetime) per user per Monday week; the official weekly flag can differ by a user or two."}


def classify(a):
    r = R[a]; s = SC[a]; ad = AD[a]; us = ad["us"]; op = r["participation"]["opportunity"]; kind = op["kind"]
    lic, zero, close = us[0], us[4], us[3]; active = lic - zero; need_op, need_t = s["need_operating"], s["need"]; at15 = s["users"]["at_15"]
    stepc = s["steps"].get("c", {}); stepb = s["steps"].get("b", {}); wfl = {k: v for k, v in r["workflows"].items() if v != "W0"}
    dormant = ad["u"] and sum(ad["u"][:8]) > 0 and sum(ad["u"][8:]) == 0
    ev = {}
    ev["P01"] = ("seats", s["licensed"] < need_op, "assigned %s of purchased %s; required users %s" % (s["licensed"], s["purchased"], need_op), "Internal only (AM). Customers are never told about seats or licences.")
    ev["P02"] = ("access", stepc.get("status") == "missing", stepc.get("evidence", "project roles not observed")[:150], "Account admin adds users to a project. Project roles are read per user, never inferred from account roles.")
    ev["P03"] = ("first value", zero > 0 and not (wfl.get("review") or wfl.get("authoring")), "%s of %s licensed users have no counted action in 4 weeks; established workflows: %s" % (zero, lic, ", ".join(wfl) or "none"), "Licensed users do one first saved action in an existing workflow.")
    ev["P04"] = ("re-engagement", bool(dormant) or kind == "dormant_usage", "weekly active users earlier in the 12 weeks, none in the last 4" if dormant else "engine kind %s" % kind, "Users who were active return to the workflow they used.")
    ev["P05"] = ("usage development", close > 0 or kind == "approaching_qualification", "%s users with 1-14 actions in their best week" % close, "Users near 15 add a few saved actions in the same week.")
    ev["P06"] = ("team workflow", active >= 2 and any(wfl.get(k) in ("W2", "W3") for k in ("execution", "review")), "%s recently active users; execution %s, review %s" % (active, wfl.get("execution", "W0"), wfl.get("review", "W0")), "Active users share one workflow (review together, shared suites). Needs 2 or more active users.")
    sup = [k for k, v in ev.items() if v[1]]
    primary = KIND_STRAT.get(kind, "P03")
    secondary = [k for k in sup if k != primary and k not in ("P01",)]
    pool = {"P03": zero, "P04": zero if dormant else 0, "P05": close, "P02": 0, "P06": active}.get(primary, 0)
    target_count = pool
    users_needed = s["users_needed"]; pot = min(target_count, users_needed) if users_needed is not None else None
    uas = user_summary(a)
    rec = r["participation"]["recipient_basis"]
    row = {"account_id": a, "account": nm(a), "program": s["program"], "engine_kind": kind, "proposed_primary": primary, "proposed_primary_name": PNAME[primary], "secondary": secondary, "also_supported": {k: ev[k][2] for k in sup},
           "not_supported": {k: ev[k][2] for k in ev if k not in sup},
           "intervention_owner": {"owner_of_the_programme": "Linh (sends every email)", "action_owner": "Account Admin (adds users, shares the step)" if primary == "P02" else "Participants themselves", "internal_only": "AM for seat allocation (P01); never in customer text" if ev["P01"][1] else "none"},
           "target_participants": {"who": {"P03": "licensed users with no counted action", "P04": "users who were active and stopped", "P05": "active users with 1-14 actions", "P02": "licensed users without a project role", "P06": "recently active users"}[primary], "count": target_count, "per_user_evidence": "available" if a in CASES else "not joined: account-level counts only"},
           "email_recipients": {"basis": rec, "note": "Recipients are the admin or active contact under the recipient policy. They are not the target participants and are not named in the email."},
           "required_users_next_stage": need_op, "qualified_last_full_week": at15, "users_needed": users_needed, "users_needed_for_adopting": s["users_needed_for_target"],
           "potential_contribution": {"max_users_who_could_qualify": pot, "basis": "min(target participants %s, users still needed %s). An upper bound, not a prediction." % (target_count, users_needed), "single_action_qualifies": False,
                                      "remaining_requirements": ["Each counted user needs 15 counted actions in one Monday-Sunday week (a first action is 1 of 15)", "Users must hold a live seat and project role (access verified for %s of 78)" % len(CASES),
                                                                 "%s more qualified users are needed from other groups" % max(0, users_needed - (pot or 0)) if users_needed is not None and pot is not None and users_needed > pot else "target group is large enough in principle",
                                                                 "Assigned seats (%s) are below required users (%s)" % (s["licensed"], need_op) if s["licensed"] < need_op else None]},
           "completion_levels": {"action_completion": "Counted action by a target user after the send date (not observable before a send)", "participation_improvement": "Recently active users rise above %s (4-week baseline)" % active, "gap_closure": "Qualified users in a full week reach %s (adopting: %s)" % (need_op, s["need_adopting"])},
           "closes_gap_alone_replaced_by": "potential_contribution", "user_level": uas, "project_role_inference": "none: project roles are never inferred from account roles"}
    row["remaining_requirements"] = [x for x in row["potential_contribution"]["remaining_requirements"] if x]
    return row


def participation_review():
    rows = [classify(a) for a in PART]
    c = collections.Counter(r["proposed_primary"] for r in rows); sec = collections.Counter(k for r in rows for k in r["secondary"]); sup = collections.Counter(k for r in rows for k in r["also_supported"])
    dis = [r["account"] for r in rows if r["proposed_primary"] != KIND_STRAT.get(r["engine_kind"])]
    return rows, {"primary": dict(c), "secondary_counts": dict(sec), "supported_any": dict(sup), "p01_internal_only": sup.get("P01", 0), "p02_supported": sup.get("P02", 0), "p06_supported": sup.get("P06", 0), "engine_kind_vs_proposed_primary_differs": len(dis)}


# ------------------------------------------------------------------ 3 capability completion
LEVELS = ["Unknown", "Previously Observed", "Recently Used", "Established", "Sustained"]
RULES = {"AI_PLAN": ("Katalon AI message (interact_katalon_ai), fct_trueplatform_user_active_action", "Recently Used: 1 or more AI actions in the last 4 weeks. Established: 3 or more AI actions from 2 or more users in 4 weeks. Sustained: AI actions in 3 of 4 weeks by 2 or more users (weekly by type not retrieved).", "Configuration: AI setting is on the admin page and unknown"),
         "DEEP": ("view_report (merged with dashboards, Trends, Release health, Live monitor)", "The action cannot be attributed to one report type. Level is capped at Recently Used until a per-feature view event is pulled.", "None needed beyond a project"),
         "ANALYTICS_TRENDS": ("view_dashboard / Trends page views (merged action)", "Same cap as reports. Dated step evidence ('all time N, last date') can show Previously Observed.", "None needed beyond a project")}


def dated(a):
    out = []
    for k, v in (SC.get(a, {}).get("steps") or {}).items():
        ev = v.get("evidence") or ""
        m = re.search(r"last (\d{4}-\d{2}-\d{2})", ev); n = re.search(r"all time (\d+)", ev); w = re.search(r"(\d+)[^.;]*\(m3, 4 weeks\)|window (\d{4}-\d{2}-\d{2}) to (\d{4}-\d{2}-\d{2})", ev)
        if m or n: out.append({"step": k, "last_date": m.group(1) if m else None, "days_ago": (TODAY - datetime.date.fromisoformat(m.group(1))).days if m else None, "all_time": int(n.group(1)) if n else None, "status": v["status"], "evidence": ev[:200]})
    return out


def ai_level(a):
    ad = AD[a]; sig = E.cap_state(a, "AI_PLAN", E.program_of(a))[0]; users, times = ad["a"][0], ad["tt"][0]
    if sig == "unknown": return "Unknown", "no signal", users, times
    if users >= 2 and times >= 3: return "Established", "%s users, %s AI actions in 4 weeks; weekly spread not retrieved, so Sustained cannot be shown" % (users, times), users, times
    if times >= 1: return "Recently Used", "%s user, %s AI action(s) in 4 weeks (single user or very few actions)" % (users, times), users, times
    return "Previously Observed", "catalog signal says used (30 or 90 day window, undated) but 0 AI actions in the last 4 weeks", users, times


def view_level(a, cap):
    ad = AD[a]; pl = E.program_of(a); sig = E.cap_state(a, cap, pl)[0]; ds = dated(a); times = ad["tt"][5] + ad["tt"][6]; users = max(ad["a"][5], ad["a"][6])
    last = [d for d in ds if d["last_date"]]; recent_dated = [d for d in last if d["days_ago"] <= 28]
    if sig in ("unknown", "not_used", "unmapped", "not_applicable"): return ("Unknown" if sig != "not_used" else "Unknown"), "signal %s" % sig, users, times
    if times >= 1 or recent_dated: return "Recently Used", "merged view action: %s users, %s views in 4 weeks; cannot attribute to the named capability" % (users, times), users, times
    if last: return "Previously Observed", "last dated use %s (%s days ago)" % (last[0]["last_date"], last[0]["days_ago"]), users, times
    return "Previously Observed", "signal says used, no date and no 4-week views: undated, cannot count as completion", users, times


def as08_review():
    rows = []
    for a, r in R.items():
        cs = [c for c in (r.get("candidates") or []) if c["strategy"] == "AS08" and c["status"] == "complete"]
        if not cs: continue
        pl = E.program_of(a); lv_ai = ai_level(a); lv_rep = view_level(a, "DEEP")
        steps = [{"step": "S1 AI planning or Run with AI", "capability": "AI_PLAN", "engine": "completed", "level": lv_ai[0], "evidence": lv_ai[1]},
                 {"step": "S2 Review generated assets or results", "capability": "DEEP", "engine": "completed", "level": lv_rep[0], "evidence": lv_rep[1]},
                 {"step": "S4 Agent Rules or results review", "capability": "DEEP", "engine": "completed", "level": lv_rep[0], "evidence": lv_rep[1]}]
        lowest = min(LEVELS.index(x["level"]) for x in steps)
        new = "Complete" if lowest >= 3 else "In progress" if lowest >= 2 else "Previously observed only" if lowest >= 1 else "Unknown"
        rows.append({"account_id": a, "account": nm(a), "program": pl, "engine_status": "complete", "ai_level": lv_ai[0], "ai_users_4w": lv_ai[2], "ai_actions_4w": lv_ai[3], "reports_level": lv_rep[0], "steps": steps,
                     "proposed_status": new, "why": "Completion needs every step at Established. The engine marked all steps done from one catalog signal each; AI configuration (admin page) is unknown.", "configuration_state": "AI setting unknown (admin page)", "dated_evidence": dated(a)[:4]})
    return rows


def journey_cap_review():
    out = []; CAPN = {"Analytics & Trends": "ANALYTICS_TRENDS", "Test results reports": "DEEP"}
    for a in ("115847", "208764", "1342023", "1589078"):
        r = R.get(a)
        if not r or not r.get("paths"): out.append({"account_id": a, "note": "no journey"}); continue
        p = r["paths"]; names = [e["internal"].get("primary_feature", {}).get("name") for e in p["success"][1:]]
        pl = E.program_of(a); us = AD[a]["us"] if a in AD else [0, 0, 0, 0, 0]; newp = us[4]; steps = []
        for n in names:
            cap = CAPN.get(n); sig = E.cap_state(a, cap, pl)[0] if cap else "unmapped"; lv = view_level(a, cap) if cap else ("Unknown", "unmapped", 0, 0)
            if lv[0] in ("Unknown",): dec = "New capability for this account. Recommendation stands."
            elif newp: dec = "Previously observed or recently used, so not new. Valid only because %s licensed users have had no counted action: state 'new participants' as the reason." % newp
            else: dec = "Already observed and no new participants: reassess. No deeper-workflow reason is stated."
            steps.append({"feature": n, "signal": sig, "level": lv[0], "evidence": lv[1], "decision": dec})
        out.append({"account_id": a, "account": nm(a), "steps": steps, "new_participants_reason": "%s licensed users with no counted action in 4 weeks" % newp, "dated_evidence": dated(a)[:3]})
    return out


# ------------------------------------------------------------------ 4 entitlement
GATES = ["Product availability", "Account entitlement", "User entitlement", "Permission", "Configuration"]


def entitlement_rows():
    kn = json.load(open(os.path.join(ROOT, "adopting", "feature_knowledge.json")))["features"]; out = []
    for k, v in kn.items():
        ent = v.get("entitlement") or []
        prod = k.split("|")[0]; name = k.split("|", 1)[1]
        out.append({"feature": name, "product": prod, "entitlement_conditions": ent, "gate_account": "Unknown" if ent else "Verified by package only", "needs": ent or ["package line in the subscription"], "class": v.get("class")})
    return out


def entitlement_matrix():
    cap_map = json.load(open(os.path.join(ROOT, "programs", "capability_map.json")))["capabilities"]
    rows = []
    for cid, c in cap_map.items():
        ids = c.get("ta", []) + c.get("tm", []) + c.get("tc", [])
        av = [CAPAV[i]["current_availability"] for i in ids if i in CAPAV]
        a1 = "Verified" if av and all(x == "established" for x in av) else "Unknown"
        rows.append({"capability": cid, "label": c.get("label"), "catalog_ids": ids,
                     "availability": {"state": a1, "evidence": "capability_availability register + docs validation 5 Dec 2026: %s" % (", ".join(av) or "no catalog id")},
                     "account_entitlement": {"state": "Verified" if not c.get("ai_gate") and not c.get("admin_only") else "Unknown", "evidence": "subscription package line (accounts.json sku, plan_codes); add-ons need the admin page" if not c.get("ai_gate") else "AI on for the organization: admin page only"},
                     "user_entitlement": {"state": "Unknown", "evidence": "live seat per user known for 6 case accounts only (dim_license_allocation)"},
                     "permission": {"state": "Unknown", "evidence": "account role per user known for 6 case accounts; project role needs bridge_account_user" if c.get("admin_only") else "no special permission recorded"},
                     "configuration": {"state": "Unknown" if (c.get("ai_gate") or c.get("admin_only")) else "Verified", "evidence": "AI setting or admin settings not observable" if (c.get("ai_gate") or c.get("admin_only")) else "none required"}})
    return rows


def entitlement_cases():
    out = {}
    for a in CASES:
        us = user_rows(a); s = SC[a]; own = (ACC.get(a) or {}).get("owns") or {}
        out[a] = {"account": nm(a), "package": R[a]["account"]["sku"], "plan_codes": (ACC.get(a) or {}).get("plan_codes"),
                  "product_availability": "Verified (True Platform core features); add-on features Unknown",
                  "account_entitlement": {"True Platform line": "Verified (subscription SKU)", "Katalon Studio": ("Verified (live KSE root)" if (own.get("studio") or {}).get("owned") else "Unknown: warehouse shows none; warehouse can miss add-ons"), "Runtime Engine": ("Verified" if (own.get("runtime_engine") or {}).get("owned") else "Unknown"), "TestCloud": ("Verified" if (own.get("testcloud") or {}).get("owned") else "Unknown: admin page needed"), "AI": "Unknown: admin page"},
                  "user_entitlement": "Verified for %s of %s assigned users: live TRUE_PLATFORM seat in dim_license_allocation (5 Dec)" % (len(us), s["licensed"]) if len(us) == s["licensed"] else "Partial: %s users found for %s assigned" % (len(us), s["licensed"]),
                  "permission": "Account roles verified per user; project roles verified per user (%s of %s licensed users lack a project role)" % (sum(1 for u in us if u["project_role_count"] == 0), len(us)),
                  "configuration": "Unknown: AI setting, Jira or ADO, TestCloud type, Release or Sprint"}
    return out


# ------------------------------------------------------------------ 5 evidence to decision rules
def evidence_map():
    cnt = collections.Counter()
    rows = [
        {"evidence": "Capability availability register (61 capabilities, 13 established, 1 partial, 1 unverified)", "file": "out/latest/capability_availability.json, evidence_validation_register.json", "grain": "capability", "coverage": "61 of 61 in scope", "timestamp": "docs validated 5 Dec 2026; release dates from notes to 19 Nov", "semantics": "Product-level availability only. Not account, user or configuration.", "intended_rule": "Gate 'availability' in strategy_engine (EV01)", "status": "Retrieved and validated, NOT consumed", "next": "Make the gate read the register, using 'established' as Verified and anything else as Unknown. Business-owner decision: confirm the gate semantics."},
        {"evidence": "EV07 failure evidence: pass, fail, error, skipped per account and week", "file": "out/latest/scan_executions.json", "grain": "account, 12 weeks (test results counted by execution status)", "coverage": "99 Adopting accounts; Operating not pulled", "timestamp": "pulled 3 Dec 2026", "semantics": "Execution-level status. SKIPPED reconciled for 8 accounts. Test-result-level counts are NOT available.", "intended_rule": "AS05 Failure Investigation entry condition (failure threshold is TODO, business decision)", "status": "Retrieved, NOT consumed", "next": "Threshold decision by Linh; until then AS05 stays Verify."},
        {"evidence": "Execution integrity (discrepancy accounts, SKIPPED reconciliation)", "file": "scan_executions integrity field, reconcile notes", "grain": "account", "coverage": "8 discrepancy accounts", "timestamp": "5 Dec 2026", "semantics": "Totals reconcile when SKIPPED is added; history not rewritten; no invented result counts.", "intended_rule": "Data-quality guard before any failure rule", "status": "Documented, not read by a rule", "next": "Show 'integrity checked' next to any failure claim."},
        {"evidence": "Per-user licence, role, project role, weekly actions", "file": "data/genie_raw/user_level_six_cases_2026-12-05.json (new)", "grain": "user", "coverage": "6 case accounts, 44 users", "timestamp": "5 Dec 2026", "semantics": "Live allocation, account role, project-scope role count, SUM(usetime) per week. Not the official active flag.", "intended_rule": "P02 access, P05 close users, sustained qualification", "status": "Retrieved today, review layer only", "next": "Business owner decides whether to pull all 78 accounts (same authorized source)."},
        {"evidence": "Operating account feature signals and failure counts", "file": "not pulled", "grain": "account", "coverage": "80 Operating accounts", "timestamp": "n/a", "semantics": "Same queries as the Adopting scan (fct_testops_user_activity, fct_execution)", "intended_rule": "Optimize and Expand entry and completion signals", "status": "Exists in the warehouse, not retrieved", "next": "Authorized pull with the Adopting scan queries; no new access needed."},
        {"evidence": "AI setting, add-on ownership, Jira or ADO, Release or Sprint", "file": "admin page only", "grain": "account", "coverage": "0", "timestamp": "n/a", "semantics": "Authoritative for entitlement and configuration", "intended_rule": "Entitlement and configuration gates", "status": "Not available to the engine", "next": "Authorized feed or admin-page check per account."}]
    return rows


def blocked_pairs():
    dp, pot = SR.operating(); out = []; c = collections.Counter()
    for p in pot:
        r = R[p["account_id"]]; cs = [x for x in r["candidates"] if x["strategy"] == p["strategy"].split(" ")[0]][0]
        refs = cs.get("capability_refs") or []; av = [CAPAV[i]["current_availability"] for i in refs if i in CAPAV]
        b = " ".join(p["blocked_by"]).lower()
        a_blk = "availability" in b; c_blk = "completion" in b; q_blk = "prerequisite" in b
        a_res = a_blk and bool(av) and all(x == "established" for x in av)
        cause = ("availability resolved by register (consumable now)" if a_res else "availability unresolved") if a_blk else ""
        out.append({"account_id": p["account_id"], "account": p["account"], "strategy": p["strategy"], "kind": p["kind"], "blocked_by_availability": a_blk, "availability_resolved_by_register": a_res, "blocked_by_completion_signal": c_blk, "blocked_by_prerequisite": q_blk,
                    "capability_ids": refs, "register_state": av, "what_would_unblock": "; ".join(x for x in [("read the availability register" if a_res else "availability needs docs validation" if a_blk else ""), ("pull the feature signal for this Operating account (existing queries)" if c_blk else ""), ("prerequisite step evidence" if q_blk else "")] if x)})
        c[("a_resolved" if a_res else "a_open") if a_blk else "a_none"] += 1
        c["comp" if c_blk else "no_comp"] += 1
    still = [x for x in out if (x["blocked_by_completion_signal"] or x["blocked_by_prerequisite"] or (x["blocked_by_availability"] and not x["availability_resolved_by_register"]))]
    return out, {"pairs": len(out), "availability_blocked": sum(1 for x in out if x["blocked_by_availability"]), "availability_resolved_by_register": sum(1 for x in out if x["availability_resolved_by_register"]), "completion_signal_blocked": sum(1 for x in out if x["blocked_by_completion_signal"]), "prerequisite_blocked": sum(1 for x in out if x["blocked_by_prerequisite"]), "still_blocked_after_register": len(still),
                 "forced_optimize_or_expand": 0, "note": "Reading the register would clear availability for some pairs only; a completion signal for Operating accounts is still unretrieved. No Optimize or Expand is forced."}


# ------------------------------------------------------------------ 6 cases and before/after
def before_after(part, met, cls):
    rows = []
    cl = {r["account_id"]: r for r in cls}
    for m in met:
        c = cl[m["account_id"]]; r = R[m["account_id"]]
        rows.append({"account_id": m["account_id"], "account": m["account"], "before_engine": {"intervention": r["intervention"], "kind": c["engine_kind"], "closes_gap_alone": r["participation"]["opportunity"]["closes_gap_alone"], "users_needed": m["users_needed_engine"]}, "after_review": {"primary": c["proposed_primary"] + " " + c["proposed_primary_name"], "secondary": c["secondary"], "max_users_who_could_qualify": c["potential_contribution"]["max_users_who_could_qualify"], "users_needed": m["users_needed_recomputed"], "qualified_last_week": m["qualified_last_full_week"]},
                     "decision_changed": "P02" in c["also_supported"], "why": ("Add an access check first: licensed users without a project role. Email and primary strategy unchanged." if "P02" in c["also_supported"] else "No change: evidence supports the engine kind"), "gap_closure_claim": "closes_gap_alone removed; potential contribution shown"})
    return rows


def case_cards(met, cls):
    mm = {m["account_id"]: m for m in met}; cc = {c["account_id"]: c for c in cls}; cards = []
    cur = {x["account_id"]: x for x in journey_cap_review()}
    spec = {
        "41024": {"workflow": "Reviewing results already uploaded from Studio or Runtime Engine (16,156 results in 12 weeks)", "intervention": "P03 first value, with P02 for the one user without a project role. Review results in True Platform.", "value": "The team sees the latest run results and what needs attention in one place.", "behaviour": "A licensed user opens results or a dashboard in True Platform.", "evidence": "Counted view actions by users other than the one active user, after the send date.", "journey": "Engine adds reports journey AS04 (3 emails). Keep email 1 only until participation moves."},
        "116473": {"workflow": "None established: no runs, no uploads, no test cases in 12 weeks", "intervention": "P03 first value for the admin owner; there is nothing to review yet. Hold the team-wide ask.", "value": "One first saved item in True Platform that the team can see.", "behaviour": "The owner creates or opens one item in True Platform.", "evidence": "A counted action by any of the 3 licensed users.", "journey": "None. The engine plans participation only."},
        "167701": {"workflow": "Automated runs started from True Platform (166) and report and dashboard views by several users", "intervention": "P05 usage development for 5 users near 15, with P04 for users who qualified earlier and stopped, and P06 for shared review.", "value": "More of the team join the weekly review the active users already do.", "behaviour": "Near users add saved actions in a week; lapsed users return.", "evidence": "Users at 15 in a full week rise from 0 toward 3 (adopting), 13 (operating).", "journey": "Participation only. Capability evidence is strong; no new capability is needed."},
        "208764": {"workflow": "Manual test cases exist (step q done); 5 results uploaded; no runs started from True Platform", "intervention": "P03 first value: run one manual test run, then review. P04 for the admin who acted on 22 Oct.", "value": "Results for the existing test cases appear in True Platform for everyone.", "behaviour": "A licensed user starts a manual run or opens results.", "evidence": "Run or view actions by new users after the send date.", "journey": "Engine plans AS04 reports. With only 5 results, reports have little to show; start with the run."},
        "115847": {"workflow": "Studio or Runtime Engine results uploaded (6,745 in 12 weeks); nobody opens them in True Platform", "intervention": "P04/P03: bring the 6 licensed users to the uploaded results. Not a new capability: a reports signal exists but is undated.", "value": "The uploaded results become a shared view of testing progress.", "behaviour": "A licensed user opens results or Trends in True Platform.", "evidence": "First counted view in 12 weeks by any licensed user.", "journey": "Engine plans AS04 S2 (Trends). Reports step is previously observed (undated); justified only as a new-participant reason."},
        "629950": {"workflow": "Manual test cases and 1 manual run started in True Platform; 632 results uploaded", "intervention": "P05 for the user at 13 counted actions in one week, plus P03 for 6 users with no action.", "value": "A second and third person join the manual run and review cycle already started.", "behaviour": "The user at 13 adds a few saved actions; others open the existing run.", "evidence": "Users at 15 in a full week rise from 0 toward 1 (adopting), 5 (operating).", "journey": "Participation only."}}
    for a in CASES:
        m = mm[a]; c = cc[a]; us = c["user_level"]; sp = spec[a]
        remaining = ["Adopting needs %s qualified user(s) at 15 actions in one week; now %s" % (m["required_adopting"], m["qualified_last_full_week"]), "Operating needs %s; assigned seats %s of purchased %s" % (m["required_operating"], m["assigned"], m["purchased"])]
        if m["assigned"] < m["required_operating"]: remaining.append("Assigned seats are below the required users: the stage cannot be reached without more assigned seats (internal, AM)")
        cards.append({"account_id": a, "account": nm(a), "program": m["program"], "target_participants": c["target_participants"]["who"] + ": %s" % c["target_participants"]["count"], "user_level": us, "relevant_workflow": sp["workflow"], "recommended_intervention": sp["intervention"], "customer_value": sp["value"], "expected_behaviour": sp["behaviour"],
                      "completion_evidence": sp["evidence"], "remaining_gap": remaining, "journey_note": sp["journey"], "action_completion": "Not observed (nothing sent)", "participation_improvement": "Baseline: %s recently active of %s licensed" % (m["recently_active_4w"], m["assigned"]), "gap_closure": "Qualified last week %s of %s required" % (m["qualified_last_full_week"], m["required_operating"]), "capability_levels": (cur.get(a) or {}).get("steps"), "scan_vs_user_level": {"scan_no_action_4w": AD[a]["us"][4], "user_level_no_action_4w": us["no_action_4w"], "scan_close": AD[a]["us"][3], "user_level_close": us["close_best_week_1_to_14"], "scan_qualified_any_4w": AD[a]["us"][2], "user_level_qualified_any_4w": us["qualified_any_week"], "note": "Official flag and raw sum of counted actions differ by a few users; the engine keeps the flag. Unresolved differences are listed, not hidden."}})
    return cards


BLOCKERS = [
    {"id": "B1", "blocker": "Stage-definition conflict (WATU stage vs ladder M10, sticky stage)", "owner": "Linh", "effect": "Threshold stays unchanged; metrics are shown both ways", "type": "business decision"},
    {"id": "B2", "blocker": "AI setting and add-on ownership live only on the admin page", "owner": "Linh or authorized feed", "effect": "AI features and add-on strategies stay Verify", "type": "access"},
    {"id": "B3", "blocker": "Failure threshold for AS05 is a business decision", "owner": "Linh", "effect": "EV07 data cannot drive a rule", "type": "business decision"},
    {"id": "B4", "blocker": "Per-user activity not stored for 72 of 78 accounts; sustained qualification unknown", "owner": "Linh to approve a pull", "effect": "Participation stays account-level outside the six cases", "type": "authorization (same Genie source)"},
    {"id": "B5", "blocker": "Per-feature view events (Reports vs Trends) are merged into one action", "owner": "Data team", "effect": "Capability completion capped at Recently Used", "type": "data availability"},
    {"id": "B6", "blocker": "Operating account feature signals not retrieved", "owner": "Linh to approve a pull", "effect": "78 Operating pairs stay Verify", "type": "authorization (existing queries)"},
    {"id": "B7", "blocker": "Jira, ADO, Release or Sprint connection not observable", "owner": "Product data", "effect": "AS06, AS07 stay Verify", "type": "data availability"}]


def build():
    met = metric_rows(); summ = reconcile_summary(met); cls, csum = participation_review(); a8 = as08_review(); jc = journey_cap_review(); em = evidence_map(); bp, bps = blocked_pairs(); ba = before_after(None, met, cls); cards = case_cards(met, cls)
    lvl = collections.Counter(r["ai_level"] for r in a8); newst = collections.Counter(r["proposed_status"] for r in a8)
    out = {"date": "2026-12-05", "mode": "shadow review v2", "nothing_sent": True, "lineage": LINEAGE, "metrics": met, "metric_summary": summ, "participation": cls, "participation_summary": csum, "capability_levels": LEVELS, "capability_rules": RULES,
           "as08": a8, "as08_summary": {"engine_complete": len(a8), "ai_level_counts": dict(lvl), "proposed_status_counts": dict(newst), "accounts_with_zero_ai_actions_4w": sum(1 for r in a8 if r["ai_actions_4w"] == 0)}, "journey_capabilities": jc,
           "entitlement_gates": GATES, "entitlement_capabilities": entitlement_matrix(), "entitlement_features": entitlement_rows(), "entitlement_cases": entitlement_cases(),
           "evidence_map": em, "blocked_pairs": bp, "blocked_summary": bps, "before_after": ba, "cases": cards, "blockers": BLOCKERS,
           "sources": {"user_level": UL["_meta"]}}
    s = json.dumps(out); assert not re.search(r"[\w.+-]+@[\w-]+\.(com|org|net|io|mx|fr)", s.replace("onboarding@katalon.com", "")), "address in v2 data"
    json.dump(out, open(os.path.join(LAT, "strategy_review_v2.json"), "w"), indent=1); return out


# ------------------------------------------------------------------ html
CSS2 = SR.CSS_EXTRA
JS = r"""
var D=DATA,PG={},TAB='sum';var e=function(x){return String(x==null?'':x).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})};
var J=function(x){return e(typeof x==='string'?x:JSON.stringify(x))};
function kv(o){return '<dl>'+Object.keys(o).map(function(k){return '<dt>'+e(k.replace(/_/g,' '))+'</dt><dd>'+J(o[k])+'</dd>'}).join('')+'</dl>'}
var TABS=[['sum','Summary'],['met','Metrics (78)'],['par','Participation (78)'],['cap','Capability completion'],['ent','Entitlement'],['evd','Evidence to rules'],['blk','Blocked Operating pairs (78)'],['ba','Before and after (78)'],['cas','Six cases'],['bl','Blockers']];
function rowsFor(t){
 if(t==='met')return {h:['Account','Purchased / assigned','Required (operating)','Qualified last week','Qualified any of 4 weeks','Users needed','Flags'],r:D.metrics.map(function(m){return {id:'m:'+m.account_id,c:[m.account,m.purchased+' / '+m.assigned,m.required_operating,m.qualified_last_full_week,m.qualified_in_any_week_4w,m.users_needed_engine,m.discrepancy_flags.length]}})};
 if(t==='par')return {h:['Account','Engine kind','Primary','Also supported','Target users','Users needed','Could qualify (max)'],r:D.participation.map(function(p){return {id:'p:'+p.account_id,c:[p.account,p.engine_kind.replace(/_/g,' '),p.proposed_primary+' '+p.proposed_primary_name,Object.keys(p.also_supported).filter(function(k){return k!==p.proposed_primary}).join(' '),p.target_participants.count,p.users_needed,p.potential_contribution.max_users_who_could_qualify]}})};
 if(t==='cap')return {h:['Account','Engine status','AI level','Reports level','Proposed status'],r:D.as08.map(function(a){return {id:'c:'+a.account_id,c:[a.account,a.engine_status,a.ai_level+' ('+a.ai_actions_4w+' actions)',a.reports_level,a.proposed_status]}})};
 if(t==='ent')return {h:['Capability','Availability','Account','User','Permission','Configuration'],r:D.entitlement_capabilities.map(function(c){return {id:'e:'+c.capability,c:[c.label||c.capability,c.availability.state,c.account_entitlement.state,c.user_entitlement.state,c.permission.state,c.configuration.state]}})};
 if(t==='evd')return {h:['Evidence','Grain','Coverage','Intended rule','Status'],r:D.evidence_map.map(function(x,i){return {id:'v:'+i,c:[x.evidence.slice(0,70),x.grain.slice(0,40),x.coverage,x.intended_rule.slice(0,50),x.status]}})};
 if(t==='blk')return {h:['Account','Strategy','Kind','Availability','Completion signal','Prerequisite'],r:D.blocked_pairs.map(function(b,i){return {id:'b:'+i,c:[b.account,b.strategy.slice(0,34),b.kind,b.blocked_by_availability?(b.availability_resolved_by_register?'blocked, register resolves':'blocked'):'clear',b.blocked_by_completion_signal?'unknown':'ok',b.blocked_by_prerequisite?'unknown':'ok']}})};
 if(t==='ba')return {h:['Account','Engine before','After review','Users needed','Changed'],r:D.before_after.map(function(b){return {id:'a:'+b.account_id,c:[b.account,b.before_engine.intervention+' / '+b.before_engine.kind.replace(/_/g,' '),b.after_review.primary,b.after_review.users_needed,b.decision_changed?'yes: access check':'no']}})};
 if(t==='cas')return {h:['Account','Target participants','Intervention'],r:D.cases.map(function(c){return {id:'k:'+c.account_id,c:[c.account,c.target_participants,c.recommended_intervention.slice(0,80)]}})};
 if(t==='bl')return {h:['ID','Blocker','Owner','Type'],r:D.blockers.map(function(b){return {id:'l:'+b.id,c:[b.id,b.blocker.slice(0,80),b.owner,b.type]}})};
}
function draw(){
 var h='<nav>'+TABS.map(function(t){return '<button data-t="'+t[0]+'" aria-pressed="'+(TAB===t[0])+'">'+e(t[1])+'</button>'}).join('')+'</nav>';
 if(TAB==='sum'){var m=D.metric_summary;h+='<p class="sub">Evidence and decision integrity correction. Shadow mode: nothing sent, no engine rule changed. Candidate eligibility, verified recommendation, content readiness and send eligibility stay separate.</p><h3>Metric reconciliation</h3><dl>'+m.explanations.map(function(x){return '<dt>'+e(x.item)+'</dt><dd>'+e(x.cause)+' '+e(x.resolution)+'</dd>'}).join('')+'</dl><h3>Counts</h3>'+kv({accounts:m.accounts,assigned_below_required_users:m.assigned_below_required_users,engine_arithmetic_inconsistent:m.engine_arithmetic_inconsistent,flag_vs_action_evidence_differs:m.flag_vs_action_evidence_differs,eligible_candidate_accounts:m.candidate_eligible_accounts+' ('+m.candidate_eligible_adopting+' Adopting, '+m.candidate_eligible_operating+' Operating)',capability_recommendations:m.capability_recommendations})+'<h3>Participation</h3>'+kv(D.participation_summary)+'<h3>AS08 completion review</h3>'+kv(D.as08_summary)+'<h3>Operating blocked pairs</h3>'+kv(D.blocked_summary)+'<h3>Metric lineage</h3><table><thead><tr><th>Field</th><th>Source</th><th>Window</th><th>Meaning</th></tr></thead><tbody>'+D.lineage.map(function(l){return '<tr><td>'+e(l[0])+'</td><td>'+e(l[1])+'</td><td>'+e(l[2])+'</td><td>'+e(l[3])+'</td></tr>'}).join('')+'</tbody></table><h3>Capability levels</h3><p>'+D.capability_levels.map(e).join(' &rarr; ')+'</p>'+kv(D.capability_rules)+'<h3>Journeys that recommend a previously observed capability</h3>'+D.journey_capabilities.map(function(j){return '<details><summary><b>'+e(j.account)+'</b></summary>'+j.steps.map(function(s){return '<p><b>'+e(s.feature)+'</b>: '+e(s.level)+'. '+e(s.evidence)+'. '+e(s.decision)+'</p>'}).join('')+'</details>'}).join('')}
 else{var R=rowsFor(TAB),n=R.r.length,p=PG[TAB]||0;h+='<table><thead><tr>'+R.h.map(function(x){return '<th>'+e(x)+'</th>'}).join('')+'</tr></thead><tbody>'+R.r.slice(p*10,p*10+10).map(function(r){return '<tr class="row" data-id="'+e(r.id)+'">'+r.c.map(function(c){return '<td>'+e(c)+'</td>'}).join('')+'</tr>'}).join('')+'</tbody></table><div class="pg"><button data-p="-1">Prev</button><span> Page '+(p+1)+' of '+Math.max(1,Math.ceil(n/10))+' &middot; '+n+' rows </span><button data-p="1">Next</button></div>'}
 document.getElementById('left').innerHTML=h}
function users(a){var u=(D.users||{})[a];return u?'<h3>Users (pseudonymous ids, 2 Nov to 29 Nov weekly counted actions)</h3><table><thead><tr><th>User</th><th>Account role</th><th>Weeks 1-4</th><th>Project roles</th></tr></thead><tbody>'+u.map(function(x){return '<tr><td>'+e(x.user.slice(0,6))+'</td><td>'+e(x.account_role)+'</td><td>'+e(x.weekly_actions_w1_to_w4.join(' / '))+'</td><td>'+e(x.project_role_count)+'</td></tr>'}).join('')+'</tbody></table>':''}
function open_(id){var t=id.split(':'),k=t[0],v=t.slice(1).join(':'),h='',f=function(L,key,val){return L.filter(function(x){return x[key]===val})[0]};
 if(k==='m'){var m=f(D.metrics,'account_id',v);h='<h2>'+e(m.account)+'</h2>'+kv(m)}
 else if(k==='p'){var p=f(D.participation,'account_id',v);h='<h2>'+e(p.account)+'</h2>'+kv(p)+users(v)}
 else if(k==='c'){var a=f(D.as08,'account_id',v);h='<h2>'+e(a.account)+'</h2>'+kv({engine_status:a.engine_status,proposed_status:a.proposed_status,why:a.why,configuration:a.configuration_state})+'<h3>Steps</h3>'+a.steps.map(function(s){return '<p><b>'+e(s.step)+'</b>: engine '+e(s.engine)+', evidence level '+e(s.level)+'. '+e(s.evidence)+'</p>'}).join('')+'<h3>Dated evidence</h3>'+J(a.dated_evidence)}
 else if(k==='e'){var c=f(D.entitlement_capabilities,'capability',v);h='<h2>'+e(c.label||c.capability)+'</h2>'+kv(c)}
 else if(k==='v'){h='<h2>Evidence</h2>'+kv(D.evidence_map[+v])}
 else if(k==='b'){h='<h2>Blocked pair</h2>'+kv(D.blocked_pairs[+v])}
 else if(k==='a'){var b=f(D.before_after,'account_id',v);h='<h2>'+e(b.account)+'</h2>'+kv(b)}
 else if(k==='k'){var c2=f(D.cases,'account_id',v);var ec=D.entitlement_cases[v];h='<h2>'+e(c2.account)+'</h2>'+kv({target_participants:c2.target_participants,relevant_workflow:c2.relevant_workflow,recommended_intervention:c2.recommended_intervention,customer_value:c2.customer_value,expected_behaviour:c2.expected_behaviour,completion_evidence:c2.completion_evidence,remaining_gap:c2.remaining_gap,journey_note:c2.journey_note,action_completion:c2.action_completion,participation_improvement:c2.participation_improvement,gap_closure:c2.gap_closure,capability_levels:c2.capability_levels,scan_vs_user_level:c2.scan_vs_user_level,user_level_summary:c2.user_level})+'<h3>Entitlement gates</h3>'+kv(ec)+users(v)}
 else if(k==='l'){h='<h2>'+e(v)+'</h2>'+kv(f(D.blockers,'id',v))}
 var dr=document.getElementById('drawer');dr.innerHTML='<button class="x" id="cl">Close</button>'+h;dr.classList.add('open')}
document.addEventListener('click',function(ev){var t=ev.target.closest('[data-t]'),r=ev.target.closest('tr.row'),p=ev.target.closest('[data-p]');
 if(ev.target.id==='cl'){document.getElementById('drawer').classList.remove('open');return}
 if(t){TAB=t.dataset.t;draw()}else if(p){var n=rowsFor(TAB).r.length,m=Math.ceil(n/10);PG[TAB]=Math.max(0,Math.min(m-1,(PG[TAB]||0)+(+p.dataset.p)));draw()}else if(r)open_(r.dataset.id)});
draw();"""


def write_html(o):
    o = dict(o); o["users"] = {a: [{k: v for k, v in u.items() if k in ("user", "account_role", "weekly_actions_w1_to_w4", "project_role_count")} for u in user_rows(a)] for a in CASES}
    data = json.dumps(o).replace("</", "<\\/")
    h = '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Customer strategy review v2 (shadow)</title><style>' + CSS2 + '</style></head><body><header><h1>Customer strategy review &middot; evidence and decision integrity &middot; shadow &middot; 5 Dec 2026</h1></header><main><div id="left"></div></main><aside id="drawer"></aside><script>var DATA=' + data + ';' + JS + '</script></body></html>'
    assert not re.search(r"[\w.+-]+@[\w-]+\.(com|org|net|io|mx|fr)", h.replace("onboarding@katalon.com", ""))
    open(os.path.join(LAT, "strategy_review.html"), "w").write(h)


if __name__ == "__main__":
    o = build(); write_html(o)
    print(json.dumps({"summary": o["metric_summary"], "participation": o["participation_summary"], "as08": o["as08_summary"], "blocked": o["blocked_summary"], "changed": sum(1 for b in o["before_after"] if b["decision_changed"])}, indent=1)[:4000])
