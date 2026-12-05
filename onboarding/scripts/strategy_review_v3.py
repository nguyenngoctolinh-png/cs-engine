"""Evidence completion and workflow strategy review (read-only, shadow). Consumes existing and newly retrieved Genie evidence.
Changes no engine rule, threshold or template. Writes out/latest/strategy_review_v3.json, strategy_review.html (standalone) and docs/strategy_review_v3.md (aggregates only)."""
import json, os, re, math, collections, sys, datetime, statistics
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strategy_review_v2 as V2
SR, E = V2.SR, V2.E
R, SC, AD, WK = SR.R, SR.SC, SR.AD, SR.WK
ROOT, LAT, nm = SR.ROOT, SR.LAT, SR.nm
PART, CASES = V2.PART, V2.CASES
GR = os.path.join(ROOT, "data", "genie_raw")


def L(n):
    return json.load(open(os.path.join(GR, n)))


UL78 = L("user_level_78_2026-12-05.json"); ACAT = L("action_categories_158_2026-12-05.json"); EVW = L("ev07_weekly_99_2026-12-05.json"); EVR = L("ev07_repeat_failures_99_2026-12-05.json"); OPW = L("operating_workflow_80_2026-12-05.json")
SCANX = json.load(open(os.path.join(LAT, "scan_executions.json")))
IDS = json.load(open("/tmp/idlists.json")) if os.path.exists("/tmp/idlists.json") else None
W4 = ["2 Nov", "9 Nov", "16 Nov", "23 Nov"]
WIN_START, WIN_END = 20261102, 20261129


def d20(s):
    assert len(s.split()) <= 20, ("over 20 words", len(s.split()), s)
    return s


def truthy(x):
    return str(x).lower() in ("1", "true")


def num(x):
    try:
        return int(x)
    except (TypeError, ValueError):
        return 0


# ------------------------------------------------------------------ user-level (78 accounts)
U78 = collections.defaultdict(list)
for row in UL78["rows"]:
    r = dict(zip(UL78["columns"], row))
    r["w"] = [num(r["usetime_w20261102"]), num(r["usetime_w20261109"]), num(r["usetime_w20261116"]), num(r["usetime_w20261123"])]
    r["f"] = [truthy(r["tp_active_w20261102"]), truthy(r["tp_active_w20261109"]), truthy(r["tp_active_w20261116"]), truthy(r["tp_active_w20261123"])]
    r["role_n"] = num(r["project_role_count"]); r["last_a"] = num(r["last_action_date_id"]) or None; r["first_a"] = num(r["first_action_date_id"]) or None; r["last_l"] = num(r["last_login_date_id"]) or None
    U78[r["account_id"]].append(r)


def ul_stats(a):
    us = U78.get(a, [])
    n = len(us)
    if not n:
        return None
    raw_q = [sum(1 for u in us if u["w"][i] >= 15) for i in range(4)]; flag_q = [sum(1 for u in us if u["f"][i]) for i in range(4)]
    anyq = [u for u in us if max(u["w"]) >= 15]; sust = [u for u in us if sum(1 for x in u["w"] if x >= 15) >= 2]
    close = [u for u in us if 0 < max(u["w"]) < 15]; zero = [u for u in us if sum(u["w"]) == 0]
    never = [u for u in zero if not u["last_a"]]; hist = [u for u in zero if u["last_a"] and u["last_a"] < WIN_START]; post = [u for u in zero if u["last_a"] and u["last_a"] > WIN_END]
    lapsed = [u for u in anyq if u["w"][3] < 15]
    norole = [u for u in us if u["role_n"] == 0]
    auth = [u for u in us if u["last_l"] and u["last_l"] >= 20260907]
    acted12 = [u for u in us if u["last_a"] and u["last_a"] >= 20260907]
    eff = [u for u in us if u["role_n"] > 0 and u["last_a"] and u["last_a"] >= 20260907]
    admins = [u for u in us if "Admin" in (u["account_roles"] or "")]
    return {"users": n, "raw_at_15_by_week": raw_q, "flag_by_week": flag_q, "raw_any_week": len(anyq), "flag_any_week": sum(1 for u in us if any(u["f"])), "sustained_2_of_4": len(sust), "close_1_to_14": len(close),
            "no_action_4w": len(zero), "never_acted": len(never), "acted_before_window_only": len(hist), "acted_after_window": len(post), "qualified_then_lapsed": len(lapsed), "active_4w": n - len(zero),
            "without_project_role": len(norole), "authentication_observed_12w": len(auth), "action_observed_12w": len(acted12), "effective_access_observed": len(eff), "admins": len(admins), "admins_active_4w": sum(1 for u in admins if sum(u["w"]) > 0),
            "flag_below_15_raw": sum(1 for u in us for i in range(4) if u["f"][i] and u["w"][i] < 15), "raw_15_not_flagged": sum(1 for u in us for i in range(4) if (not u["f"][i]) and u["w"][i] >= 15)}


UL = {a: ul_stats(a) for a in PART}
assert all(UL[a] for a in PART), "user-level coverage must be 78 of 78"


# ------------------------------------------------------------------ 1 metric reconciliation v3
def wk_series(a):
    return sorted([(x[0], x[1]) for x in (WK.get(a) or [])])


def lifecycle_split():
    rows = []
    for a in PART:
        s = SC[a]; at15 = s["users"]["at_15"]; need_ad = s["need_adopting"]; meets = at15 >= need_ad
        ser = wk_series(a); prior = [w for d, w in ser if d < 20261123]; est = any(w >= need_ad for w in prior)
        tgt = s["target"]
        if meets and tgt == "operating": obj = "advance"
        elif meets: obj = "hold"
        elif est: obj = "recover"
        else: obj = "develop"
        health = "meeting the Adopting threshold" if meets else ("below it, met it earlier in the 12 weeks" if est else "below it, not met in the 12 weeks")
        rows.append({"account_id": a, "account": nm(a), "lifecycle_stage": s["stage"], "stage_target": tgt, "required_adopting": need_ad, "qualified_last_full_week": at15, "usage_health": health, "met_adopting_earlier_12w": est, "intervention_objective": obj, "weekly_flag_series_12w": [w for d, w in ser]})
    return rows


def recon_rows():
    met = {m["account_id"]: m for m in V2.metric_rows()}; out = []
    for a in PART:
        m = met[a]; u = UL[a]; us = AD[a]["us"]
        causes = []
        if m["qualified_in_any_week_4w"] < m["best_weekly_qualified_4w"]:
            fm = max(u["flag_by_week"])
            if fm < m["best_weekly_qualified_4w"]: causes.append("scan best-week flag count (%s) includes users who no longer hold a live seat; live-seat users flagged in that week: %s" % (m["best_weekly_qualified_4w"], fm))
            if u["flag_any_week"] > u["raw_any_week"]: causes.append("official flag fired below 15 raw usetime for %s user-weeks" % u["flag_below_15_raw"])
            if not causes: causes.append("window or timing difference")
        fl = []
        if m["qualified_last_full_week"] != m["qualified_last_week_by_counted_actions"]:
            fl.append("last-week flag %s vs counted-action count %s; user-level: flagged %s, raw 15+ %s" % (m["qualified_last_full_week"], m["qualified_last_week_by_counted_actions"], u["flag_by_week"][3], u["raw_at_15_by_week"][3]))
        zs = us[4]; zu = u["no_action_4w"]
        out.append({"account_id": a, "account": nm(a), "licensed_scan": us[0], "users_live_seat_user_level": u["users"], "zero_action_scan": zs, "zero_action_user_level": zu, "zero_action_differs": zs != zu,
                    "best_weekly_flag_scan": m["best_weekly_qualified_4w"], "flag_any_week_user_level": u["flag_any_week"], "raw_any_week_user_level": u["raw_any_week"], "scan_any_week": m["qualified_in_any_week_4w"],
                    "any_below_best": m["qualified_in_any_week_4w"] < m["best_weekly_qualified_4w"], "any_below_best_cause": causes, "flag_vs_counted_last_week": fl, "after_window_actions": u["acted_after_window"]})
    return out


def reconcile_v3():
    ls = lifecycle_split(); rr = recon_rows()
    tgt = [r for r in ls if r["stage_target"] == "adopting"]; below = [r for r in tgt if r["qualified_last_full_week"] < r["required_adopting"]]
    split = collections.Counter((r["stage_target"], "meets" if r["qualified_last_full_week"] >= r["required_adopting"] else "below", r["intervention_objective"]) for r in ls)
    anyb = [r for r in rr if r["any_below_best"]]; flg = [r for r in rr if r["flag_vs_counted_last_week"]]
    zdiff = [r for r in rr if r["zero_action_differs"]]
    for r in zdiff:
        r["status"] = "explained: licence population differs (scan %s, live seats %s)" % (r["licensed_scan"], r["users_live_seat_user_level"]) if r["licensed_scan"] != r["users_live_seat_user_level"] else "residual of %s user(s): scan counts more users as active; cause not traceable from stored counts" % abs(r["zero_action_scan"] - r["zero_action_user_level"])
    a8 = V2.as08_review(); ai0 = [r for r in a8 if r["ai_actions_4w"] == 0]
    sg = "167701"; u = U78[sg]; zero_sg = [x for x in u if sum(x["w"]) == 0]
    sgi = {"account": nm(sg), "definitions": [
        {"count": AD[sg]["us"][4], "name": "scan: licensed users with no counted action", "population": "licensed %s (scan)" % AD[sg]["us"][0], "window": "4 weeks 2-29 Nov", "source": "scan_adopting (Genie 4 Dec)"},
        {"count": UL[sg]["no_action_4w"], "name": "user level: SUM(usetime) = 0 for four weekly values", "population": "%s users holding a live seat" % UL[sg]["users"], "window": "4 Mondays 2, 9, 16, 23 Nov", "source": "user_level_78 (Genie 5 Dec)"},
        {"count": 4, "name": "next-step rule: licensed_dormant_30d", "population": "licensed 17, active 13 in 30 days", "window": "30 days to the pull date, not the 4-week window", "source": "scan_adopting next_feature evidence"}],
        "explanation": "Same licensed population (17) and the same 4-week window end (29 Nov). The scan counts 2 more users as active (1 qualified, 1 close) than the user-level pull. No user acted after 29 Nov, so timing does not explain it. The scan stores counts, not users, so the residual of 2 users cannot be traced. The 30-day count of 4 uses a longer window ending on the pull date.",
        "status": "residual of 2 users, not traceable from stored aggregates; the user-level pull (5 Dec) is the finer evidence and is used for decisions",
        "zero_with_action_after_window": sum(1 for x in zero_sg if x["last_a"] and x["last_a"] > WIN_END)}
    return {"lifecycle_split": ls, "summary": {"participation_accounts": len(ls), "stage_adopting": sum(1 for r in ls if r["lifecycle_stage"] == "ADOPTING"), "target_adopting": len(tgt), "target_adopting_below_adopting_threshold": len(below),
            "target_adopting_meeting_threshold": len(tgt) - len(below), "objective_counts": dict(collections.Counter(r["intervention_objective"] for r in ls)), "split": [{"target": k[0], "adopting_threshold": k[1], "objective": k[2], "accounts": v} for k, v in sorted(split.items())]},
            "any_below_best": anyb, "flag_vs_counted": flg, "zero_action_differences": zdiff, "flag_raw_check": {"user_weeks_flag_below_15_raw": sum(UL[a]["flag_below_15_raw"] for a in PART), "user_weeks_raw_15_not_flagged": sum(UL[a]["raw_15_not_flagged"] for a in PART), "accounts_affected": sum(1 for a in PART if UL[a]["flag_below_15_raw"]), "reading": "The official weekly flag fires for some users below 15 raw counted usetime and never the other way. This is the cause of the six any-week-below-best accounts and the five flag-vs-count accounts. The upstream flag rule is not stored; it is reported, not corrected."}, "as08": {"interim_count": 15, "final_count": len(ai0), "accounts": [r["account"] for r in ai0],
            "cause": "The interim 15 was a manual tally. The code counts ai_actions_4w = 0 on the AS08 review, which gives %s; the list is reproducible from strategy_review_v2.as08_review()." % len(ai0)}, "safeguard": sgi,
            "rows": rr, "findings": [
        "All 78 participation accounts hold lifecycle stage ADOPTING. Stage is sticky, so it records the highest level ever reached, not current health.",
        "%s accounts have stage_target = adopting (Operating is not feasible next); %s of them are below the Adopting threshold in the last full week. Those are recovery or development cases, not advance cases." % (len(tgt), len(below)),
        "Lifecycle thresholds stay unchanged until the stage-definition conflict is decided (definitions/stage_lens_conflict.md)."]}


# ------------------------------------------------------------------ 2 user-level participation analysis
def participation_users():
    rows = []
    for a in PART:
        u = UL[a]; s = SC[a]
        pools = {"first_value": u["never_acted"], "return": u["acted_before_window_only"], "usage_development": u["close_1_to_14"], "recover_lapsed_qualifiers": u["qualified_then_lapsed"], "no_project_role": u["without_project_role"], "active": u["active_4w"]}
        rows.append({"account_id": a, "account": nm(a), "program": s["program"], "licensed_users": u["users"], "required_next_stage": s["need_operating"], "required_adopting": s["need_adopting"], "pools": pools,
                     "qualified_any_week_raw": u["raw_any_week"], "sustained_2_of_4": u["sustained_2_of_4"], "authentication_observed_12w": u["authentication_observed_12w"], "effective_access_observed": u["effective_access_observed"],
                     "admins": u["admins"], "admins_active_4w": u["admins_active_4w"], "acted_after_window": u["acted_after_window"]})
    tot = collections.Counter()
    for r in rows:
        for k, v in r["pools"].items(): tot[k] += v
        tot["users"] += r["licensed_users"]
    return rows, {"accounts": len(rows), "users": tot["users"], "pool_totals": {k: v for k, v in tot.items() if k != "users"}, "accounts_with_no_active_user_4w": sum(1 for r in rows if r["pools"]["active"] == 0),
                  "accounts_with_returning_users": sum(1 for r in rows if r["pools"]["return"] > 0), "accounts_with_users_without_project_role": sum(1 for r in rows if r["pools"]["no_project_role"] > 0),
                  "accounts_with_lapsed_qualifiers": sum(1 for r in rows if r["pools"]["recover_lapsed_qualifiers"] > 0), "accounts_where_admin_is_only_active": sum(1 for r in rows if r["pools"]["active"] > 0 and r["admins_active_4w"] == r["pools"]["active"])}


# ------------------------------------------------------------------ 3 evidence coverage register
def coverage_register():
    ac_ids = {r[0] for r in ACAT["rows"]}
    ops = {a for a in R if R[a].get("mode")}
    return [
        {"source": "user_level_six_cases_2026-12-05", "table": "fct_user_usage, fct_trueplatform_user_active_action, dim_license_allocation, bridge_account_user", "grain": "user x week (hashed id)", "window": "4 weeks 2-29 Nov; last action 12 weeks", "coverage": "6 accounts, 44 users", "retrieved": "2026-12-05", "status": "complete", "limits": "pseudonymous ids; no emails"},
        {"source": "user_level_78_2026-12-05", "table": "same tables via Genie conversation d158ee32", "grain": "user (hashed id): weekly usetime and official flag x4, roles, seat start, first/last action, last login", "window": "4 Mondays 2-23 Nov; first/last action all time", "coverage": "%s accounts, %s users: all 78 participation accounts" % (len(UL78["rows"] and U78), len(UL78["rows"])), "retrieved": "2026-12-05", "status": "complete", "limits": "live seat holders only; users who lost a seat are absent; no per-category split"},
        {"source": "action_categories_158_2026-12-05", "table": "fct_trueplatform_user_active_action", "grain": "account x action category", "window": "4w 2-29 Nov; 12w 7 Sep-29 Nov; first/last all time", "coverage": "%s of 158 accounts have at least one counted action; accounts with none have no row" % len(ac_ids & (set(PART) | ops)), "retrieved": "2026-12-05", "status": "complete for the grain", "limits": "7 categories; Reports, Dashboards and Trends are merged into view_report and view_dashboard"},
        {"source": "operating_workflow_80_2026-12-05", "table": "dim_test_case, fct_execution, stg_testops__execution, dim_testops_project, fct_user_usage, fct_testops_user_activity", "grain": "account (aggregates; no user ids)", "window": "12w and 4w as above", "coverage": "80 of 80 Operating accounts", "retrieved": "2026-12-05", "status": "complete", "limits": "no updated_at on dim_test_case so maintenance is not observable; uploaded runs is a proxy; integrations are configuration only; no per-user split"},
        {"source": "ev07_weekly_99_2026-12-05", "table": "fct_execution joined to dim_account", "grain": "account x Monday week", "window": "12 weeks 7 Sep-29 Nov", "coverage": "99 of 99 Adopting accounts, 1,188 rows", "retrieved": "2026-12-05", "status": "complete", "limits": "execution grain; True Platform, Studio and KRE combined; no stopped status; no test-vs-infrastructure split"},
        {"source": "ev07_repeat_failures_99_2026-12-05", "table": "fct_test_result joined to dim_account", "grain": "account (distinct test cases)", "window": "4 weeks 2-29 Nov", "coverage": "99 of 99", "retrieved": "2026-12-05", "status": "complete", "limits": "pass-after-fail is within the window only; test case ids not shown"},
        {"source": "scan_executions (existing)", "table": "fct_execution", "grain": "account totals", "window": "12 weeks", "coverage": "99", "retrieved": "2026-12-04/05", "status": "complete, integrity reconciled", "limits": "totals only; the weekly pull above adds the series"},
        {"source": "capability_availability and evidence_validation_register", "table": "release notes and catalog", "grain": "capability", "window": "n/a", "coverage": "validated register", "retrieved": "earlier", "status": "validated, now read in shadow evaluation", "limits": "engine gate not changed"},
        {"source": "Not retrievable from the authorized source", "table": "admin page", "grain": "n/a", "window": "n/a", "coverage": "0", "retrieved": "n/a", "status": "unknown", "limits": "AI setting, add-on ownership, role per capability, Jira/Sprint/Release use; per-feature Reports vs Trends events"}]


# ------------------------------------------------------------------ 4 access and entitlement semantics
SEM = [
    {"evidence": "Licence assignment verified", "meaning": "A live seat row exists for the user (dim_license_allocation is_live).", "source": "user-level rows", "gate_fed": "User entitlement", "sufficient_alone": False},
    {"evidence": "Role assignment verified", "meaning": "The user holds at least one project role (bridge_account_user is_project_scope).", "source": "user-level rows", "gate_fed": "Permission", "sufficient_alone": False},
    {"evidence": "Authentication observed", "meaning": "A login within the 12 weeks (last_true_platform_login_at). Shows the person can sign in, not that they can use a feature.", "source": "user-level rows", "gate_fed": "none on its own", "sufficient_alone": False},
    {"evidence": "Effective product access verified", "meaning": "Licence and project role and a counted product action observed in the 12 weeks. Licence plus role alone never counts.", "source": "user-level rows", "gate_fed": "User entitlement and Permission together", "sufficient_alone": True}]
BLOCK_RULES = [
    {"unknown": "AI setting on the admin page", "blocks": "AI-dependent strategy steps only (AI test case generation, AI failure analysis, AI chat)", "does_not_block": "Authoring, execution, review, scheduling, dashboards"},
    {"unknown": "Add-on ownership (TestCloud type, Live Testing, KRE, Private Device)", "blocks": "Steps that need that add-on", "does_not_block": "Core steps that run without it"},
    {"unknown": "Capability availability (validated register)", "blocks": "Only capabilities the register does not clear", "does_not_block": "Capabilities the register clears; read in shadow evaluation"},
    {"unknown": "Merged view events", "blocks": "Feature-level completion for Reports, Dashboards, Trends", "does_not_block": "Capability-family usage (review), which the merged action supports"}]


def access_summary():
    users = [u for a in PART for u in U78[a]]
    n = len(users)
    lic = n; role = sum(1 for u in users if u["role_n"] > 0); auth = sum(1 for u in users if u["last_l"] and u["last_l"] >= 20260907)
    eff = sum(1 for u in users if u["role_n"] > 0 and u["last_a"] and u["last_a"] >= 20260907)
    lr = sum(1 for u in users if u["role_n"] > 0)
    lr_noact = sum(1 for u in users if u["role_n"] > 0 and not (u["last_a"] and u["last_a"] >= 20260907))
    acc_state = collections.Counter()
    for a in PART:
        u = UL[a]
        acc_state["effective access observed for every licensed user" if u["effective_access_observed"] == u["users"] else ("for some users" if u["effective_access_observed"] else "for no user")] += 1
    return {"users": n, "licence_assignment_verified": lic, "role_assignment_verified": role, "authentication_observed_12w": auth, "effective_access_observed": eff, "licence_and_role_but_no_action_12w": lr_noact,
            "accounts_by_effective_access": dict(acc_state), "reading": "Licence plus role is not access: %s users hold both and show no counted action in 12 weeks, so their effective access stays unknown." % lr_noact}


# ------------------------------------------------------------------ 5 EV07 descriptive analysis
def pct(vals, p):
    v = sorted(vals)
    if not v: return None
    k = (len(v) - 1) * p; f = math.floor(k); c = min(f + 1, len(v) - 1)
    return round(v[f] + (v[c] - v[f]) * (k - f), 4)


def ev07():
    wk = collections.defaultdict(dict); cols = EVW["columns"]
    for r in EVW["rows"]:
        d = dict(zip(cols, r)); wk[d["account_id"]][d["week_start"]] = {k: num(v) for k, v in d.items() if k not in ("account_id", "week_start")}
    rep = {r[0]: (num(r[1]), num(r[2])) for r in EVR["rows"]}
    weeks = sorted({w for a in wk for w in wk[a]}); assert len(weeks) == 12, weeks
    rows = []
    for a in sorted(wk, key=int):
        s = [wk[a].get(w, {}) for w in weeks]
        def tot(sl, k): return sum(x.get(k, 0) for x in sl)
        p8, l4 = s[:8], s[8:]
        def rate(sl):
            c = tot(sl, "passed_count") + tot(sl, "failed_count") + tot(sl, "error_count")
            return round((tot(sl, "failed_count") + tot(sl, "error_count")) / c, 4) if c else None
        def inter(sl):
            t = tot(sl, "total_executions")
            return round((tot(sl, "incomplete_count") + tot(sl, "not_run_count") + tot(sl, "unknown_count")) / t, 4) if t else None
        wrate = [rate([x]) for x in s]; fail_w = sum(1 for x in s if x.get("failed_count", 0) + x.get("error_count", 0) > 0)
        r8, r4 = rate(p8), rate(l4); delta = round(r4 - r8, 4) if (r4 is not None and r8 is not None) else None
        e12 = tot(s, "error_count"); t12 = tot(s, "total_executions")
        f3, fp = rep.get(a, (0, 0)); sx = SCANX["accounts"].get(a, {})
        if tot(s, "failed_count") + e12 == 0: pattern = "no failures observed"
        elif f3 == 0: pattern = "isolated failures"
        elif fp == 0: pattern = "repeating, no pass after fail observed"
        else: pattern = "repeating, with pass after fail observed"
        rows.append({"account_id": a, "account": nm(a), "executions_12w": t12, "executions_4w": tot(l4, "total_executions"), "completed_4w": tot(l4, "passed_count") + tot(l4, "failed_count") + tot(l4, "error_count"), "failed_4w": tot(l4, "failed_count"), "error_4w": tot(l4, "error_count"),
                     "failure_rate_8w_before": r8, "failure_rate_4w": r4, "trend_pp": None if delta is None else round(delta * 100, 1), "weeks_with_failures_of_12": fail_w, "weekly_failure_rate": wrate,
                     "interruption_share_4w": inter(l4), "interruption_share_12w": inter(s), "skipped_12w": tot(s, "skipped_count"), "error_share_12w": round(e12 / t12, 4) if t12 else None,
                     "tests_failing_3plus_days_4w": f3, "tests_failed_then_passed_4w": fp, "pattern": pattern, "true_platform_started_executions_12w": tot(s, "true_platform_count"),
                     "scan_total_12w": sx.get("total_12w"), "weekly_total_matches_scan": sx.get("total_12w") == t12})
    big = [r for r in rows if r["completed_4w"] >= 50 and r["failure_rate_4w"] is not None]
    fr4 = [r["failure_rate_4w"] for r in big]; i4 = [r["interruption_share_4w"] for r in big if r["interruption_share_4w"] is not None]; er = [r["error_share_12w"] for r in rows if r["error_share_12w"] is not None]
    r3 = [r["tests_failing_3plus_days_4w"] for r in big]
    dist = {"basis": "accounts with at least 50 completed executions in the last 4 weeks (%s of 99)" % len(big), "failure_rate_4w": {p: pct(fr4, q) for p, q in (("p50", .5), ("p75", .75), ("p90", .9))},
            "interruption_share_4w": {p: pct(i4, q) for p, q in (("p50", .5), ("p75", .75), ("p90", .9))}, "tests_failing_3plus_days": {p: pct(r3, q) for p, q in (("p50", .5), ("p75", .75), ("p90", .9))}, "error_share_12w_p90": pct(er, .9)}
    crit = [{"id": "I1", "criterion": "Failure rate in the last 4 weeks is above the distribution p90 AND at least 10 points above the account's own previous 8 weeks", "why": "Separates a rise from a customer whose rate is normally high"},
            {"id": "I2", "criterion": "Failure rate above p90 in 4 weeks AND stable (within 5 points) against its own baseline: a chronic pattern", "why": "Chronic failures are a different conversation from a new regression"},
            {"id": "I3", "criterion": "Tests failing on 3 or more days above the p90 count AND no pass-after-fail signal", "why": "Repeats without resolution may mean results are not being acted on; unconfirmed"},
            {"id": "I4", "criterion": "Interruption share (incomplete, not run, unknown) above p90 in 4 weeks", "why": "Runs that do not finish are not test failures"},
            {"id": "I5", "criterion": "Error share above p90 over 12 weeks", "why": "ERROR status is the closest observable proxy for execution problems; not confirmed as infrastructure"}]
    p90f, p90i, p90r, p90e = dist["failure_rate_4w"]["p90"], dist["interruption_share_4w"]["p90"], dist["tests_failing_3plus_days"]["p90"], dist["error_share_12w_p90"]
    cand = []
    for r in big:
        why = []
        if r["failure_rate_4w"] > p90f and r["trend_pp"] is not None and r["trend_pp"] >= 10: why.append("I1")
        if r["failure_rate_4w"] > p90f and r["trend_pp"] is not None and abs(r["trend_pp"]) <= 5: why.append("I2")
        if r["tests_failing_3plus_days_4w"] > p90r and r["tests_failed_then_passed_4w"] == 0: why.append("I3")
        if r["interruption_share_4w"] is not None and r["interruption_share_4w"] > p90i: why.append("I4")
        if r["error_share_12w"] is not None and r["error_share_12w"] > p90e: why.append("I5")
        if why: cand.append({"account_id": r["account_id"], "account": r["account"], "criteria": why, "failure_rate_4w": r["failure_rate_4w"], "trend_pp": r["trend_pp"], "tests_failing_3plus_days": r["tests_failing_3plus_days_4w"], "interruption_share_4w": r["interruption_share_4w"]})
    pat = collections.Counter(r["pattern"] for r in rows)
    return {"accounts": rows, "distribution": dist, "criteria": crit, "investigation_candidates": cand,
            "summary": {"accounts": len(rows), "pattern_counts": dict(pat), "accounts_in_distribution": len(big), "investigation_candidates": len(cand), "weekly_total_matches_scan": sum(1 for r in rows if r["weekly_total_matches_scan"]),
                        "failure_rate_rising_10pp": sum(1 for r in rows if r["trend_pp"] is not None and r["trend_pp"] >= 10), "no_executions_4w": sum(1 for r in rows if r["executions_4w"] == 0)},
            "limits": ["Execution grain, True Platform, Studio and KRE combined; test failures and infrastructure failures cannot be separated.", "No stopped or aborted status exists in the source; interruption is read from INCOMPLETE, NOT_RUN and UNKNOWN.", "Resolution is observed only as a FAILED result followed by PASSED inside the 4-week window.", "No universal failure threshold is proposed. Candidates are for investigation and are not AS05 recommendations; AS05 stays Verify (failure threshold is a business decision)."]}


# ------------------------------------------------------------------ 6 Operating workflow profiles (80)
OP = {r[0]: dict(zip(OPW["columns"], r)) for r in OPW["rows"]}
ACA = collections.defaultdict(dict)
for _r in ACAT["rows"]:
    ACA[_r[0]][_r[1]] = {"u4": num(_r[2]), "t4": num(_r[3]), "u12": num(_r[4]), "t12": num(_r[5]), "first": _r[6], "last": _r[7], "weeks": num(_r[8])}
OPS = [a for a in R if R[a].get("mode")]
assert set(OPS) == set(OP), "Operating account set must match the retrieved 80"
FAMILIES = ["Authoring in True Platform", "Execution started in True Platform", "Execution outside True Platform (Studio, KRE)", "Scheduling", "Results review", "Katalon AI use", "Integrations"]


def lv(r4, r12, est=False):
    if r4 > 0: return "Established" if est else "Recently Used"
    if r12 > 0: return "Previously Observed"
    return "Not observed"


def op_levels(a):
    o = {k: num(v) if k not in ("last_exec_date", "last_rpt_view", "last_dash_view", "last_trends_view") and not str(v) in ("true", "false") else v for k, v in OP[a].items() if k != "account_id"}
    ac = ACA.get(a, {}); ai = ac.get("interact_katalon_ai", {"u4": 0, "u12": 0, "weeks": 0}); cr = ac.get("create_test_case", {"u4": 0, "u12": 0, "weeks": 0})
    created4 = o["tc_manual_created_4w"] + o["tc_auto_created_4w"]; created12 = o["tc_manual_created_12w"] + o["tc_auto_created_12w"]
    ext4 = o["exec_studio_4w"] + o["exec_kre_4w"]; ext12 = o["exec_studio_12w"] + o["exec_kre_12w"]
    v4 = max(o["rpt_viewers_4w"], o["dash_viewers_4w"], o["trends_viewers_4w"]); v12 = max(o["rpt_viewers_12w"], o["dash_viewers_12w"], o["trends_viewers_12w"])
    integ = [n for n, k in (("Jira or ALM", "has_alm"), ("GitHub", "has_github"), ("GitLab", "has_gitlab"), ("Bitbucket", "has_bitbucket"), ("Azure DevOps", "has_ado")) if str(OP[a][k]) == "true"]
    lev = {FAMILIES[0]: lv(created4, created12 or (1 if o["tc_manual_total"] + o["tc_automated_total"] > 0 else 0)),
           FAMILIES[1]: lv(o["exec_tp_4w"], o["exec_tp_12w"], est=o["exec_tp_4w"] > 0 and o["exec_active_weeks"] >= 8),
           FAMILIES[2]: lv(ext4, ext12, est=ext4 > 0 and o["exec_active_weeks"] >= 8),
           FAMILIES[3]: "Observed in 12 weeks (4-week split not retrieved)" if o["sched_runs_12w"] > 0 else "Not observed",
           FAMILIES[4]: lv(v4, v12, est=v4 >= 2 and (ac.get("view_dashboard", {}).get("weeks", 0) >= 8)),
           FAMILIES[5]: lv(ai["u4"], ai["u12"], est=ai["u4"] >= 2 and ai["weeks"] >= 8),
           FAMILIES[6]: "Configured (use not observable)" if integ else "Unknown"}
    return o, lev, {"created4": created4, "created12": created12, "ext4": ext4, "ext12": ext12, "viewers4": v4, "viewers12": v12, "integrations": integ, "ai_users4": ai["u4"], "ai_users12": ai["u12"],
                    "creators4": cr["u4"], "executors4": ac.get("execute_test_case", {}).get("u4", 0), "suite_makers4": ac.get("create_test_suite", {}).get("u4", 0)}


def op_opportunity(a, o, x):
    tp4, tp12 = o["exec_tp_4w"], o["exec_tp_12w"]; tot4 = tp4 + x["ext4"]; tot12 = tp12 + x["ext12"]
    dep = []
    if x["ai_users12"] == 0: dep.append("AI setting unknown: AI-dependent steps stay blocked; independent steps continue")
    if x["integrations"]: dep.append("Integration configured (%s); whether it is used is not observable" % ", ".join(x["integrations"]))
    if o["exec_active_weeks"] == 0 and o["tc_manual_total"] + o["tc_automated_total"] + o["tc_null_type_total"] == 0 and not ACA.get(a):
        return "Unknown", "No testing work observed in True Platform or by execution in 12 weeks.", "Investigate", "AS04", dep, []
    if tot12 >= 60 and tot4 < (tot12 / 3) * 0.5:
        return "Recovery of established adoption", "Executions fell: %s in the last 4 weeks against about %s per 4 weeks before." % (tot4, round(tot12 / 3)), "Investigate", "mode Recover", dep, ["Cause of the fall is not observable"]
    if tot4 > 0 and x["viewers4"] == 0:
        return "Deeper capability: results review", "Tests run (%s executions in 4 weeks) but nobody viewed reports, dashboards or Trends in that time." % tot4, "Develop", "AS04", dep, []
    if o["uploaded_runs_12w"] >= 50 and o["sched_runs_12w"] == 0 and x["ext4"] > 0:
        return "Efficiency: scheduling instead of manual upload", "Results arrive by upload (%s runs); no scheduled run in 12 weeks." % o["uploaded_runs_12w"], "Investigate", "AS02", dep + ["Repository and a place to run are not verified"], []
    if o["tc_manual_total"] > 0 and o["exec_manual_12w"] == 0 and tp12 == 0:
        return "Adjacent workflow: run the manual tests in True Platform", "%s manual test cases exist; no manual execution in 12 weeks." % o["tc_manual_total"], "Develop", "AS02", dep, []
    if tot4 > 0 and x["ai_users12"] == 0:
        return "Deeper capability: AI assistance", "Active testing with no Katalon AI use in 12 weeks.", "Investigate", "AS08", dep, ["Depends on the AI setting, which is unknown"]
    if o["sched_runs_12w"] > 0 and x["viewers4"] >= 2 and tp4 > 0:
        return "None needed now", "Scheduled runs, platform-started execution and review by several users all observed.", "Monitor", None, dep, []
    return "Unclear", "Some activity but no gap the evidence supports.", "Monitor", None, dep, []


def w(s, n=20):
    s = " ".join(s.split())
    return s if len(s.split()) <= n else " ".join(s.split()[:n])


def operating_profiles():
    out = []
    for a in OPS:
        o, lev, x = op_levels(a); r = R[a]
        typ, stmt, dec, maps, dep, conflicts = op_opportunity(a, o, x)
        work = []
        if o["exec_tp_4w"] + x["ext4"]: work.append("%s executions in 4 weeks (%s started in True Platform)" % (o["exec_tp_4w"] + x["ext4"], o["exec_tp_4w"]))
        if x["created4"]: work.append("%s test cases created or imported" % x["created4"])
        if o["sched_runs_12w"]: work.append("%s scheduled runs in 12 weeks" % o["sched_runs_12w"])
        demo = w("; ".join(work) or "No execution or test case creation in 4 weeks.")
        parts = w("Counted True Platform actions, 4 weeks: %s creators, %s executors, %s reviewers, %s AI users." % (x["creators4"], x["executors4"], x["viewers4"], x["ai_users4"]))
        eng = {"mode": r["mode"], "need": r["need"], "outcome": r["outcome"], "strategy_status": {c["strategy"]: c["status"] for c in r["candidates"]}}
        enriched_differs = (maps and maps.startswith("AS") and eng["strategy_status"].get(maps) in ("verify", "excluded")) or (dec != r["need"])
        prof = {"account_id": a, "account": nm(a), "engine_mode": r["mode"], "engine_need": r["need"], "engine_outcome": r["outcome"], "demonstrated_work": demo, "participants": parts, "capabilities": lev,
                "improvable_workflow": d20(w(stmt)), "opportunity_type": typ, "maps_to": maps, "enriched_decision": dec, "decision_differs_from_engine": dec != r["need"],
                "supporting_evidence": ["executions 12w: %s True Platform, %s Studio, %s KRE; active weeks %s of 12" % (o["exec_tp_12w"], o["exec_studio_12w"], o["exec_kre_12w"], o["exec_active_weeks"]),
                                        "test cases in True Platform: %s manual, %s automated; created in 12w: %s" % (o["tc_manual_total"], o["tc_automated_total"], x["created12"]),
                                        "scheduled runs 12w: %s; uploaded runs 12w (proxy): %s; projects with execution %s of %s" % (o["sched_runs_12w"], o["uploaded_runs_12w"], o["proj_with_exec_12w"], o["real_projects"]),
                                        "viewers 4w: reports %s, dashboards %s, trends %s" % (o["rpt_viewers_4w"], o["dash_viewers_4w"], o["trends_viewers_4w"])],
                "conflicting_evidence": conflicts, "dependent_unknowns": dep,
                "unknown": ["Per-user participation (not retrieved for Operating)", "Test case maintenance (no updated_at)", "Why executions rose or fell", "Whether results are acted on", "AI setting and add-on ownership (admin page)"],
                "engine_strategy_status": eng["strategy_status"], "raw": {k: o[k] for k in ("exec_tp_12w", "exec_tp_4w", "exec_studio_4w", "exec_kre_4w", "sched_runs_12w", "uploaded_runs_12w", "real_projects", "tc_manual_total", "tc_automated_total")}}
        out.append(prof)
    return out


def operating_summary(pr):
    typ = collections.Counter(p["opportunity_type"] for p in pr); dec = collections.Counter(p["enriched_decision"] for p in pr); eng = collections.Counter(p["engine_need"] for p in pr)
    trans = collections.Counter((p["engine_need"], p["enriched_decision"]) for p in pr)
    lev = {f: dict(collections.Counter(p["capabilities"][f] for p in pr)) for f in FAMILIES}
    return {"accounts": len(pr), "opportunity_types": dict(typ), "enriched_decisions": dict(dec), "engine_needs": dict(eng), "transitions": [{"engine": k[0], "enriched": k[1], "accounts": v} for k, v in sorted(trans.items())],
            "capability_levels": lev, "decision_differs": sum(1 for p in pr if p["decision_differs_from_engine"]), "evidence_present_for_pairs": sum(1 for p in pr if p["maps_to"] and str(p["maps_to"]).startswith("AS")),
            "accounts_without_user_level_evidence": len(pr)}


# ------------------------------------------------------------------ 7 participation strategies with user-level evidence
PNAME = V2.PNAME


def objective_text(prim, n, a):
    t = {"P03": "%s licensed users have not started; help them do first real work in an existing workflow." % n,
         "P04": "%s users acted earlier and stopped; help them return to the workflow they used." % n,
         "P05": "%s users act a little each week; support their existing workflow, not a quota." % n,
         "P06": "%s users are active; help them share one workflow as a team." % n,
         "P02": "%s users lack project access; the account admin adds them first." % n}
    return d20(t[prim])


VALUE = {"P03": "A first saved piece of real work in their own workflow.", "P04": "Return to a workflow the team already trusted.", "P05": "Regular use of the workflow they already practise.", "P06": "Shared review so more than one person sees results.", "P02": "Everyone licensed can open the project."}


def classify3():
    ls = {r["account_id"]: r for r in lifecycle_split()}; rows = []
    for a in PART:
        v2 = V2.classify(a); u = UL[a]; s = SC[a]; lf = ls[a]; wf = {k: v for k, v in R[a]["workflows"].items() if v != "W0"}
        active = u["active_4w"]; n = u["users"]; acx = ACA.get(a, {})
        pools = {"P03": u["never_acted"], "P04": u["acted_before_window_only"], "P05": u["close_1_to_14"], "P06": active, "P02": u["without_project_role"]}
        if lf["intervention_objective"] == "hold": prim = None
        elif active == 0 and u["acted_before_window_only"] > 0: prim = "P04"
        elif active == 0: prim = "P03"
        elif u["qualified_then_lapsed"] > 0 or u["close_1_to_14"] > 0: prim = "P05"
        elif active >= 2: prim = "P06"
        else: prim = "P03"
        conflicts = []; support = []; alt = []
        if prim is None: dec = "Monitor"
        elif active == 0 and u["acted_before_window_only"] == 0: dec = "Investigate"; conflicts.append("No user has acted in 4 weeks and none ever did: no access or no need cannot be told apart")
        elif u["without_project_role"] / n >= 0.5: dec = "Investigate"; conflicts.append("%s of %s users have no project role: access comes before any usage step" % (u["without_project_role"], n))
        else: dec = "Develop"
        if prim and KIND2P(v2["engine_kind"]) != prim: conflicts.append("Engine kind %s suggested %s; user-level evidence points to %s" % (v2["engine_kind"].replace("_", " "), KIND2P(v2["engine_kind"]), prim))
        if u["flag_below_15_raw"]: conflicts.append("Official flag fired below 15 raw usetime for %s user-week(s)" % u["flag_below_15_raw"])
        if active and u["admins_active_4w"] == active: conflicts.append("Only account admins were active: the workflow may be set up, not used by testers")
        if prim:
            support.append("%s licensed, %s active in 4 weeks, %s never acted, %s acted before and stopped, %s with 1-14 actions" % (n, active, u["never_acted"], u["acted_before_window_only"], u["close_1_to_14"]))
        support.append("Workflow evidence: %s" % (", ".join(sorted(wf)) or "none observed"))
        if acx: support.append("Action categories 4w: " + (", ".join("%s %s users" % (k, v["u4"]) for k, v in acx.items() if v["u4"]) or "none"))
        alt = [{"strategy": k, "name": PNAME[k], "target_users": pools[k], "why_not_primary": "ranked below %s on user-level evidence" % prim} for k in ("P03", "P04", "P05", "P06", "P02") if prim and k != prim and pools[k] > 0 and k != "P06"]
        sec = [x["strategy"] for x in alt]
        cnt = pools[prim] if prim else 0
        obj = objective_text(prim, cnt, a) if prim else "Meets the Adopting threshold; keep watching, no intervention."
        owner = {"programme": "Linh sends every email", "action_owner": "Account admin" if prim == "P02" else "The participants themselves", "internal_only": "AM for seat allocation; never in customer text"}
        rows.append({"account_id": a, "account": nm(a), "program": s["program"], "lifecycle_stage": lf["lifecycle_stage"], "usage_health": lf["usage_health"], "intervention_objective_class": lf["intervention_objective"],
                     "engine_kind": v2["engine_kind"], "v2_primary": v2["proposed_primary"], "v3_primary": prim, "v3_primary_name": PNAME.get(prim) if prim else "none", "changed_from_v2": prim != v2["proposed_primary"], "decision": dec,
                     "target_participants": {"who": {"P03": "licensed users who never acted", "P04": "users who acted before and stopped", "P05": "users with 1-14 actions", "P06": "active users", "P02": "users without a project role", None: "none"}[prim], "count": cnt},
                     "intervention_owner": owner, "customer_workflow_evidenced": sorted(wf), "customer_value": VALUE.get(prim, "Not applicable."), "recommended_objective": obj, "supporting_evidence": support, "conflicting_evidence": conflicts,
                     "entitlement_and_prerequisites": {"licence_assignment": "verified for %s users" % n, "role_assignment": "%s of %s have a project role" % (n - u["without_project_role"], n), "authentication_observed_12w": "%s of %s" % (u["authentication_observed_12w"], n), "effective_access_observed": "%s of %s" % (u["effective_access_observed"], n), "ai_setting": "unknown: blocks AI-dependent steps only"},
                     "alternatives": alt, "secondary": sec, "required_next_stage": s["need_operating"], "users_needed": s["users_needed"], "qualified_last_full_week": s["users"]["at_15"],
                     "completion_levels": {"workflow_completion": "A counted action by a target user in the named workflow after the send date", "participation_improvement": "Recently active users rise above %s (4-week baseline)" % active, "lifecycle_qualification": "Qualified users in a full week reach %s (Adopting: %s); measured separately and never the customer-facing goal" % (s["need_operating"], s["need_adopting"])}})
    return rows


def KIND2P(k):
    return V2.KIND_STRAT.get(k, "P03")


def participation_summary3(rows):
    return {"accounts": len(rows), "primary": dict(collections.Counter(str(r["v3_primary"]) for r in rows)), "decisions": dict(collections.Counter(r["decision"] for r in rows)), "changed_from_v2": sum(1 for r in rows if r["changed_from_v2"]),
            "objective_classes": dict(collections.Counter(r["intervention_objective_class"] for r in rows)), "with_conflicting_evidence": sum(1 for r in rows if r["conflicting_evidence"]),
            "transitions": [{"v2": k[0], "v3": k[1], "accounts": v} for k, v in sorted(collections.Counter((r["v2_primary"], str(r["v3_primary"])) for r in rows).items())]}


# ------------------------------------------------------------------ 8 strategy matrix (P01-P06, AS01-AS10)
def strategy_matrix(cls3, opp, ev):
    n = lambda f, rows: sum(1 for r in rows if f(r))
    pcount = collections.Counter(str(r["v3_primary"]) for r in cls3)
    pools = {k: sum(UL[a][f] for a in PART) for k, f in (("P03", "never_acted"), ("P04", "acted_before_window_only"), ("P05", "close_1_to_14"), ("P02", "without_project_role"))}
    evd = {r["account_id"]: r for r in ev["accounts"]}
    below = n(lambda a: SC[a]["licensed"] < SC[a]["need_operating"], PART)
    ai_obs = n(lambda p: p["capabilities"][FAMILIES[5]] != "Not observed", opp)
    op_review = n(lambda p: p["opportunity_type"].startswith("Deeper capability: results"), opp)
    op_sched = n(lambda p: p["opportunity_type"].startswith("Efficiency"), opp)
    op_manual = n(lambda p: p["opportunity_type"].startswith("Adjacent"), opp)
    op_recov = n(lambda p: p["opportunity_type"].startswith("Recovery"), opp)
    op_integ = n(lambda p: "Configured" in p["capabilities"][FAMILIES[6]], opp)
    big_tc = n(lambda a: num(OP[a]["tc_manual_total"]) + num(OP[a]["tc_automated_total"]) >= 200, OPS)
    adopt_as04_nothing = [r["account"] for r in (R[a] for a in PART) for a in [r["account_id"]] if any(c["strategy"] == "AS04" and c["status"] == "eligible" for c in R[a]["candidates"]) and evd.get(a) and evd[a]["true_platform_started_executions_12w"] == 0 and not any(ACA.get(a, {}).get(k, {}).get("u4", 0) for k in ("view_report", "view_dashboard"))]
    P = [
        {"id": "P01", "name": "License Allocation", "evidence_now": "Assigned vs required users known for 78; seats read from dim_license_allocation", "supported": below, "conflicting": 0, "unknown": 0, "guidance": "Internal only for the AM. Never a customer step; never described as licences.", "changed_vs_v2": "No change"},
        {"id": "P02", "name": "Access Enablement", "evidence_now": "Project role per user for all 78 accounts (657 users)", "supported": n(lambda r: UL[r["account_id"]]["without_project_role"] > 0, cls3), "conflicting": 0, "unknown": 0, "guidance": "%s users lack a project role. Runs first when half or more of an account's users lack one." % pools["P02"], "changed_vs_v2": "Now evidenced per user, not only for six cases"},
        {"id": "P03", "name": "First Value", "evidence_now": "Never-acted users per account", "supported": pcount.get("P03", 0), "conflicting": 0, "unknown": 0, "guidance": "Primary in %s accounts; %s users never acted in the window." % (pcount.get("P03", 0), pools["P03"]), "changed_vs_v2": "v2 primary in %s accounts; most hold users who acted before, so P04 or P05 fits" % sum(1 for r in cls3 if r["v2_primary"] == "P03")},
        {"id": "P04", "name": "Re-engagement", "evidence_now": "Users who acted before the window and stopped", "supported": pcount.get("P04", 0), "conflicting": 0, "unknown": 0, "guidance": "Primary in %s accounts; %s users acted earlier and stopped." % (pcount.get("P04", 0), pools["P04"]), "changed_vs_v2": "Was %s; first and last action dates make return pools visible" % sum(1 for r in cls3 if r["v2_primary"] == "P04")},
        {"id": "P05", "name": "Usage Development", "evidence_now": "Users with 1-14 actions and users who qualified then lapsed", "supported": pcount.get("P05", 0), "conflicting": 0, "unknown": 0, "guidance": "Primary in %s accounts; no action quota is set; the 15-action mark is an internal measure." % pcount.get("P05", 0), "changed_vs_v2": "Was %s" % sum(1 for r in cls3 if r["v2_primary"] == "P05")},
        {"id": "P06", "name": "Team Workflow Development", "evidence_now": "Active users per account and which are admins only", "supported": n(lambda r: UL[r["account_id"]]["active_4w"] >= 2, cls3), "conflicting": ev and sum(1 for r in cls3 if UL[r["account_id"]]["active_4w"] and UL[r["account_id"]]["admins_active_4w"] == UL[r["account_id"]]["active_4w"]), "unknown": 0, "guidance": "Secondary only: sharing a workflow needs a workflow that is already used by at least 2 people.", "changed_vs_v2": "No account has P06 as primary"}]
    A = [
        {"id": "AS01", "name": "Test Asset Organization", "evidence_now": "Test case volume per account", "supported": 0, "conflicting": 0, "unknown": big_tc, "guidance": "%s Operating accounts hold 200 or more test cases. Volume alone is not need; organization signals are not retrieved." % big_tc, "changed_vs_v2": "Volume known; need still unproven"},
        {"id": "AS02", "name": "Repeatable Test Execution", "evidence_now": "Uploaded vs scheduled vs platform-started runs", "supported": op_sched + op_manual, "conflicting": n(lambda p: p["capabilities"][FAMILIES[3]].startswith("Observed"), opp), "unknown": op_sched, "guidance": "%s accounts upload results and show no scheduled run; repository and place to run are unverified, so decision is Investigate. %s hold manual cases with no run." % (op_sched, op_manual), "changed_vs_v2": "Evidence now present for pairs previously Verify"},
        {"id": "AS03", "name": "Test Maintenance Efficiency", "evidence_now": "No updated_at on dim_test_case", "supported": 0, "conflicting": 0, "unknown": len(OPS), "guidance": "Maintenance is not observable. Repeated failure counts are an indirect hint only, never a need.", "changed_vs_v2": "Confirmed blocked"},
        {"id": "AS04", "name": "Quality Intelligence", "evidence_now": "Executions vs report, dashboard and Trends viewers", "supported": op_review, "conflicting": len(adopt_as04_nothing), "unknown": 0, "guidance": "%s Operating accounts run tests with no review in 4 weeks. %s Adopting accounts have AS04 eligible with no True Platform execution and no review: nothing to review yet." % (op_review, len(adopt_as04_nothing)), "changed_vs_v2": "Supported for Operating; premature for accounts without results in True Platform"},
        {"id": "AS05", "name": "Failure Investigation & Resolution", "evidence_now": "EV07 weekly series and repeated-failure counts for 99 accounts", "supported": 0, "conflicting": 0, "unknown": len(ev["investigation_candidates"]), "guidance": "%s investigation candidates by distribution criteria. Candidates are not recommendations; failure threshold remains a business decision." % len(ev["investigation_candidates"]), "changed_vs_v2": "Descriptive evidence added; status stays Verify"},
        {"id": "AS06", "name": "Coverage & Traceability", "evidence_now": "Integration flags (configuration)", "supported": 0, "conflicting": 0, "unknown": op_integ, "guidance": "%s Operating accounts have an integration configured; use of requirement links is not observable." % op_integ, "changed_vs_v2": "Configuration known; use unknown"},
        {"id": "AS07", "name": "Release Quality Management", "evidence_now": "Release health views are merged into one action", "supported": 0, "conflicting": 0, "unknown": len(OPS), "guidance": "No account can be evidenced at feature level. Stays Verify.", "changed_vs_v2": "Confirmed blocked"},
        {"id": "AS08", "name": "AI-assisted Test Productivity", "evidence_now": "Katalon AI users per account (4w and 12w)", "supported": ai_obs, "conflicting": 0, "unknown": len(OPS) - ai_obs, "guidance": "AI use observed in %s Operating accounts, which shows the feature is available to them. Where no AI use is seen, AI-dependent steps stay blocked; other steps continue." % ai_obs, "changed_vs_v2": "Observed use treated as validated availability"},
        {"id": "AS09", "name": "AI Consistency & Governance", "evidence_now": "Established AI use (2+ users, 8+ active weeks)", "supported": n(lambda p: p["capabilities"][FAMILIES[5]] == "Established", opp), "conflicting": 0, "unknown": 0, "guidance": "Only accounts with established AI use are candidates.", "changed_vs_v2": "Now countable"},
        {"id": "AS10", "name": "Execution Environment Expansion", "evidence_now": "Catalog has no entry for TestCloud browser selection; add-on ownership unknown", "supported": 0, "conflicting": 0, "unknown": len(OPS), "guidance": "Blocked until add-on ownership is confirmed on the admin page.", "changed_vs_v2": "Confirmed blocked"}]
    return {"participation": P, "account_strategies": A, "recovery_opportunities": op_recov}


# ------------------------------------------------------------------ 9 six progressive journeys
def S(n, name, obj, part, prim, supp, why, rel, beh, val, done, unc, hold):
    d20(obj); d20(why); d20(beh); d20(val)
    return {"step": n, "name": name, "business_objective": obj, "target_participants": part, "primary_feature": prim, "supporting_features": supp, "why_this_step": why, "relationship": rel, "expected_customer_behaviour": beh,
            "customer_value": val, "completion_evidence": done, "remaining_uncertainties": unc, "skip_hold_change": hold}


def fac(a):
    return {"u": UL[a], "e": {r["account_id"]: r for r in ev07_cache()["accounts"]}[a], "ac": ACA.get(a, {}), "s": SC[a]}


_EV = None


def ev07_cache():
    global _EV
    if _EV is None: _EV = ev07()
    return _EV


def journeys():
    J = []
    # 1 LimoLink
    f = fac("41024"); u, e = f["u"], f["e"]
    J.append({"account_id": "41024", "account": nm("41024"), "program": "True Manual", "decision": "Develop", "profile": {
        "demonstrated_work": "%s executions in 12 weeks (%s in 4); none started in True Platform; failure rate %s%% and falling. One user made a suite on 30 Nov." % (e["executions_12w"], e["executions_4w"], round(e["failure_rate_4w"] * 100, 1)),
        "participants": "%s of %s licensed users active in 4 weeks (1 to 14 actions); %s never acted; %s has no project role; all %s are account admins." % (u["active_4w"], u["users"], u["never_acted"], u["without_project_role"], u["admins"]),
        "capabilities": {"Authoring (suites)": "Recently Used", "Results review": "Previously Observed (last dashboard view 31 Aug)", "Execution in True Platform": "Not observed", "AI": "Previously Observed (one chat, 3 Nov)", "Manual test cases": "Not observed"},
        "incomplete": "Results are produced elsewhere; nobody viewed reports in the last 4 weeks and one user holds no project role.",
        "opportunity": "Deeper capability (results review) after access; participation is a separate measure",
        "unknown": ["Whether Studio and KRE results reach True Platform (execution source combines places)", "Whether the account holds Studio and KRE entitlement", "What the manual-coverage report would add to an automation team"]},
        "engine_note": "Engine picks AS04 with a manual-coverage report. Evidence shows automated execution and no manual test cases, so that feature does not match the demonstrated work.",
        "steps": [
            S(1, "Confirm access", "Every licensed user can open the project that holds the work.", "Account admin; all four licensed users are admins and one has no project role.", "Add members to a project (UnKOkh1iTR8)", ["Roles and permissions (QRmMfa_nhTk)"],
              "One of four licensed users holds no project role; access comes before any usage step.", "First step; opens step 2 for all four users.", "The admin gives the missing project role.", "Everyone licensed can open the shared work.",
              "bridge_account_user shows a project role for 4 of 4 licensed users", "Role needed per capability is not observable; effective access is unverified for 3 users", "Skip when 4 of 4 hold roles. Hold if the admin cannot be identified."),
            S(2, "Look at the results", "A user opens the latest run and filters to failed tests.", "The one active user, then testers with access.", "Review test run results (_vsxQJFKQn0)", ["Monitor quality trends (GeFKXGFRV0s)"],
              "%s executions in 4 weeks; no report or dashboard view in that time." % e["executions_4w"], "Follows step 1; makes step 3 a shared habit.", "A user opens a run and its failed tests.", "Failures are visible in one place.",
              "A counted report or dashboard view by a licensed user (merged event: confirms the review family only)", "Results in True Platform are not verified; the metric cannot tell Reports from Trends",
              "Change to sending results (_PliEdCEEao) if results are not in True Platform. Skip if a review is already observed."),
            S(3, "Review as a team each week", "More than one person reviews results in the same week.", "All four licensed users.", "Monitor quality trends (GeFKXGFRV0s)", ["Investigate failures with Katalon AI (uQbU_AX8muA); AI use was observed on 3 Nov, so the feature looks available"],
              "A shared weekly review spreads use from one person to the team.", "Follows step 2; needs one observed review first.", "Two or more users view results in one week.", "The team sees failures together, not one person.",
              "Review views by 2 or more distinct users in a week", "Whether the team wants a weekly review is not known; AI setting is confirmed only by one observed use", "Hold until step 2 completes. Skip step 3 if the account is already reviewing weekly.")]})
    # 2 FOCUS
    f = fac("116473"); u, e = f["u"], f["e"]
    J.append({"account_id": "116473", "account": nm("116473"), "program": "True Manual", "decision": "Investigate", "profile": {
        "demonstrated_work": "%s executions in 12 weeks (%s in 4), none started in True Platform; no counted True Platform action in 4 weeks." % (e["executions_12w"], e["executions_4w"]),
        "participants": "All %s licensed users acted earlier and none in 4 weeks; %s logged in within 12 weeks; every user holds a project role." % (u["users"], u["authentication_observed_12w"]),
        "capabilities": {"Authoring": "Not observed", "Execution in True Platform": "Not observed", "Results review": "Previously Observed (dashboards to 3 Aug)", "AI": "Previously Observed (one chat, 23 Jun)"},
        "incomplete": "No True Platform workflow is established; tests run elsewhere.", "opportunity": "Unknown: return of users who acted earlier, once the setup is understood",
        "unknown": ["Whether the tests belong to standalone Studio (out of strategy scope)", "Whether results can reach True Platform", "Why the three users stopped"]},
        "engine_note": "Engine finds no eligible strategy. The evidence supports investigation, not a recommendation.",
        "steps": [
            S(1, "Understand the setup", "Confirm what the account owns and where its tests run.", "Internal: Linh with the admin page; no customer action.", "Read the admin page and upload evidence", [],
              "Tests run outside True Platform and entitlement is unknown, so any step would be a guess.", "Gate for every later step.", "No customer behaviour is needed.", "Avoids asking for work the account cannot do.",
              "Admin-page entitlement recorded and upload evidence read", "Admin page is not readable by the engine", "Hold all customer steps until done. Stop if the tests belong to standalone Studio."),
            S(2, "Return to the last workflow", "The users who acted earlier come back to what they used.", "The three users who acted before the window.", "Monitor quality trends (GeFKXGFRV0s)", [],
              "Their last observed actions were dashboard views, so that is the workflow they practised.", "Follows step 1 only if the setup supports it.", "A user opens Trends or dashboards.", "A view of quality they already looked at.",
              "A counted dashboard or report view by one of the three users after the send date", "Why they stopped is not observable", "Hold if step 1 shows no True Platform entitlement for the workflow. Skip if a user returns unprompted.")]})
    # 3 Safe-Guard
    f = fac("167701"); u, e, ac = f["u"], f["e"], f["ac"]
    J.append({"account_id": "167701", "account": nm("167701"), "program": "True Automation", "decision": "Develop", "profile": {
        "demonstrated_work": "Automated runs with %s executions in 12 weeks (%s started in True Platform), scheduled runs, Trends viewed in 4 of 4 weeks, reports and dashboards by %s users." % (e["executions_12w"], e["true_platform_started_executions_12w"], ac["view_dashboard"]["u4"]),
        "participants": "%s of %s users active in 4 weeks; %s qualified in a week and lapsed; %s acted earlier and stopped; %s never acted; %s of %s active are admins." % (u["active_4w"], u["users"], u["qualified_then_lapsed"], u["acted_before_window_only"], u["never_acted"], u["admins_active_4w"], u["active_4w"]),
        "capabilities": {"Execution": "Established", "Scheduling": "Observed in 12 weeks", "Results review": "Established", "Release health": "Recently Used (6 views in 2 of 4 weeks)", "AI": "Recently Used (2 actions, 1 user)", "Failure investigation": "Unknown (no agent rows in 4 weeks)"},
        "incomplete": "Review depends on few people; %s tests failed on 3 or more days in 4 weeks while %s later passed." % (e["tests_failing_3plus_days_4w"], e["tests_failed_then_passed_4w"]),
        "opportunity": "Recovery of established adoption (4 lapsed users), then a shared failure review",
        "unknown": ["Whether the repeated failures are test or environment problems", "Whether release readiness is a real need", "Residual of 2 users between scan and user-level counts"]},
        "engine_note": "Engine shows AS08 complete and the rest Verify. The evidence adds a recovery objective the engine does not express.",
        "steps": [
            S(1, "Bring back regular users", "Users who reached the weekly mark before return to the review they used.", "%s users who qualified earlier and lapsed; %s who stopped earlier." % (u["qualified_then_lapsed"], u["acted_before_window_only"]), "Monitor quality trends (GeFKXGFRV0s)", ["Review test run results (_vsxQJFKQn0)"],
              "Four users reached 15 actions in a week and no longer do; they already know the workflow.", "First step; recovery before any new capability.", "Lapsed users open Trends or results again.", "Return to a review rhythm they already had.",
              "Counted actions in a week by users from the lapsed group after the send date", "Why they lapsed (project end, role change) is unknown", "Skip a user who has left the team. Hold if none of the four still hold a seat."),
            S(2, "Review failures together", "The team reviews the repeatedly failing tests in one weekly session.", "The %s active users and the admins who run suites." % u["active_4w"], "Investigate failures with Katalon AI (uQbU_AX8muA)", ["Review test run results (_vsxQJFKQn0)"],
              "%s tests failed on 3 or more days in 4 weeks; %s later passed." % (e["tests_failing_3plus_days_4w"], e["tests_failed_then_passed_4w"]), "Follows step 1; turns individual review into a shared one.", "Two or more users open the same failed run in a week.", "Repeated failures are looked at once, together.",
              "Result views by 2 or more users in the week of the review", "Failure threshold is a business decision; test versus environment cause is not separable", "Decision stays Investigate until the failure criteria are approved. Skip if the failures are already known to the team."),
            S(3, "Check release readiness", "Users check release readiness before a release.", "Users who already view release health.", "Check release readiness (zvwPhwtVgTo)", [],
              "Release health was viewed 6 times in 2 of 4 weeks; the need is not observable.", "Optional; only after step 2 shows a steady review habit.", "A user opens Release health.", "One view of release quality.",
              "Release health views by 2 or more users in a week", "A release review need is not observable; stays Verify", "Hold unless step 2 completes. Drop if release views stay at current levels.")]})
    # 4 ACMA
    f = fac("208764"); u, e, ac = f["u"], f["e"], f["ac"]
    J.append({"account_id": "208764", "account": nm("208764"), "program": "True Manual", "decision": "Develop", "profile": {
        "demonstrated_work": "%s manual test cases drafted by one user since 6 Oct, none published, no manual run; %s Katalon AI actions in 12 weeks; %s executions outside True Platform." % (ac["create_test_case"]["t12"], ac["interact_katalon_ai"]["t12"], e["executions_12w"]),
        "participants": "%s of %s users active in 4 weeks (1 creator); %s never acted; %s acted earlier; the one admin was not active." % (u["active_4w"], u["users"], u["never_acted"], u["acted_before_window_only"]),
        "capabilities": {"Authoring": "Recently Used", "AI": "Previously Observed (98 actions, 2 users, last 26 Oct)", "Publishing": "Not observed", "Execution in True Platform": "Not observed", "Results review": "Previously Observed (dashboards)"},
        "incomplete": "Authoring stops at Draft: 34 drafts, none published, nothing run.", "opportunity": "Deeper capability: finish the authoring to run workflow",
        "unknown": ["Who reviews the drafts", "Whether drafts came from AI (98 AI actions) or manual work", "Whether the Studio executions belong to this team"]},
        "engine_note": "Engine picks AS04 with review as the first step, but there are no manual runs to review. Publishing and a first run come first.",
        "steps": [
            S(1, "Review and publish the drafts", "The team publishes the drafted test cases it trusts.", "The drafts' author and a reviewer.", "Review drafts and publish them (4YvXNU2j-5M)", ["Create test cases manually (-Y7NlJMKoVE)"],
              "34 drafts, none published; only published cases count toward coverage.", "First step; gives step 2 something to run.", "A user publishes some drafts.", "Trusted test cases ready to run.",
              "dim_test_case shows published manual test cases above 0", "Who reviews drafts is unknown; draft quality is not observable", "Skip if drafts are already published. Hold if the author has left."),
            S(2, "Run the manual tests once", "A user runs a published test and records the result.", "Testers with a project role (all 6 hold one).", "Create a manual test run (docs: manual executions)", ["Run with AI (ijUVo-d7izI), only if AI is on; AI use was observed, setting unconfirmed"],
              "Nothing has been run in True Platform; a run turns drafts into results.", "Follows step 1.", "A tester starts a manual run.", "First results kept in one place.",
              "fct_execution shows a True Platform manual execution", "Whether manual testing is part of the team's real work is not known", "Hold until step 1 completes. Skip if a manual run is already seen."),
            S(3, "Review the results", "A user reviews the first manual run's results.", "The tester who ran it and a lead.", "Review test run results (_vsxQJFKQn0)", [],
              "The engine's review step only has meaning once a run exists.", "Follows step 2.", "A user opens the run results.", "See what passed and failed.",
              "A counted report view after the first run", "Merged view event confirms the family only", "Hold until step 2 completes.")]})
    # 5 Farm Bureau
    f = fac("115847"); u, e, ac = f["u"], f["e"], f["ac"]
    J.append({"account_id": "115847", "account": nm("115847"), "program": "True Manual", "decision": "Investigate", "profile": {
        "demonstrated_work": "%s executions in 12 weeks (%s in 4), none started in True Platform; no True Platform authoring or runs. One dashboard view on 2 Dec." % (e["executions_12w"], e["executions_4w"]),
        "participants": "No user acted in 4 weeks; %s never acted; %s acted earlier; %s admins, none active; every user holds a project role." % (u["never_acted"], u["acted_before_window_only"], u["admins"]),
        "capabilities": {"Authoring": "Not observed", "Execution in True Platform": "Not observed", "Results review": "Previously Observed (one view after the window)", "AI": "Previously Observed (to 10 Jun)"},
        "incomplete": "No True Platform workflow is established; tests run at volume elsewhere with a low failure rate (%s%%)." % round(e["failure_rate_4w"] * 100, 1), "opportunity": "Unknown: the one recent dashboard view is the only sign of interest",
        "unknown": ["Whether the executions belong to standalone Studio (out of scope)", "Whether results can reach True Platform", "Who viewed the dashboard on 2 Dec"]},
        "engine_note": "Engine finds AS04 eligible at S2, but there is no True Platform result to review. Evidence does not support a workflow step.",
        "steps": [
            S(1, "Understand the setup", "Confirm what the account owns and whether Studio results could reach True Platform.", "Internal: Linh with the admin page; no customer action.", "Read the admin page and upload evidence", [],
              "Heavy execution outside True Platform and unknown entitlement make any step a guess.", "Gate for later steps.", "No customer behaviour is needed.", "Avoids asking for work the account cannot do.",
              "Admin-page entitlement recorded", "Admin page is not readable by the engine", "Stop if the tests belong to standalone Studio; no journey is then designed."),
            S(2, "Follow the one signal", "The user who viewed a dashboard on 2 Dec finds the results view.", "The unidentified dashboard viewer.", "Monitor quality trends (GeFKXGFRV0s)", [],
              "A dashboard view after the window is the only recent True Platform action.", "Optional; follows step 1 only if True Platform use is supported.", "A user opens Trends again.", "A view of quality they already looked at.",
              "A second counted view by a licensed user within 4 weeks", "One view is not a pattern; the viewer is unidentified", "Hold until a second view appears or step 1 confirms entitlement. Drop otherwise.")]})
    # 6 ACB
    f = fac("629950"); u, e, ac = f["u"], f["e"], f["ac"]
    J.append({"account_id": "629950", "account": nm("629950"), "program": "True Manual", "decision": "Develop", "profile": {
        "demonstrated_work": "6 manual test cases drafted, 1 manual run, a suite, %s Katalon AI actions by one user on 20 Nov, dashboards viewed by 2 users." % ac["interact_katalon_ai"]["t4"],
        "participants": "%s of %s users active in 4 weeks; %s acted earlier and stopped; %s never acted; both admins were inactive." % (u["active_4w"], u["users"], u["acted_before_window_only"], u["never_acted"]),
        "capabilities": {"Authoring": "Recently Used", "AI": "Recently Used (1 user)", "Manual execution": "Previously Observed (1 run)", "Publishing": "Not observed", "Results review": "Recently Used (dashboards, 2 users)"},
        "incomplete": "Drafts are not published and only one manual run exists; five users acted earlier and stopped.", "opportunity": "Deeper capability: repeat the author, publish, run, review loop; recovery of the five returning users",
        "unknown": ["Whether drafts came from AI", "Why five users stopped", "Whether manual testing is routine for the team"]},
        "engine_note": "Engine has AS04 as Verify on availability. The evidence shows an author, publish, run loop that has started and not completed.",
        "steps": [
            S(1, "Publish the drafts", "The author publishes the drafted test cases.", "The user who created the drafts.", "Review drafts and publish them (4YvXNU2j-5M)", ["Generate test cases from an Excel file (AKJpdyQ_DFM); AI use observed, setting unconfirmed"],
              "6 drafts are unpublished; published cases are the ones that count toward coverage.", "First step; completes the loop already started.", "The author publishes cases.", "Test cases ready for every run.",
              "dim_test_case shows published manual cases above 0", "Draft source (manual or AI) is not observable", "Skip if already published."),
            S(2, "Run again with the team", "More than one user runs the published tests.", "The five users who acted earlier, plus the author.", "Create a manual test run (docs: manual executions)", ["Run with AI (ijUVo-d7izI), only if AI is on"],
              "One manual run exists; repeating it brings back users who stopped.", "Follows step 1; recovery of returning users.", "Two or more users start or join a run.", "Shared results for the team.",
              "Manual executions by 2 or more distinct users after the send date", "Why the five stopped is not observable", "Hold until step 1 completes. Skip a user who left the team."),
            S(3, "Review results together", "The team reviews the run's results.", "Users who ran or viewed dashboards.", "Review test run results (_vsxQJFKQn0)", ["Monitor quality trends (GeFKXGFRV0s)"],
              "Dashboards were viewed by 2 users; reports by none in 4 weeks.", "Follows step 2.", "Users open run results after a run.", "See failures from their own manual run.",
              "Report views by 2 or more users in a week", "Merged view event confirms the family only", "Hold until step 2 completes.")]})
    for j in J:
        j["measures"] = {"workflow_completion": "Completion evidence of each step (above)", "participation_improvement": "Recently active users compared with the 4-week baseline, measured separately",
                         "lifecycle_qualification": "Users at 15 counted actions in a full week against %s required (Adopting: %s); an internal measure, never the customer goal" % (SC[j["account_id"]]["need_operating"], SC[j["account_id"]]["need_adopting"])}
    return J


# ------------------------------------------------------------------ 10 blockers
BLOCKERS3 = [
    {"id": "B1", "blocker": "Stage-definition conflict (WATU stage vs ladder, sticky stage)", "owner": "Linh", "effect": "Thresholds unchanged; stage, health and objective are shown separately", "type": "business decision"},
    {"id": "B2", "blocker": "AI setting and add-on ownership exist only on the admin page", "owner": "Linh or an authorized feed", "effect": "AI-dependent and add-on steps stay Verify; independent steps continue", "type": "access"},
    {"id": "B3", "blocker": "Failure threshold for AS05 is a business decision", "owner": "Linh", "effect": "EV07 gives investigation candidates only", "type": "business decision"},
    {"id": "B4", "blocker": "Per-feature view events are merged (Reports, Dashboards, Trends)", "owner": "Data team", "effect": "Completion is shown at capability-family level", "type": "data availability"},
    {"id": "B5", "blocker": "Jira, Azure DevOps, Release and Sprint use are not observable; only configuration is", "owner": "Product data", "effect": "AS06, AS07 stay Verify", "type": "data availability"},
    {"id": "B6", "blocker": "Failures cannot be split into test and infrastructure; no stopped status exists", "owner": "Data team", "effect": "Interruption read from INCOMPLETE, NOT_RUN, UNKNOWN only", "type": "data availability"},
    {"id": "B7", "blocker": "Official weekly flag fires below 15 raw usetime for 21 user-weeks; the rule is not stored", "owner": "Data team", "effect": "Reported, not corrected; affects 11 accounts", "type": "definition"},
    {"id": "B8", "blocker": "Scan counts differ from user-level counts for 5 accounts (residual 1 to 5 users)", "owner": "Linh to approve a user-grain re-run of the scan query", "effect": "User-level pull used for decisions; residual stays open", "type": "authorization (same Genie source)"},
    {"id": "B9", "blocker": "Five True Manual accounts show large Studio or KRE execution; Studio entitlement and upload are unverified", "owner": "Linh (admin page)", "effect": "Journeys for these accounts start with an internal check", "type": "access"},
    {"id": "B10", "blocker": "Test case maintenance is not observable (no updated_at)", "owner": "Data team", "effect": "AS03 stays blocked", "type": "data availability"}]
CLOSED3 = [{"id": "C1", "item": "Per-user activity for the 72 remaining participation accounts", "status": "closed: 657 users, 78 of 78 accounts"},
           {"id": "C2", "item": "Feature-level and workflow evidence for the 80 Operating accounts", "status": "closed at account grain: 80 of 80"},
           {"id": "C3", "item": "EV07 weekly series and repeated failures for 99 accounts", "status": "closed: 99 of 99"},
           {"id": "C4", "item": "Device synchronization", "status": "closed: 31 of 31 checksums verified (separate from cloud regression)"}]


def build():
    v2 = V2.build()
    rec = reconcile_v3(); pu, pus = participation_users(); c3 = classify3(); ev = ev07(); op = operating_profiles(); jr = journeys(); sm = strategy_matrix(c3, op, ev)
    out = dict(v2)
    out.update({"mode": "shadow review v3", "date": "2026-12-05", "nothing_sent": True, "v3": {
        "reconciliation": rec, "user_pools": pu, "user_pool_summary": pus, "participation_strategies": c3, "participation_strategy_summary": participation_summary3(c3), "coverage": coverage_register(),
        "access_semantics": SEM, "block_rules": BLOCK_RULES, "access_summary": access_summary(), "ev07": ev, "operating": op, "operating_summary": operating_summary(op), "strategy_matrix": sm, "journeys": jr,
        "blockers": BLOCKERS3, "closed": CLOSED3,
        "lifecycle_thresholds_changed": False, "email_templates_changed": False, "engine_rules_changed": False}})
    s = json.dumps(out)
    assert not re.search(r"[\w.+-]+@[\w-]+\.(com|org|net|io|mx|fr)", s.replace("onboarding@katalon.com", "")), "address in v3 data"
    json.dump(out, open(os.path.join(LAT, "strategy_review_v3.json"), "w"), indent=1)
    return out


# ------------------------------------------------------------------ html
JS3 = r"""
var T3=[['sum3','Summary'],['rc3','Metric reconciliation (78)'],['us3','Participation users (78)'],['st3','Participation strategies (78)'],['op3','Operating profiles (80)'],['ev3','EV07 reliability (99)'],['cv3','Evidence coverage'],['ac3','Access and entitlement'],['sm3','Strategy matrix'],['jr3','Six journeys'],['bl3','Blockers']];
var V3=D.v3,LS3={};V3.reconciliation.lifecycle_split.forEach(function(x){LS3[x.account_id]=x});var CAND3={};V3.ev07.investigation_candidates.forEach(function(x){CAND3[x.account_id]=x.criteria.join(' ')});
function pc(x){return x==null?'':Math.round(x*1000)/10+'%'}
function rowsV3(t){
 if(t==='rc3')return {h:['Account','Licensed (scan / live)','Zero actions (scan / user level)','Best week flag / any week raw','Health','Objective'],r:V3.reconciliation.rows.map(function(r){return {id:'rc3:'+r.account_id,c:[r.account,r.licensed_scan+' / '+r.users_live_seat_user_level,r.zero_action_scan+' / '+r.zero_action_user_level,r.best_weekly_flag_scan+' / '+r.raw_any_week_user_level,LS3[r.account_id].usage_health,LS3[r.account_id].intervention_objective]}})};
 if(t==='us3')return {h:['Account','Licensed','Active 4w','Never acted','Acted before, stopped','1-14 actions','Qualified then lapsed','No project role','Effective access seen'],r:V3.user_pools.map(function(r){var p=r.pools;return {id:'us3:'+r.account_id,c:[r.account,r.licensed_users,p.active,p.first_value,p['return'],p.usage_development,p.recover_lapsed_qualifiers,p.no_project_role,r.effective_access_observed+' of '+r.licensed_users]}})};
 if(t==='st3')return {h:['Account','Objective','v2 primary','v3 primary','Decision','Target users','Conflicts'],r:V3.participation_strategies.map(function(r){return {id:'st3:'+r.account_id,c:[r.account,r.intervention_objective_class,r.v2_primary,(r.v3_primary||'none')+' '+(r.v3_primary?r.v3_primary_name:''),r.decision,r.target_participants.count,r.conflicting_evidence.length]}})};
 if(t==='op3')return {h:['Account','Engine need','Opportunity','Enriched decision','Executions 4w','Review viewers 4w'],r:V3.operating.map(function(r){var c=r.raw;return {id:'op3:'+r.account_id,c:[r.account,r.engine_need,r.opportunity_type,r.enriched_decision,c.exec_tp_4w+c.exec_studio_4w+c.exec_kre_4w,r.participants.split(',')[3]||'']}})};
 if(t==='ev3')return {h:['Account','Executions 12w / 4w','Failure rate before / last 4w','Change (points)','Tests failing 3+ days','Pattern','Candidate criteria'],r:V3.ev07.accounts.map(function(r){return {id:'ev3:'+r.account_id,c:[r.account,r.executions_12w+' / '+r.executions_4w,pc(r.failure_rate_8w_before)+' / '+pc(r.failure_rate_4w),r.trend_pp==null?'':r.trend_pp,r.tests_failing_3plus_days_4w,r.pattern,CAND3[r.account_id]||'']}})};
 if(t==='cv3')return {h:['Source','Grain','Window','Coverage','Retrieved','Status'],r:V3.coverage.map(function(r,i){return {id:'cv3:'+i,c:[r.source,r.grain.slice(0,60),r.window.slice(0,40),r.coverage.slice(0,60),r.retrieved,r.status]}})};
 if(t==='ac3'){var a=V3.access_semantics.map(function(r,i){return {id:'ac3:s'+i,c:['Meaning',r.evidence,r.meaning.slice(0,90),r.gate_fed]}}).concat(V3.block_rules.map(function(r,i){return {id:'ac3:b'+i,c:['Unknown blocks',r.unknown,r.blocks.slice(0,90),'continues: '+r.does_not_block.slice(0,40)]}}));return {h:['Kind','Item','Detail','Gate or effect'],r:a}}
 if(t==='sm3')return {h:['ID','Strategy','Supported','Conflicting','Unknown','Guidance'],r:V3.strategy_matrix.participation.concat(V3.strategy_matrix.account_strategies).map(function(r){return {id:'sm3:'+r.id,c:[r.id,r.name,r.supported,r.conflicting,r.unknown,r.guidance.slice(0,110)]}})};
 if(t==='jr3')return {h:['Account','Program','Decision','Steps','Engine note'],r:V3.journeys.map(function(r){return {id:'jr3:'+r.account_id,c:[r.account,r.program,r.decision,r.steps.length,r.engine_note.slice(0,110)]}})};
 if(t==='bl3')return {h:['ID','Blocker','Owner','Type'],r:V3.blockers.map(function(r){return {id:'bl3:'+r.id,c:[r.id,r.blocker.slice(0,95),r.owner,r.type]}}).concat(V3.closed.map(function(r){return {id:'bl3:'+r.id,c:[r.id,'Closed: '+r.item,'',r.status]}}))};
 return null}
function sum3(){var r=V3.reconciliation,s=r.summary,ps=V3.participation_strategy_summary,os=V3.operating_summary,es=V3.ev07.summary,us=V3.user_pool_summary,ac=V3.access_summary;
 return '<p class="sub">Evidence completion and workflow strategy review. Shadow mode: nothing sent, no engine rule, threshold or email template changed. Candidate eligibility, verified recommendation, content readiness and send eligibility stay separate. Stop here for business strategy review.</p>'+
 '<h3>1. Synchronization</h3><p>Device checksum verification is reported separately from the cloud regression, in the hand-off note.</p>'+
 '<h3>2. Metric reconciliation</h3><dl>'+r.findings.map(function(x,i){return '<dt>Finding '+(i+1)+'</dt><dd>'+e(x)+'</dd>'}).join('')+'<dt>Flag vs raw</dt><dd>'+e(r.flag_raw_check.reading)+' ('+r.flag_raw_check.user_weeks_flag_below_15_raw+' user-weeks, '+r.flag_raw_check.accounts_affected+' accounts)</dd><dt>Any week below best week</dt><dd>'+r.any_below_best.length+' accounts: '+e(r.any_below_best.map(function(x){return x.account}).join(', '))+'. Cause confirmed at user level.</dd><dt>Flag vs counted last week</dt><dd>'+r.flag_vs_counted.length+' accounts: '+e(r.flag_vs_counted.map(function(x){return x.account}).join(', '))+'</dd><dt>Zero-action counts</dt><dd>'+r.zero_action_differences.map(function(x){return e(x.account)+': '+x.zero_action_scan+' vs '+x.zero_action_user_level+' ('+e(x.status)+')'}).join('<br>')+'</dd><dt>AS08 zero-AI count</dt><dd>'+e(r.as08.cause)+'</dd><dt>Safe-Guard inactive users</dt><dd>'+e(r.safeguard.explanation)+' Status: '+e(r.safeguard.status)+'</dd></dl>'+
 '<h3>Lifecycle stage, usage health and objective</h3>'+kv({accounts:s.participation_accounts,stage_adopting:s.stage_adopting,target_adopting:s.target_adopting,target_adopting_below_threshold:s.target_adopting_below_adopting_threshold,objectives:s.objective_counts})+
 '<h3>3. Customer evidence</h3>'+kv({participation_users:us.users+' users in '+us.accounts+' accounts',pools:us.pool_totals,accounts_with_no_active_user:us.accounts_with_no_active_user_4w,accounts_with_returning_users:us.accounts_with_returning_users,accounts_with_users_without_project_role:us.accounts_with_users_without_project_role,accounts_where_only_admins_are_active:us.accounts_where_admin_is_only_active})+
 '<h3>4. Access semantics</h3>'+kv(ac)+'<h3>5. Execution reliability (descriptive, 99 accounts)</h3>'+kv({patterns:es.pattern_counts,rising_10_points:es.failure_rate_rising_10pp,no_executions_4w:es.no_executions_4w,investigation_candidates:es.investigation_candidates,distribution:V3.ev07.distribution})+'<p>'+V3.ev07.limits.map(e).join(' ')+'</p>'+
 '<h3>6 and 7. Workflow profiles and strategies</h3><h4>Participation (78)</h4>'+kv({primary:ps.primary,decisions:ps.decisions,changed_from_v2:ps.changed_from_v2,accounts_with_conflicting_evidence:ps.with_conflicting_evidence})+'<h4>Operating (80)</h4>'+kv({opportunity_types:os.opportunity_types,enriched_decisions:os.enriched_decisions,engine_needs:os.engine_needs,transitions:os.transitions,decision_differs_from_engine:os.decision_differs})+
 '<h3>8. Six journeys</h3><p>Open the Six journeys tab. Each step lists objective, participants, features, reason, relationship, behaviour, value, completion evidence, uncertainties and skip, hold or change conditions. No email was rendered.</p>'}
function open3(id){var t=id.split(':'),k=t[0],v=t.slice(1).join(':'),h='',f=function(L,key,val){return L.filter(function(x){return x[key]===val})[0]};
 if(k==='rc3'){var r=f(V3.reconciliation.rows,'account_id',v);h='<h2>'+e(r.account)+'</h2>'+kv(LS3[v])+kv(r)}
 else if(k==='us3'){var u=f(V3.user_pools,'account_id',v);h='<h2>'+e(u.account)+'</h2>'+kv(u)}
 else if(k==='st3'){var s=f(V3.participation_strategies,'account_id',v);h='<h2>'+e(s.account)+'</h2>'+kv(s)}
 else if(k==='op3'){var o=f(V3.operating,'account_id',v);h='<h2>'+e(o.account)+'</h2>'+kv(o)}
 else if(k==='ev3'){var x=f(V3.ev07.accounts,'account_id',v);h='<h2>'+e(x.account)+'</h2>'+kv(x)+'<h3>Candidate criteria</h3><p>'+e(CAND3[v]||'none')+'</p><h3>Criteria definitions</h3>'+kv(V3.ev07.criteria.reduce(function(a,c){a[c.id]=c.criterion;return a},{}))}
 else if(k==='cv3'){h='<h2>'+e(V3.coverage[+v].source)+'</h2>'+kv(V3.coverage[+v])}
 else if(k==='ac3'){var i=+v.slice(1);h='<h2>Access and entitlement</h2>'+kv(v[0]==='s'?V3.access_semantics[i]:V3.block_rules[i])+'<h3>Summary</h3>'+kv(V3.access_summary)}
 else if(k==='sm3'){h='<h2>'+e(v)+'</h2>'+kv(V3.strategy_matrix.participation.concat(V3.strategy_matrix.account_strategies).filter(function(x){return x.id===v})[0])}
 else if(k==='jr3'){var j=f(V3.journeys,'account_id',v);h='<h2>'+e(j.account)+'</h2>'+kv({program:j.program,decision:j.decision,engine_note:j.engine_note})+'<h3>Workflow profile</h3>'+kv(j.profile)+'<h3>Measured separately</h3>'+kv(j.measures)+j.steps.map(function(s){return '<div class="step"><h3>Step '+s.step+': '+e(s.name)+'</h3>'+kv(s)+'</div>'}).join('')}
 else if(k==='bl3'){h='<h2>'+e(v)+'</h2>'+kv(V3.blockers.concat(V3.closed).filter(function(x){return x.id===v})[0])}
 var dr=document.getElementById('drawer');dr.innerHTML='<button class="x" id="cl">Close</button>'+h;dr.classList.add('open')}
"""

CSS3 = ".step{border:1px solid rgba(128,128,128,.35);border-radius:8px;padding:8px 12px;margin:10px 0}nav{display:flex;flex-wrap:wrap;gap:6px}"


def patched_js():
    js = V2.JS
    def rep(a, b):
        nonlocal js
        assert a in js, a
        js = js.replace(a, b, 1)
    rep("var D=DATA,PG={},TAB='sum';", "var D=DATA,PG={},TAB='sum3';")
    rep("var TABS=[['sum','Summary'],", "var TABS=T3.concat([['sum','v2 summary'],")
    rep("['bl','Blockers']];", "['bl','v2 blockers']]);")
    rep("function rowsFor(t){", "function rowsFor(t){var x3=rowsV3(t);if(x3)return x3;return rowsFor2(t)}\nfunction rowsFor2(t){")
    rep("function open_(id){", "function open_(id){if(/^(rc3|us3|st3|op3|ev3|cv3|ac3|sm3|jr3|bl3):/.test(id))return open3(id);return open2(id)}\nfunction open2(id){")
    rep("if(TAB==='sum'){", "if(TAB==='sum3'){h+=sum3()}else if(TAB==='sum'){")
    return JS3.replace("var T3=", "var T3=", 1) + js


def write_html(o):
    o = dict(o); o["users"] = {a: [{k: v for k, v in u.items() if k in ("user", "account_role", "weekly_actions_w1_to_w4", "project_role_count")} for u in V2.user_rows(a)] for a in CASES}
    data = json.dumps(o).replace("</", "<\\/")
    # JS3 needs helpers e, kv, J defined by V2.JS first: place V2 helper definitions before the v3 block by ordering
    v2js = V2.JS
    head_end = v2js.index("var TABS=")
    helpers = v2js[:head_end]
    js = patched_js()
    # reorder: helpers first, then v3 block, then the rest of v2 JS (patched)
    body_start = js.index("var D=DATA,PG={},TAB='sum3';")
    v3_block = js[:body_start]
    v2_patched = js[body_start:]
    helpers_patched = v2_patched[:v2_patched.index("var TABS=")]
    rest = v2_patched[v2_patched.index("var TABS="):]
    final_js = helpers_patched + v3_block + rest
    h = '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Customer strategy review v3 (shadow)</title><style>' + V2.CSS2 + CSS3 + '</style></head><body><header><h1>Customer strategy review &middot; evidence completion and workflow strategy &middot; shadow &middot; 5 Dec 2026</h1></header><main><div id="left"></div></main><aside id="drawer"></aside><script>var DATA=' + data + ';' + final_js + '</script></body></html>'
    assert not re.search(r"[\w.+-]+@[\w-]+\.(com|org|net|io|mx|fr)", h.replace("onboarding@katalon.com", "")), "address in html"
    open(os.path.join(LAT, "strategy_review.html"), "w").write(h)


def write_doc(o):
    v = o["v3"]; r = v["reconciliation"]; ps = v["participation_strategy_summary"]; os_ = v["operating_summary"]; es = v["ev07"]["summary"]; us = v["user_pool_summary"]; ac = v["access_summary"]
    L_ = ["# Strategy review v3: evidence completion and workflow strategy (shadow)", "", "Date 2026-12-05. Aggregates only: no emails, no user ids, no customer text. Nothing sent, no engine rule, threshold or template changed.", "",
          "## 1. Metric reconciliation", ""] + ["- " + x for x in r["findings"]] + [
          "- Official weekly flag fires below 15 raw usetime for %s user-weeks in %s accounts and never the other way. It explains the %s any-week-below-best accounts and the %s flag-vs-count accounts." % (r["flag_raw_check"]["user_weeks_flag_below_15_raw"], r["flag_raw_check"]["accounts_affected"], len(r["any_below_best"]), len(r["flag_vs_counted"])),
          "- Zero-action counts differ for %s accounts: 2 explained by licence population, %s residual (1 to 5 users), not traceable from stored counts." % (len(r["zero_action_differences"]), sum(1 for x in r["zero_action_differences"] if x["status"].startswith("residual"))),
          "- AS08 zero-AI count: %s (interim 15 was a manual tally)." % r["as08"]["final_count"], "- Objective classes: %s." % json.dumps(r["summary"]["objective_counts"]), "",
          "## 2. Customer evidence", "", "- Participation: %s users, %s accounts, per-user weekly activity. Pools: %s." % (us["users"], us["accounts"], json.dumps(us["pool_totals"])),
          "- Operating: 80 of 80 accounts at account grain (test cases, executions, scheduling, uploads, projects, review viewers, AI).", "- EV07: 99 of 99 accounts, weekly series and repeated failures.", "",
          "## 3. Access semantics", "", "- %s" % ac["reading"], "- Licence verified %s, role verified %s, authentication observed %s, effective access observed %s of %s users." % (ac["licence_assignment_verified"], ac["role_assignment_verified"], ac["authentication_observed_12w"], ac["effective_access_observed"], ac["users"]), "",
          "## 4. EV07 (descriptive)", "", "- Patterns: %s." % json.dumps(es["pattern_counts"]), "- Distribution: %s." % json.dumps(v["ev07"]["distribution"]), "- Investigation candidates: %s (criteria I1 to I5; not AS05 recommendations)." % es["investigation_candidates"], "",
          "## 5. Strategies", "", "- Participation primary: %s; decisions: %s; changed from v2: %s." % (json.dumps(ps["primary"]), json.dumps(ps["decisions"]), ps["changed_from_v2"]),
          "- Operating enriched decisions: %s; engine needs: %s." % (json.dumps(os_["enriched_decisions"]), json.dumps(os_["engine_needs"])), "- Opportunity types: %s." % json.dumps(os_["opportunity_types"]), "",
          "## 6. Journeys", "", "Six progressive journey designs for LimoLink, FOCUS Broadband, Safe-Guard, ACMA, Farm Bureau and Asia Commercial Bank are in the review page. No email was rendered.", "",
          "## Blockers", ""] + ["- %s %s (owner: %s)" % (b["id"], b["blocker"], b["owner"]) for b in v["blockers"]]
    s_ = "\n".join(L_) + "\n"
    assert not re.search(r"[\w.+-]+@[\w-]+\.(com|org|net|io)", s_.replace("onboarding@katalon.com", ""))
    open(os.path.join(ROOT, "docs", "strategy_review_v3.md"), "w").write(s_)


if __name__ == "__main__":
    o = build(); write_html(o); write_doc(o)
    v = o["v3"]
    print(json.dumps({"recon": v["reconciliation"]["summary"], "pools": v["user_pool_summary"], "strategies": v["participation_strategy_summary"], "operating": v["operating_summary"]["enriched_decisions"], "ev07": v["ev07"]["summary"]}, indent=1)[:3000])
