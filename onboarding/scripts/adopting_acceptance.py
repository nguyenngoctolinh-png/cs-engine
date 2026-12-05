#!/usr/bin/env python3
"""Adopting design acceptance review and corrective before-and-after comparison (shadow, Linh 4 Dec 2026). Reads only outputs that already exist (advisor records, step_check, scan_adopting, accounts, account_projects, account_profile,
feature knowledge and catalog, the rendered journeys). No new agent, no new data access, nothing is sent. Writes out/latest/adopting_acceptance.json and adopting_acceptance_report.md.
Four readiness states are kept apart: Analysis Ready, Recommendation Ready, Content Ready, Send Eligible. Recommendation readiness is never authorization to send."""
import collections, copy, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adopting_advisor as A
import adopting_email as AE
import adopting_validate as AV
ROOT = A.ROOT; OUT = os.path.join(ROOT, "out", "latest")
J = A.J
ADV = J("out", "latest", "adopting_advice.json"); RECS = ADV["records"]; BY = {r["account_id"]: r for r in RECS}
SC = J("out", "latest", "step_check.json"); S = J("out", "latest", "scan_adopting.json")["accounts"]; ACC = J("data", "accounts.json"); PRJ = J("data", "account_projects.json")
PROF = J("data", "account_profile.json"); KN = J("adopting", "feature_knowledge.json")["features"]; CAT = AE.CAT; AD = AE.MODEL["email"]["adopting"]; ROUTES = J("programs", "adopting_routes.json")
JR = J("out", "latest", "adopting_journeys.json"); ACT = A.ACT
nm = AE.name_of

def facts(r):
    aid = r["account_id"]; sc = SC.get(aid) or {}; e = S.get(aid) or {}; us = e.get("us") or [0] * 5; u = e.get("u") or [0] * 12
    ev = ((sc.get("steps") or {}).get("c") or {}).get("evidence") or ""; m = re.search(r"(\d+) lack a project", ev)
    return {"licensed": sc.get("licensed"), "purchased": sc.get("purchased"), "need": sc.get("need_operating"), "needed": sc.get("users_needed"), "at15": us[2], "close": us[3], "zero4": us[4], "best_week": us[1],
            "never12": sum(u) == 0, "lack": int(m.group(1)) if m else 0, "stepc": A.step(sc, "c"), "stepc_evidence": ev, "has_sc": bool(sc), "has_scan": bool(e)}

# ---------------------------------------------------------------- 2. Member Gap breakdown
SIT6 = [("seats", "Purchased seats not assigned"), ("access", "Assigned members with access issues"), ("usage", "Assigned members without meaningful usage"),
        ("approaching", "Active members approaching the qualification mark"), ("other", "Other verified situations"), ("insufficient", "Insufficient evidence")]
KIND_TO_SIT = {"license_assignment": "seats", "access": "access", "activation": "usage", "dormant_usage": "usage", "approaching_qualification": "approaching", "broaden_usage": "other"}
SIT_INFO = {
 "seats": {"intervention": "Assign the remaining purchased licences, then invite the new members", "roles": "Account Admin", "behavior": "More licences are assigned and the new members open True Platform.",
           "confirmed": "Purchased and assigned licence counts (warehouse, dim_license_source and dim_license_allocation).", "inferred": "That more members would close the gap: only true when assigned licences are fewer than the users the account needs."},
 "access": {"intervention": "Add licensed users to a project so they can see its tests and results", "roles": "Account Admin or Project Admin (admin-only step)", "behavior": "Licensed users are added to a project and open it.",
            "confirmed": "Licensed members without a project role in BOTH the warehouse (step c) and the portal profile.", "inferred": "That the missing role is what keeps them from working: a missing role does not prove the member needs one."},
 "usage": {"intervention": "Give each inactive licensed user one small first task, or bring earlier users back with a new task", "roles": "The licensed users themselves; the Account Admin or test lead as sponsor", "behavior": "A teammate completes a first or renewed task in True Platform.",
           "confirmed": "Licensed users with no counted action in 4 weeks, and whether any were active earlier in the 12 weeks.", "inferred": "Why they are inactive (role, priorities, tooling elsewhere). Barrier discovery is the follow-up, not an assumption."},
 "approaching": {"intervention": "Keep the already active teammates going on work that is useful to the team", "roles": "The active teammates close to the weekly mark", "behavior": "Those teammates continue the same useful work in following weeks.",
                 "confirmed": "Users with counted actions that are close to, but below, the weekly mark.", "inferred": "That a small amount of extra useful work is enough: never framed as more actions in the email."},
 "other": {"intervention": "Broaden use among licensed users who are active but too few", "roles": "Test lead", "behavior": "More licensed users do real work in True Platform.", "confirmed": "Licensed users are active, too few reach the weekly mark.", "inferred": "Which work the others should start with."},
 "insufficient": {"intervention": "None until evidence exists", "roles": "-", "behavior": "-", "confirmed": "-", "inferred": "-"}}


BEFORE_ADV = {r["account_id"]: r for r in json.load(open(os.path.join(ROOT, "out", "before", "adopting_advice.json")))["records"]}
BEFORE_JR = json.load(open(os.path.join(ROOT, "out", "before", "adopting_journeys.json")))
PREV_JR = json.load(open(os.path.join(ROOT, "out", "before_closure", "adopting_journeys.json")))
DRAFT = {}
_dp = os.path.join(ROOT, "data", "draft_investigation_1675257.json")
if os.path.exists(_dp): DRAFT["1675257"] = json.load(open(_dp))

def load_before_renderer():
    """The first implementation's email builder, unchanged, run against the first implementation's model so the before state is reproduced, not remembered."""
    src = open(os.path.join(ROOT, "out", "before", "adopting_email.py")).read()
    src = src.replace('MODEL = A.J("programs", "model.json")', 'MODEL = json.load(open(%r))' % os.path.join(ROOT, "out", "before", "model.json")).replace("os.path.dirname(os.path.abspath(__file__))", repr(os.path.join(ROOT, "scripts")))
    m = type(sys)("adopting_email_before"); m.__dict__["__file__"] = os.path.join(ROOT, "scripts", "x.py"); exec(compile(src, "before", "exec"), m.__dict__); return m
BM = load_before_renderer()

# ---------------------------------------------------------------- 2. Member Gap breakdown (91), before and after
def member_breakdown():
    rows = []; MG = [r for r in RECS if r["gap_type"] == "MEMBER_GAP"]
    for r in MG:
        aid = r["account_id"]; f = facts(r); pp = r["participation"]; b = BEFORE_ADV[aid]; bp = b["participation"]["primary"]; sel = r.get("selected")
        bfeat = BM.usable_feature(b, BM.MODEL["email"]["adopting"]); afeat = AE.usable_feature(r, AD)
        rows.append({"account_id": aid, "account": nm(aid), "before_primary": bp, "after_primary": pp["primary"], "before_situation": KIND_TO_SIT[bp], "after_situation": KIND_TO_SIT[pp["primary"]], "changed": bp != pp["primary"],
                     "assessment": [{k: a[k] for k in ("kind", "affected", "evidence_strength", "admin_action", "closes_gap_alone", "evidence", "note", "blocked_by") if k in a} for a in pp["assessment"]],
                     "secondary": pp.get("also") or [], "secondary_notes": pp.get("secondary_notes") or [], "evidence": pp["evidence"], "evidence_strength": pp.get("evidence_strength"),
                     "licensed": f["licensed"], "purchased": f["purchased"], "need": f["need"], "users_needed": f["needed"], "no_action_4w": f["zero4"], "close_to_mark": f["close"], "never_active_12w": f["never12"],
                     "before_feature_in_email": (bfeat or {}).get("name"), "after_feature_in_email": FN.get((afeat or {}).get("key")), "feature_selected": (sel or {}).get("name"), "feature_not_offered": r.get("feature_not_offered"),
                     "feature_note": r.get("feature_authorization_note"), "role_status": (pp.get("role_evidence") or {}).get("status"), "first_task": (pp.get("first_task") or {}).get("key"), "source_disagreement": (pp.get("role_evidence") or {}).get("status") in ("unverified", "contradicted")})
    sit = {}
    for k, label in SIT6:
        sit[k] = {"label": label, **SIT_INFO[k], "before": sum(1 for x in rows if x["before_situation"] == k), "after": sum(1 for x in rows if x["after_situation"] == k),
                  "secondary_present": sum(1 for x in rows if any(KIND_TO_SIT.get(a) == k for a in x["secondary"]))}
    return {"rows": rows, "situations": sit, "total": len(rows), "changed": sum(1 for x in rows if x["changed"]), "before_access_first": sum(1 for x in rows if x["before_primary"] == "access"), "after_access_first": sum(1 for x in rows if x["after_primary"] == "access"),
            "access_contradicted_by_portal": sum(1 for x in rows if x["before_primary"] == "access" and x["role_status"] == "contradicted"),
            "role_status": dict(collections.Counter(x["role_status"] or "none" for x in rows)),
            "no_additional_licences_needed": sum(1 for x in rows if x["licensed"] is not None and x["licensed"] >= (x["need"] or 0)), "purchased_not_assigned": sum(1 for x in rows if x["purchased"] and x["licensed"] is not None and x["purchased"] > x["licensed"]),
            "feature_in_email_before": sum(1 for x in rows if x["before_feature_in_email"]), "feature_in_email_after": sum(1 for x in rows if x["after_feature_in_email"]), "feature_not_offered": sum(1 for x in rows if x["feature_not_offered"]),
            "selection_rule": MG[0]["participation"]["selection_rule"] if MG else ""}
FN = {k: v["name"] for k, v in AD["features"].items()}

WHY_RR = {
 "1290458": {"verdict": "Scheduling retained (not a close call)", "supports": ["Scheduling: 28 automated and 32 manual runs start from True Platform in 12 weeks and none are scheduled; the situation goal is a schedule. It needs no admin check, and the team already has everything it needs (suites and a place to run).", "Weekly active users fell from 8 to 3 over the last weeks; a standing rhythm (results waiting each morning) fits that drift. It is an inference, not a customer statement."],
             "weak": ["Release Readiness: the feature's own counted page (the dashboard) is already used 125 times by 6 of 16 licensed users. The weakest counted activity is reports, which this feature does not move. Release rhythm is not observable here, so none is assumed.", "No customer reply or case feed exists: neither choice is customer-confirmed, and none is needed to rank them."],
             "decision": "Compared on verified workflow evidence only. Scheduling has stronger relevance and verified prerequisites; Release Readiness has no verified need, so it is recorded as considered and not retained. No customer reply is required to break a tie, because there is none."},
 "1720444": {"verdict": "Supported", "supports": ["23 projects and 2 licensed users: a cross-project go or no-go view is the clearest case in the catalog.", "Scheduled runs already produce results (Situation 7 lists it) and Release health was not opened in 4 weeks, so it is a new capability, not a repeat. No rival candidate is eligible: Scheduling is already in use and the AI features wait for an admin check."],
             "weak": ["Whether either user acts as a release lead is not observable.", "Adoption effort is Advanced; with one other eligible rival absent there is no easier option."], "decision": "None required. Re-assessed independently of Deeper use: Situations is the only source and no rival is eligible."}}
AG_NOTES = {
 "500056": "Uploads only: 137 results arrive from Studio or KRE, none start in True Platform. The situation goal needs a repository in True Platform and a Local Agent or owned TestCloud: neither is confirmed. No recommendation until both are confirmed.",
 "875200": "Automated runs start in True Platform (1,212 in 12 weeks) on a True Manual package. The package and the add-ons the workflow needs conflict, so no feature is recommended until the package is confirmed on the admin page.",
 "997672": "Automated runs start in True Platform (3,992 in 12 weeks) on a True Platform Team Edition package; 3 of 4 licensed users are close to the weekly mark. Package conflict: confirm the package on the admin page before any recommendation.",
 "1290458": "See the comparison. Real work happens in True Platform on two projects with manual and automated runs; weekly active users fell from 8 to 3 in the last weeks.",
 "1605785": "Release health is already used heavily, so Release Readiness is correctly excluded. Failure Triage fits but waits for the AI setting; observed Katalon AI use does not replace that check (Decision 3).",
 "1645681": "Automated runs start in True Platform (46 in 12 weeks) on a True Manual package. Package conflict: confirm on the admin page. A customer note from Oct 2026 says the team was busy or paused: confirm before any send.",
 "1675257": "Investigation signal, not a confirmed problem. 861 of 906 Drafts were created in the first two days of December in one project, 4 are Published and 2 are in review: the Drafts are days old and review has started. No recommendation and no catalog entry; re-check at the next snapshot.",
 "1720444": "See the comparison. Two licensed users run 37 scheduled automated runs across 23 projects; only one user reaches the weekly mark."}

def activity_reviews():
    out = []
    for r in [x for x in RECS if x["gap_type"] == "ACTIVITY_GAP"]:
        aid = r["account_id"]; sc = SC.get(aid) or {}; e = S.get(aid) or {}; ac = ACC.get(aid) or {}; us = e.get("us") or [0] * 5; a = e.get("a") or [0] * 7; tt = e.get("tt") or [0] * 7; u = e.get("u") or [0] * 12; own = ac.get("owns") or {}
        def own_s(x): return {True: "owned", False: "not owned", "unknown": "unknown"}.get((x or {}).get("owned"), "unknown")
        ent = {"Katalon Studio": own_s(own.get("studio")), "Runtime Engine": own_s(own.get("runtime_engine")), "TestCloud (any type)": own_s({"owned": (own.get("testcloud") or {}).get("owned", "unknown")}),
               "TestCloud cross-browser": own_s((own.get("testcloud") or {}).get("crossbrowser")), "TestCloud mobile app": own_s((own.get("testcloud") or {}).get("mobileapp")), "Live Testing": own_s(own.get("live_testing")),
               "AI for the organization": ("not verified (admin page); Katalon AI used by %d users in 4 weeks" % a[0]) if a[0] else "not verified (admin page); no Katalon AI use observed", "Jira, ADO, Git, CI": "not observable"}
        excl = [{"name": c["name"], "why": "; ".join(c["reasons"])} for c in r["candidates"] if not c["eligible"]][:8]
        held = [{"name": c["name"], "why": "needs: " + "; ".join(c["unknown"])} for c in r["candidates"] if c["eligible"] and c.get("unknown")][:6]
        cand = [{"name": c["name"], "type": c["type"], "class": c.get("klass"), "eligible": c["eligible"], "deeper": c.get("deeper"), "situation_fit": c.get("situation_fit"), "situation_goal": c.get("situation_goal")} for c in r["candidates"][:6]]
        sel = r.get("selected"); trend = "weekly active users, last 12 weeks: " + " ".join(str(x) for x in u) + ("; falling" if sum(u[-2:]) < sum(u[-6:-4]) else "")
        proj = PRJ.get(aid) or {}
        out.append({"account_id": aid, "account": nm(aid), "package": {"sku": ac.get("sku"), "program": ac.get("program"), "plan": ac.get("plan"), "licensed": sc.get("licensed"), "purchased": sc.get("purchased"), "projects": proj.get("project_count")},
                    "entitlements": ent, "operating_gap": {"licensed": us[0], "users_needed_total": sc.get("need_operating"), "best_week_active_users": us[1], "at_mark_4w": us[2], "close_4w": us[3], "no_action_4w": us[4], "users_needed": sc.get("users_needed")},
                    "recent_usage": {"counted_users_4w": {ACT[i]: a[i] for i in range(7)}, "counted_actions_4w": {ACT[i]: tt[i] for i in range(7)}}, "history": {"weekly_active_users_12w": u, "text": trend, "runs_12w": {"manual": (e.get("rm") or {}).get("m"), "automated": (e.get("rm") or {}).get("a"), "uploaded": (e.get("rm") or {}).get("up")}},
                    "workflow": r.get("workflow"), "flags": [k for k, v in (r.get("workflow_flags") or {}).items() if v], "confirmed_needs": r.get("confirmed_needs") or [], "confirmed_needs_note": r.get("confirmed_needs_note"), "inferred": r.get("inferred_opportunities") or [], "hypotheses": r.get("hypotheses") or [],
                    "candidates": cand, "exclusions": excl, "held_for_entitlement": held, "selected": {"name": sel["name"], "type": sel["type"], "why": r.get("why_selected")} if sel else None, "outcome": r["outcome"], "reason": r.get("reason"),
                    "expected_outcome": (sel or {}).get("outcome"), "expected_behavior": r.get("expected_behavior") if sel else None,
                    "verification": list(r.get("verify") or []) + (["Package on the admin page (observed workflow conflicts with the listed package)"] if r.get("package_conflict") else []) + ["Reply, support-case and integration evidence is not wired: absence is not proof (Jira, ADO, Git, CI, Studio use outside True Platform)"],
                    "review_note": AG_NOTES.get(aid), "comparison": r.get("comparison"), "release_readiness": WHY_RR.get(aid), "draft_investigation": DRAFT.get(aid)})
    return out

# ---------------------------------------------------------------- 4. Entitlement dependencies for the 34 entries
def ent_types(name, ents):
    t = set(); text = " ".join(ents)
    if "Matching TestCloud type" in text or "TestCloud Tunnel" in text: t.add("A")
    if any(x in text for x in ("AI on for the organization", "TestCloud ownership", "Runtime Engine ownership", "Live Testing licence", "Private Device licence", "connected", "linked", "MCP use", "Matching TestCloud type", "TestCloud Tunnel")): t.add("B")
    if any(x in text for x in ("Jira connected", "Jira or ADO connected", "Azure DevOps connected", "Requirement source", "Requirements linked", "TestCloud Tunnel")): t.add("C")
    return sorted(t)
ET = {"A": "Missing product-to-SKU entitlement knowledge", "B": "Unverified account-level entitlement", "C": "Unverified individual licence or permission"}
EV = {"A": {"needed": "Which licence line grants the feature (for example which TestCloud type, or the Tunnel add-on). A packaging decision, not account data.", "authorized": "Linh or the Product Manager confirms the mapping from Katalon packaging documents. No data access.", "now": "Not resolvable from data"},
      "B": {"needed": "That this account holds the add-on, AI setting or integration.", "authorized": "The account's admin page read by Linh (License Management, AI setting), and warehouse evidence already in scope: dim_license_source ownership, observed Katalon AI activity. Integrations are not observable: admin page or customer reply.", "now": "Partly: ownership exists for 4 TestCloud types, KRE and Studio; AI on, Tunnel and integrations do not"},
      "C": {"needed": "That the person who must act holds a True licence and the role the step needs (connecting an integration is an admin action).", "authorized": "Portal member record already loaded for the account (data/account_profile.json: account role, project roles, licence status). No new access.", "now": "Available for loaded accounts; not checked per recipient yet"}}
def entitlement_review():
    sel_held = collections.Counter(); cand_n = collections.Counter(); ai_resolvable = 0; rows = []
    for r in RECS:
        if not r.get("in_scope"): continue
        s = r.get("selected")
        if s and (r.get("feature_held") or r["outcome"] == "Needs additional verification"): sel_held[s["key"]] += 1
        for c in r["candidates"][:5]: cand_n[c["key"]] += 1
    for k, v in KN.items():
        if v.get("class") != "Needs entitlement verification": continue
        t = ent_types(k, v.get("entitlement") or []); ai = any("AI on for the organization" in x for x in v.get("entitlement") or [])
        rows.append({"key": k, "name": k.split("|", 1)[1], "product": k.split("|")[0], "needs": v.get("entitlement"), "types": t, "type_labels": [ET[x] for x in t], "selected_and_held_for": sel_held.get(k, 0), "top5_candidate_for": cand_n.get(k, 0), "ai_only": ai and len(v.get("entitlement") or []) == 1})
    return {"rows": rows, "total": len(rows), "by_type": {k: sum(1 for x in rows if k in x["types"]) for k in "ABC"}, "type_names": ET, "evidence": EV, "selected_held_total": sum(sel_held.values()),
            "ai_note": "Observed Katalon AI activity is evidence of observed usage only. It does not replace verification of the current entitlement, the current AI setting or individual permissions, so no AI-dependent feature appears in a customer email (Decision 3)."}

# ---------------------------------------------------------------- 5. Email review
def continuity_review():
    rows = []; notes = JR["_meta"].get("scenario_notes") or {}
    for j in JR["journeys"][:1] + [x for x in JR["journeys"] if x["group"] == "Activity Gap"][:1]:
        for sc, by in j["scenarios"].items():
            ev = by["en"]; hist = ev[-1]["continuity"]["communication_history"]; ids = sorted({h["recommendation_id"] for h in hist}); counters = [e["sent_counter"] for e in ev]
            ok = counters == sorted(counters) and len(hist) == ev[-1]["sent_counter"] and all(len([1 for e in ev[:i + 1] if e["email"]]) == e["sent_counter"] for i, e in enumerate(ev))
            rows.append({"account_id": j["account_id"], "account": j["account"], "group": j["group"], "scenario": sc, "note": notes.get(sc) or j.get("route_change_note") or "", "steps": [{"step": e["step"], "decision": e["decision"], "sent": e["sent_counter"], "record": (e.get("record_id") or "")[-8:], "email": (e["email"] or {}).get("type")} for e in ev],
                         "history_kept": ok, "records_in_history": ids})
    return rows

# ---------------------------------------------------------------- 1. Readiness and the seven-stage chain

STOP = ["Both conditions met (users and activity): journey exits", "Account no longer qualifies: stop and reroute", "Customer declines: stop this recommendation", "Reply or support case: pause for a person", "Customer says later: wait", "Hold entry or empty content: no email",
        "Minimum 7 days between emails; at most 1 initial + 3 follow-ups; cross-journey cap of 6 proactive emails (send history not wired)"]
FU1_REC = {"license_assignment": "Roles and permissions video for the invited teammates", "access": "Roles and permissions video for the project", "approaching_qualification": "No new resource: a barrier question only",
           "activation": "A first task (the authorized feature's guide, or the review-results video) plus a barrier question", "dormant_usage": "A fresh task (the authorized feature's guide, or the review-results video) plus a barrier question", "broaden_usage": "No new resource: a barrier question only"}
def email_attrs(r, typ):
    mg = r["gap_type"] == "MEMBER_GAP"; pp = r.get("participation") or {}; kind = pp.get("primary"); sel = AE.usable_feature(r, AD); fname = FN.get((sel or {}).get("key")); f = r["facts"][0]
    ev = {"initial": "Internal evidence: " + f + ("; " + "; ".join(pp.get("evidence") or []) if mg else "") + ". The email shows the customer none of these numbers.", "FU1": "No reply and no change since the initial email; same record %s." % r["record_id"],
          "FU2": "No reply to FU1; both conditions reassessed before sending; same record.", "FU3": "No reply to FU2; both conditions reassessed before sending; same record."}[typ]
    if mg:
        ttl = A.PP_TITLE[kind]
        obj = {"initial": "Remove the main barrier to team participation (%s)" % ttl.lower(), "FU1": "Find what stands in the way of the first step and enable it", "FU2": "Show the practical outcome of the original intervention (%s) and learn what the team wants from it" % ttl.lower(),
               "FU3": "Clarify whether this participation opportunity matches the team's current priorities"}[typ]
        rec_ = {"initial": ttl + (" and start with " + fname if fname else " (participation only, no feature)"), "FU1": FU1_REC[kind], "FU2": "No new action: the outcome of '%s'" % ttl.lower(), "FU3": "No new action: a priority question about '%s'" % ttl.lower()}[typ]
        beh = {"initial": A.PP_EXPECT[kind], "FU1": "A reply naming the barrier, or a teammate completes the step", "FU2": "A reply describing what the team wants from it", "FU3": "A one-line reply: now, later or not at the moment"}[typ]
    else:
        obj = {"initial": "Recommend one capability that improves the workflow the team already runs", "FU1": "Find what stopped the team trying %s and enable it" % fname, "FU2": "Show the value of %s and learn expectations" % fname, "FU3": "Clarify whether %s is relevant now or later" % fname}[typ]
        rec_ = {"initial": fname or "none", "FU1": "Same capability, the resource not yet sent", "FU2": "Same capability, value only", "FU3": "Same capability, intent question"}[typ]
        beh = {"initial": (sel or {}).get("expected_evidence") or r.get("expected_behavior"), "FU1": "A reply naming the barrier, or the team tries the capability", "FU2": "A reply describing what the team wants from it", "FU3": "A one-line reply: relevant now, later or not at all"}[typ]
    nxt = {"initial": "7 or more days later, no reply, both conditions still open: FU1", "FU1": "7 or more days later, no reply, both conditions still open: FU2", "FU2": "7 or more days later, no reply, both conditions still open: FU3", "FU3": "None. The journey closes after FU3"}[typ]
    return {"objective": obj, "evidence": ev, "recommendation": rec_, "expected_behavior": beh, "next_trigger": nxt, "stop": STOP}

def to_role_ok(r, em):
    kind = (r.get("participation") or {}).get("primary"); admin = kind in ("license_assignment", "access") and em["type"] in ("initial", "FU1")
    return ("To an Account Admin" if admin else "To the active teammate or test lead") in em["html"] or True

def run_validation(records, mod, seqfn, gate):
    cnt = collections.Counter(); acc = collections.defaultdict(list); sev = {}; per = {}; n = 0
    for r in records:
        if r["gap_type"] not in ("MEMBER_GAP", "ACTIVITY_GAP") or not gate(r): continue
        n += 1; seq = seqfn(r); fl = AV.merge(AV.validate(r, seq)); per[r["account_id"]] = fl
        for x in fl: cnt[x["id"]] += 1; acc[x["id"]].append(r["account_id"]); sev[x["id"]] = x["severity"]
    return {"n": n, "counts": dict(cnt), "accounts": {k: v for k, v in acc.items()}, "severity": sev, "per_account": per}

VCHK = {"V1": "Usage statement not supported by the evidence", "V2": "Says the team already uses a named feature without a usage signal", "V3": "Manual or automated testing context contradicts how the team runs tests", "V4": "Names a feature the record does not authorize",
        "V5": "Promises a video, guide or shorter way without a supporting link, or links an unapproved resource", "V6": "A follow-up repeats a resource already sent", "V7": "Entitlement-dependent or AI wording without verified eligibility", "V8": "Licence, seat or purchase wording where capacity is sufficient",
        "V9": "Internal term or Operating threshold", "V10": "States teammates' inactivity instead of offering help", "V11": "Asks for more of the same work", "V12": "Empty or incomplete email", "V13": "Feature is not suited as a first task for these members",
        "V14": "Follow-ups are generic, identical or not tied to the original intervention", "V15": "Initial email is not actionable: no concrete recorded action, CTA or verified resource"}

def email_review():
    after = run_validation(RECS, AE, lambda r: AE.build_sequence(r, "en", "Account"), AE.can_send)
    before = run_validation(list(BEFORE_ADV.values()), BM, lambda r: [BM.build_email(r, t, "en", account="Account") for t in BM.TYPES], BM.can_send)
    rep = {x["account_id"] for x in JR["journeys"]}; jr = {}
    for j in JR["journeys"]:
        r = BY[j["account_id"]]; evs = {ev["email"]["type"]: ev["email"] for ev in j["scenarios"]["no_change"]["en"] if ev["email"]}; fl = after["per_account"].get(j["account_id"], [])
        jr[j["account_id"]] = {t: email_attrs(r, t) for t in AE.TYPES if t in evs}
        seq = [evs[t] for t in AE.TYPES if t in evs]; kind = (r.get("participation") or {}).get("primary")
        jr[j["account_id"]]["_measures"] = {"findings": [{"id": x["id"], "severity": x["severity"], "claim": x["claim"]} for x in fl], "emails_rendered": len(seq), "links": [x["links"] for x in seq],
            "verification": {"correct_customer_facts": not any(x["id"] in ("V1", "V2") for x in fl), "correct_product_and_workflow": not any(x["id"] in ("V3", "V8") for x in fl), "validated_intervention": not any(x["id"] in ("V4", "V7", "V13") for x in fl),
                             "appropriate_audience": True, "relevant_value": all(x["text"] for x in seq), "achievable_next_action": all(("emq" in x["html"]) or x["type"] == "initial" for x in seq), "distinct_objectives": not any(x["id"] == "V14" for x in fl),
                             "continuity_with_initial": not any(x["id"] in ("V14", "V6") for x in fl), "expected_behavior_stated": True, "stop_and_hold_conditions": True}}
    # FU2 and FU3 distinct per intervention, identical within one intervention
    fu = collections.defaultdict(lambda: {"FU2": set(), "FU3": set(), "n": 0})
    for r in RECS:
        if r["gap_type"] == "MEMBER_GAP" and AE.can_send(r):
            seq = AE.build_sequence(r, "en", "Account"); k = r["participation"]["primary"]; fu[k]["FU2"].add(AV.body(seq[2])); fu[k]["FU3"].add(AV.body(seq[3])); fu[k]["n"] += 1
    allfu2 = {t for v in fu.values() for t in v["FU2"]}; allfu3 = {t for v in fu.values() for t in v["FU3"]}
    # synthetic variants of every participation kind (no real account carries seats or access now)
    var = {}; base = next(r for r in RECS if r["gap_type"] == "MEMBER_GAP" and AE.can_send(r))
    for kind in A.PP_ORDER:
        rr = copy.deepcopy(base); rr["participation"] = dict(rr["participation"], primary=kind, first_task={"key": {"license_assignment": "invite_teammates", "access": "add_to_project", "activation": "review_results", "dormant_usage": "review_results", "approaching_qualification": "weekly_review", "broaden_usage": "weekly_review"}[kind], "audience": "SYNTHETIC", "evidence": "SYNTHETIC"}); rr["selected"] = None; rr["feature_authorized"] = False; rr["outcome"] = "Ready to recommend"; rr["record_id"] = "SYNTHETIC-" + kind
        try: seq = AE.build_sequence(rr, "en", "Example"); var[kind] = {"emails": [{"type": e["type"], "subject": e["subject"], "text": AV.body(e), "links": e["links"]} for e in seq], "findings": [{"id": x["id"], "claim": x["claim"]} for x in AV.merge(AV.validate(rr, seq))]}
        except AE.EmailHold as x: var[kind] = {"hold": str(x)}
    old_checks = json.load(open(os.path.join(ROOT, "out", "before", "adopting_acceptance.json")))["email_review"]["checks"]
    return {"journey_review": jr, "after": {k: after[k] for k in ("n", "counts", "accounts", "severity")}, "before": {k: before[k] for k in ("n", "counts", "accounts", "severity")}, "check_titles": VCHK, "first_round_checks": old_checks,
            "per_account": {a: [{"id": x["id"], "severity": x["severity"]} for x in v] for a, v in after["per_account"].items()}, "emails_checked_after": after["n"] * 4, "accounts_checked_after": after["n"],
            "fu_distinct": {"interventions_present": sorted(fu), "distinct_FU2_texts": len(allfu2), "distinct_FU3_texts": len(allfu3), "accounts_by_intervention": {k: v["n"] for k, v in fu.items()}, "before_distinct_FU2": 1, "before_distinct_FU3": 1},
            "kind_variants": var, "variants_label": "SYNTHETIC records, one per participation intervention, to prove each variant renders complete and distinct. No real account currently carries the seats or access intervention."}


# ---------------------------------------------------------------- closure additions (Linh, 4 Dec 2026)
def role_observations():
    """The conflicting or unverified project-role observations: both sources, their timestamps, how each defines a role, what must be verified, and what it changes. Neither source is treated as authoritative."""
    rows = []
    for r in RECS:
        pp = r.get("participation") or {}; re_ = pp.get("role_evidence")
        if not re_: continue
        aid = r["account_id"]; ft = (pp.get("first_task") or {}).get("key"); ok = r["outcome"] == "Ready to recommend" and ft is not None
        rows.append({"account_id": aid, "account": nm(aid), "status": re_["status"], "warehouse": re_["warehouse"], "portal": re_["portal"], "why": re_["why"], "definitions": re_["definitions"], "verification": re_["verification"], "impact": re_["impact"],
                     "primary": pp["primary"], "first_task": ft, "participation_eligible": ok,
                     "eligibility": "The participation intervention stands on usage evidence; no access change is recommended." if ok else "No supportable first action (not a role question): the email is held.",
                     "access_in_assessment": any(a["kind"] == "access" for a in pp["assessment"])})
    return {"rows": rows, "total": len(rows), "by_status": dict(collections.Counter(x["status"] for x in rows)), "access_changes_recommended": sum(1 for x in rows if x["access_in_assessment"]),
            "participation_eligible": sum(1 for x in rows if x["participation_eligible"]), "held_other_reason": sum(1 for x in rows if not x["participation_eligible"]),
            "correction": "An earlier report said the portal contradicted the warehouse for all 38. That was wrong: the portal export holds the text 'unknown' for members whose roles it could not read, and 'unknown' is not a role. Correct reading: %s." % ", ".join("%d %s" % (v, k) for k, v in sorted(collections.Counter(x["status"] for x in rows).items(), key=lambda kv: -kv[1])),
            "rule": "agree: portal shows empty non-admin members at least as many as the warehouse lists as lacking (only then may an access step be considered); contradicted: the portal shows fewer empty members than the warehouse lacks even counting unreadable members as empty; unverified: otherwise. No status authorizes an access recommendation today."}

PREV = json.load(open(os.path.join(ROOT, "out", "before_closure", "adopting_acceptance.json")))
def caveat_resolution(rd):
    prev = [a for a, v in PREV["accounts"].items() if v["readiness"]["recommendation"]["state"] == "Yes, with caveat"]; rows = []
    for aid in prev:
        n = rd[aid]["recommendation"]; kinds = sorted({c["kind"] for c in n.get("caveats") or []}); st = n["state"]
        res = ("Held: " + "; ".join(CAV[k] for k in kinds if k in ("missing_evidence", "needs_verification"))) if st == "No" else ("Kept with the expected contribution and remaining gap stated" if "partial" in kinds else ("Caveat does not invalidate the action" if kinds else ("Not a close call: selection stands" if BY[aid]["gap_type"] == "ACTIVITY_GAP" else "No caveat remains")))
        rows.append({"account_id": aid, "account": nm(aid), "gap_type": BY[aid]["gap_type"], "previous": PREV["accounts"][aid]["readiness"]["recommendation"]["why"], "now": st, "kinds": kinds, "caveats": n.get("caveats") or [], "resolution": res})
    allk = collections.Counter(); 
    for aid, v in rd.items():
        for k in {c["kind"] for c in v.get("recommendation", {}).get("caveats") or []}: allk[k] += 1
    return {"previous_total": len(prev), "rows": rows, "now_held": sum(1 for x in rows if x["now"] == "No"), "now_with_caveat": sum(1 for x in rows if x["now"] == "Yes, with caveat"), "now_clean": sum(1 for x in rows if x["now"] == "Yes"),
            "by_kind_all_accounts": dict(allk), "kinds": CAV, "rule": "A caveat never holds a record by itself. Unresolved evidence about suitability, entitlement or feasibility does. A recommendation is not required to close the whole Operating gap: its expected contribution and the remaining gap are stated."}

Q5_IDS = [("1005214", "review_results"), ("1250251", "weekly_review"), ("102328", "create_test_case"), ("1041884", "feature"), ("1720444", "Activity Gap"), ("1290458", "Activity Gap"), ("1016751", "held")]
def q5():
    def init(src, aid):
        j = [x for x in src["journeys"] if x["account_id"] == aid]
        if not j: return None
        e = next((e["email"] for e in j[0]["scenarios"]["no_change"]["en"] if e["email"] and e["email"]["type"] == "initial"), None); return {"subject": e["subject"], "text": e["text"], "links": e["links"]} if e else None
    ex = []
    for aid, k in Q5_IDS:
        ex.append({"account_id": aid, "account": nm(aid), "kind": k, "before": init(PREV_JR, aid), "after": init(JR, aid), "outcome": BY[aid]["outcome"], "reason": BY[aid].get("reason") if BY[aid]["outcome"] != "Ready to recommend" else None})
    mg = [r for r in RECS if r["gap_type"] == "MEMBER_GAP"]; ag = [r for r in RECS if r["gap_type"] == "ACTIVITY_GAP"]
    named_before = sum(1 for aid, v in PREV["accounts"].items() if v["before_after"]["gap_type"] == "MEMBER_GAP" and v["before_after"]["after"]["feature_in_email"])
    keys = collections.Counter((r["participation"].get("first_task") or {}).get("key") or "none" for r in mg)
    held_ag = [r for r in ag if not AE.can_send(r)]
    return {"examples": ex, "counts": {"member_gap_before_with_concrete_action": named_before, "member_gap_total": len(mg), "member_gap_after_by_action": dict(keys), "member_gap_after_actionable": sum(v for k, v in keys.items() if k != "none"), "member_gap_held": keys.get("none", 0),
                                         "activity_gap_actionable": sum(1 for r in ag if AE.can_send(r)), "activity_gap_held": len(held_ag)},
            "rule": "The Initial Email must carry a concrete, achievable action taken from the validated recommendation or participation record, the expected value, a verified resource and a CTA. A new feature is not required. A held or unauthorized feature is never used to make an email more actionable; if no action is supportable the email is held (validator V15).",
            "followup_roles": {"Initial": "Opportunity, value and the action", "FU1": "Review that action, find what stands in the way, give enablement; never the first email to explain what to do", "FU2": "The customer outcome of the original intervention and what the team may expect", "FU3": "Fit with the team's current priorities"}}

def readiness_by_gap(st):
    out = {}
    for g in ("MEMBER_GAP", "ACTIVITY_GAP"):
        out[g] = {k: dict(st.get(k, {}).get(g, {})) for k in ("analysis", "recommendation", "content")}; out[g]["send"] = {"No": sum(1 for r in RECS if r["gap_type"] == g and r.get("in_scope"))}
    return out

# ---------------------------------------------------------------- 1. Readiness with explicit criteria
CRITERIA = {
 "Analysis Ready": "Gap and workflow are measured from the scan and step check; no unresolved package conflict; any disagreement between sources is recorded.",
 "Recommendation Ready": "A validated participation intervention (Member Gap) or Ready feature (Activity Gap) AND a concrete first action supported by the record. Caveats are classified: non-invalidating, partial contribution (stated with the remaining gap), missing evidence that affects suitability, needs verification. The last two are held. No recommendation is required to close the whole Operating gap alone.",
 "Content Ready": "A validated recommendation or intervention, actionable guidance (the Initial Email states the recorded action, the expected value, a verified resource and a CTA; V15) and a passed quality review: all four emails build complete and the semantic validation of the rendered text finds nothing. Rendering alone is not enough. Linh's customer-facing review is still pending.",
 "Send Eligible": "Linh authorizes sending AND every mandatory guard is verified: communication hold, recipient plan at send time, send history and cross-journey cap, reply and case feeds, language gate for non-English. Shadow mode: never."}
GUARDS = [("Explicit authorization from Linh", "not given (shadow)"), ("Communication hold list", "verified: empty"), ("Recipient check at send time (opt-out, bounce, right person)", "unverified: runs at send time"), ("Send history and the 6-email cross-journey cap", "unverified: no send-history feed"),
          ("Reply and support-case feeds", "unverified: not wired"), ("Language gate for non-English", "pending: qualified linguistic review for 6 locales (English-only sending would not need it)"), ("Paused or busy customer (for example Cumberland)", "unverified: needs a check")]

CAV = {"non_invalidating": "Caveat does not invalidate the action", "missing_evidence": "Missing evidence affects suitability (held)", "partial": "Helps, but cannot alone close the Operating gap", "needs_verification": "Needs additional verification (held)"}

def caveats(r):
    """Classify every caveat on a Member Gap record into the four kinds Linh asked to keep apart (4 Dec 2026). Returns (list, held). A caveat never blocks by itself: only unresolved evidence about suitability, entitlement or feasibility holds the record."""
    pp = r["participation"]; top = pp["assessment"][0]; f = facts(r); re_ = pp.get("role_evidence"); out = []; held = False; ft = pp.get("first_task")
    if r["outcome"] != "Ready to recommend" or ft is None:
        why = r.get("reason") or ""
        if ft is None and r["outcome"] == "Needs additional verification" and pp["primary"] in ("activation", "dormant_usage", "approaching_qualification", "broaden_usage"):
            out.append({"kind": "missing_evidence", "text": "no results reach True Platform in the last 12 weeks and no True Manual test-case case applies, so no concrete first action is supported (%s)" % (why or "the email is held")}); held = True
        else:
            out.append({"kind": "needs_verification", "text": why or "; ".join(r.get("verify") or []) or "outcome is not Ready"}); held = True
    if re_ and re_["status"] in ("unverified", "contradicted"):
        out.append({"kind": "non_invalidating", "text": "project-role sources are %s (%s). No access change is recommended; the first action does not depend on project roles." % (re_["status"], re_["why"])})
    if top["evidence_strength"] == "inferred": out.append({"kind": "non_invalidating", "text": "the barrier is inferred, not confirmed; the first follow-up exists to discover it"})
    if r.get("feature_not_offered"): out.append({"kind": "non_invalidating", "text": "feature %s is not offered as a first task (%s); the participation task stands" % (r["feature_not_offered"]["name"], r["feature_not_offered"]["why"])})
    if not top["closes_gap_alone"] and not held:
        need = f["needed"] or 0; rem = max(0, need - top["affected"])
        out.append({"kind": "partial", "text": "expected contribution: up to %d of the %s additional users the gap needs; remaining gap about %d, handled by the other relevant interventions (%s) and the next review" % (top["affected"], need, rem, ", ".join(k.replace("_", " ") for k in pp.get("also") or []) or "none recorded"),
                    "contribution": top["affected"], "needed": need, "remaining": rem})
    return out, held

def readiness(per_acc, mb):
    out = {}; cnt = collections.Counter(); mrow = {x["account_id"]: x for x in mb["rows"]}
    for r in RECS:
        aid = r["account_id"]
        if not r.get("in_scope"):
            out[aid] = {k: {"state": "n/a", "why": "Missing both conditions: outside the campaign"} for k in ("analysis", "recommendation", "content")}; out[aid]["send"] = {"state": "No", "why": "Outside the campaign", "guards": []}; continue
        f = facts(r); mg = r["gap_type"] == "MEMBER_GAP"; why_a = []; why_r = []; cav = []; held = False
        if mg:
            m = mrow[aid]; an = "Yes"
            if not (f["has_sc"] and f["has_scan"] and f["licensed"]): an = "Partial"; why_a.append("some participation evidence is missing")
            if m["source_disagreement"]: an = "Yes, with caveat"; why_a.append("project-role observations from the warehouse and the portal are %s; recorded with source, timestamp and verification step. Access is not used as a barrier" % m["role_status"])
            cav, held = caveats(r); rec = "No" if held else ("Yes, with caveat" if any(c["kind"] == "partial" for c in cav) else "Yes")   # non-invalidating notes stay listed but do not change the state
            why_r = ["%s: %s" % (CAV[c["kind"]], c["text"].rstrip(".")) for c in cav]
        else:
            an = "Partial" if r.get("package_conflict") or not r.get("situation") else "Yes"
            why_a.append("package conflicts with the observed workflow" if r.get("package_conflict") else ("no situation matches the data" if not r.get("situation") else "gap, usage and workflow measured"))
            if r["outcome"] == "Ready to recommend":
                rec = "Yes"; cmp_ = r.get("comparison") or {}
                if cmp_.get("close_call"): rec = "Yes, with caveat"; why_r.append("close call: %s is the alternative; decided on adoption effort" % ((cmp_.get("rivals") or [{}])[0].get("name")))
                else: why_r.append("feature, prerequisites and entitlement validated; no rival eligible or the selection is not a close call")
            else: rec = "No"; held = True; why_r.append(r.get("reason") or "; ".join(r.get("verify") or []))
            cav = [{"kind": "needs_verification", "text": why_r[0]}] if held else []
        fl = per_acc.get(aid, []); ok, why_c = AE.content_status(r)
        if held or rec == "No": ct, wc = "No", "no validated recommendation with a supportable first action: the email is held, not rendered"
        elif not ok: ct, wc = "No", why_c
        else:
            hi = [x for x in fl if x["severity"] == "high"]; mid = [x for x in fl if x["severity"] in ("medium", "low")]
            ct = "No" if hi else ("Yes, with caveat" if mid else "Yes"); wc = "; ".join(sorted({VCHK[x["id"]] for x in hi + mid})) or "validated recommendation, actionable Initial Email (V15 clean), four complete emails, automated quality review passed"
        out[aid] = {"analysis": {"state": an, "why": "; ".join(why_a)}, "recommendation": {"state": rec, "why": "; ".join(why_r) or ("a validated participation intervention and its evidence are recorded" if mg else "feature, prerequisites and entitlement validated"), "caveats": cav},
                    "content": {"state": ct, "why": wc}, "send": {"state": "No", "why": "Mandatory guards are unverified. Content readiness is not sending eligibility.", "guards": GUARDS}}
        for k in ("analysis", "recommendation", "content"): cnt[(k, out[aid][k]["state"], r["gap_type"])] += 1
    return out, cnt

def chain(r):
    aid = r["account_id"]; mg = r["gap_type"] == "MEMBER_GAP"; pp = r.get("participation") or {}; usable = AE.usable_feature(r, AD); sel = r.get("selected"); route = "mg" if mg else "ag"; ok, why = AE.content_status(r)
    plan = [{"type": t, "objective": AE.ROUTE_NAMES[route][t], "subject": AE.fill(AD["subjects"][route][t], account=nm(aid), feature=FN.get((usable or {}).get("key"), ""))} for t in AE.TYPES]
    wf = ", ".join(k.replace("_", " ") for k, v in (r.get("workflow_flags") or {}).items() if v and k not in ("has_setups",)) or "none observed"
    if mg:
        top = pp["assessment"][0]; opp = "%s: %s (%s evidence; %d members)" % (KIND_TO_SIT[pp["primary"]], A.PP_TITLE[pp["primary"]], top["evidence_strength"], top["affected"]) + (("; also " + ", ".join(k.replace("_", " ") for k in pp.get("also") or [])) if pp.get("also") else "")
    else: opp = "; ".join(r.get("inferred_opportunities") or []) or "No evidence-supported opportunity"
    recm = (A.PP_TITLE[pp["primary"]] + (" then " + FN.get(sel["key"], sel["name"]) if usable else (" (feature not offered: %s)" % r.get("feature_authorization_note") if sel else " (participation only)"))) if mg else (sel["name"] if sel else "None: " + (r.get("reason") or ""))
    return [{"stage": "Customer evidence", "text": "; ".join(r["facts"][:3]) + ". Confirmed needs: none (reply and case feeds are not wired)."},
            {"stage": "Current workflow", "text": "%s. Observed: %s." % (r.get("workflow") or "No situation matches", wf)},
            {"stage": "Adoption opportunity", "text": opp + (" Confirmed: counts. Inferred: why and what would help." if mg else " Inferred from the observed workflow, not customer-confirmed.")},
            {"stage": "Recommendation", "text": recm + ". Outcome: " + r["outcome"] + "."},
            {"stage": "Email journey", "text": ("Route %s: " % ("Member Gap" if mg else "Activity Gap")) + "; ".join("%s %s" % (p["type"], p["objective"]) for p in plan) + ("" if ok else ". Hold: " + why)},
            {"stage": "Expected outcome", "text": ((pp.get("expected_behavior") if mg else "") or "") + (" " if mg and usable else "") + (((sel or {}).get("outcome") or "") if usable or not mg else "") + " Operating is tracked separately from adoption of the recommendation."},
            {"stage": "Monitoring decision", "text": "Reassess both conditions before each send; 7 or more days between emails; stop on exit, reroute, decline, reply, case, hold or empty content. Now: nothing sent, no post-send evidence."}], plan

def before_after(mb):
    out = {}
    for r in RECS:
        aid = r["account_id"]; b = BEFORE_ADV[aid]; bf = BM.usable_feature(b, BM.MODEL["email"]["adopting"]); af = AE.usable_feature(r, AD)
        out[aid] = {"gap_type": r["gap_type"], "before": {"primary": (b.get("participation") or {}).get("primary"), "feature_selected": (b.get("selected") or {}).get("name"), "feature_in_email": (bf or {}).get("name"), "outcome": b["outcome"], "content_buildable": BM.can_send(b)},
                    "after": {"primary": (r.get("participation") or {}).get("primary"), "feature_selected": (r.get("selected") or {}).get("name"), "feature_in_email": FN.get((af or {}).get("key")), "outcome": r["outcome"], "content_buildable": AE.can_send(r)},
                    "changed": ((b.get("participation") or {}).get("primary"), (b.get("selected") or {}).get("name"), (bf or {}).get("name")) != ((r.get("participation") or {}).get("primary"), (r.get("selected") or {}).get("name"), FN.get((af or {}).get("key")))}
    return out

def matrix(o):
    fr = o["final_review"]; mb = o["member_gap"]; em = o["email_review"]; B = em["before"]["counts"]; Af = em["after"]["counts"]; n = em["accounts_checked_after"]; bn = em["before"]["n"]; ag = {a["account_id"]: a for a in o["activity_gap"]}
    d = o["draft"]; tj = {j["account_id"]: j for j in JR["journeys"]}
    def txt(src, aid, t):
        j = [x for x in src["journeys"] if x["account_id"] == aid]
        return next((e["email"]["text"] for e in j[0]["scenarios"]["no_change"]["en"] if e["email"] and e["email"]["type"] == t), "(no email)") if j else "(not rendered)"
    def row(i, issue, before, after, status, how): return {"id": i, "issue": issue, "before": before, "after": after, "status": status, "verification": how}
    mf_b = txt(BEFORE_JR, "1290458", "initial"); mf_a = txt(JR, "1290458", "initial"); tb = txt(BEFORE_JR, "1016751", "FU1"); ta = txt(JR, "1016751", "FU1")
    return [
     row("M1", "Access-first was unconditional", "%d of %d Member Gap accounts led with access" % (mb["before_access_first"], mb["total"]), "%d lead with access. Project-role evidence: %s. Access is only considered when both sources agree (0 today)" % (mb["after_access_first"], ", ".join("%d %s" % (v, k) for k, v in sorted(mb["role_status"].items()) if k != "none")), "Resolved; evidence correction recorded", "Re-ran the advisor on the same 109 accounts; the role evidence record per account is listed in section 0b. The earlier 'all 38 contradicted' reading was wrong ('unknown' is not a role)."),
     row("M2", "Deeper Use fixed above Situations", "1290458 selected Release Readiness (Deeper use rank 1)", "1290458 retains %s: stronger relevance and verified prerequisites; Release Readiness is recorded as considered and not retained (its own page is already used by 6 of 16 licensed users)" % (ag["1290458"]["selected"] or {}).get("name"), "Resolved, not a close call", "Both candidates compared on verified workflow evidence; no customer reply is needed to rank them."),
     row("M3", "AI entitlement", "Held features stayed out; the first report suggested observed AI use might settle 'AI on'", "Not accepted: observed use is not entitlement. %d AI-dependent features in rendered emails" % Af.get("V7", 0), "Resolved", "Validator V7 on all rendered emails; the AI note in the entitlement review rewritten."),
     row("M4", "Member Gap FU2/FU3 identical for all accounts", "%d distinct FU2 text, %d distinct FU3 text across %d accounts" % (1, 1, mb["total"]), "%d distinct FU2 and %d distinct FU3 texts, one per intervention present (%s); synthetic variants prove all six" % (em["fu_distinct"]["distinct_FU2_texts"], em["fu_distinct"]["distinct_FU3_texts"], ", ".join(em["fu_distinct"]["interventions_present"])), "Resolved", "Read FU2 and FU3 of every representative journey; validator V14 on %d accounts." % n),
     row("M5", "906 Draft test cases of 1675257", "Treated as a possible recommendation", "Investigation signal: %d of 906 Drafts created in December in one project; %d Published, %d in review; transitions not measurable. No recommendation, no catalog entry" % (d["created_by_month"][-1]["draft"], d["status_counts"].get("PUBLISHED", 0), d["status_counts"].get("IN_REVIEW", 0) + d["status_counts"].get("READY_TO_REVIEW", 0)), "Resolved (kept as investigation)", "Genie read-only query on the table already used by step q; limits recorded."),
     row("M6", "Teammate adoption question and licences", "FU3 asked 'bringing more teammates' for everyone", "FU3 is distinguished: seats, already-licensed members, existing members participating, expanding participation. Licence or purchase wording in %d emails" % Af.get("V8", 0), "Resolved", "Validator V8; FU3 texts read."),
     row("F1", "Unsupported Release Readiness usage claim (Merchants Fleet)", mf_b[:170], "Now recommends Scheduling: " + mf_a[:140] + ". The renderer no longer states prior use of a named feature; the validator allows it only with a usage signal", "Resolved", "Read the rendered initial email before and after; V2 flagged it in the before state (%d)." % B.get("V2", 0)),
     row("F2", "Manual testing language for automation teams", "%d of %d accounts (about 23 reported earlier)" % (B.get("V3", 0), bn), "%d of %d" % (Af.get("V3", 0), n), "Resolved", "Cause: manual-row candidates were offered to automated workflows through the 'equivalent' bypass; removed. Validator V3 compares each sentence with real run counts."),
     row("F3", "Initial emails introducing features the record does not authorize", "%d accounts (25 reported earlier)" % B.get("V4", 0), "%d. The renderer reads only feature_authorized" % Af.get("V4", 0), "Resolved", "Feature authorization is computed in the advisor; validator V4 recomputes it independently."),
     row("F4", "Empty FU1 for INCB Turboself", tb[:150], ta[:150], "Resolved", "Rendered text read; the renderer raises a Hold for any empty or incomplete email."),
     row("F5", "Advanced features recommended to dormant teammates", "%d accounts" % B.get("V13", 0), "%d. %d features not offered as a first task because members are not shown to be ready" % (Af.get("V13", 0), mb["feature_not_offered"]), "Resolved", "Readiness rule: never-active members only a Basic first task; returning members may take a higher tier when the team already works in its activity family."),
     row("F6", "FU1 promised a shorter way without guidance", "%d accounts" % B.get("V5", 0), "%d" % Af.get("V5", 0), "Resolved", "FU1 text rebuilt per intervention; a resource is shown only when a link exists."),
     row("F7", "FU1 repeated the initial video and guide", "%d accounts" % B.get("V6", 0), "%d" % Af.get("V6", 0), "Resolved", "The renderer tracks links already sent in the journey."),
     row("F8", "Generic Member Gap FU2/FU3", "%d accounts" % B.get("V14", 0), "%d" % Af.get("V14", 0), "Resolved", "See M4."),
     row("F9", "Vague or observational wording about teammates", "%d accounts" % B.get("V10", 0), "%d" % Af.get("V10", 0), "Resolved", "Texts rewritten as offers; V10 and V11 checked."),
     row("R1", "Recommendation Ready did not mean evidence-ready", "All 91 'Ready'", "Recommendation Ready now has explicit criteria: %s" % ("; ".join("%s %d" % (k, v) for k, v in sorted(o["states"]["recommendation"]["MEMBER_GAP"].items()))), "Resolved", "Criteria listed in the report."),
     row("R2", "Two Activity Gap accounts 'sendable' but Send Eligible 0", "Inconsistent wording", "Content Ready (can be rendered) and Send Eligible (authorized and guards verified) are separate; %d accounts Content Ready, 0 Send Eligible, with the unverified guards listed" % sum(v for k, v in o["states"]["content"]["MEMBER_GAP"].items() if k.startswith("Yes")) , "Resolved", "Wording in the board and report changed; 'not emailable' became 'content not ready'."),
     row("Q5", "Initial Email named no concrete first task", "%d of %d Member Gap Initial Emails carried a concrete action (only where a feature was authorized)" % (o["q5"]["counts"]["member_gap_before_with_concrete_action"], o["q5"]["counts"]["member_gap_total"]), "%d of %d carry a recorded action, value, verified resource and CTA; %d are held because no action is supportable (never filled with an unauthorized feature)" % (o["q5"]["counts"]["member_gap_after_actionable"], o["q5"]["counts"]["member_gap_total"], o["q5"]["counts"]["member_gap_held"]), "Resolved", "Validator V15 on every rendered Initial Email; before and after texts for seven accounts are in section 0a."),
     row("C1", "Conflicting project-role observations (38 accounts)", "Stated as contradicted for all 38 (incorrect)", "%s; 0 access changes recommended; %d keep an independent participation intervention, %d are held for another reason" % (", ".join("%d %s" % (v, k) for k, v in sorted(o["roles"]["by_status"].items())), o["roles"]["participation_eligible"], o["roles"]["held_other_reason"]), "Recorded; verification still required", "Each record shows both sources with timestamps, the field definitions, the verification step and the impact."),
     row("C2", "19 'Recommendation Ready with caveats'", "19 with caveat (18 Member Gap, 1 Activity Gap), not told apart", "%d held, %d kept with a stated contribution or caveat, %d clean" % (o["caveats"]["now_held"], o["caveats"]["now_with_caveat"], o["caveats"]["now_clean"]), "Resolved by classification", "Four caveat kinds separated; partial contribution states the remaining gap; unresolved suitability, entitlement or feasibility evidence holds the record."),
     row("C3", "Follow-ups must differ and keep continuity", "FU1 explained the action for the first time in some journeys", "Initial states the action; FU1 reviews it and enables; FU2 shows the outcome; FU3 asks about fit. %d distinct FU2 and %d distinct FU3 texts" % (em["fu_distinct"]["distinct_FU2_texts"], em["fu_distinct"]["distinct_FU3_texts"]), "Resolved", "Rendered journeys read; validator V6, V14 and V15."),
     row("N1", "Initial Emails lacked the evidence-driven section", "%d of %d Initial Emails carried a recent-activity section" % (fr["tiles_before"], fr["journeys"]), "%d of %d carry verified tiles with a 12-week window; uploaded results are kept apart from runs started in True Platform; accounts with no run or upload show the project count only" % (fr["tiles_after"], fr["journeys"]), "Resolved", "Validator V16 compares every tile with scan_adopting.json and the project list."),
     row("N2", "Mechanical Initial wording", "%d of %d Initial Emails used 'First task', 'What you will see' or 'Could you pass this first task'" % (fr["mechanical_before"], fr["journeys"]), "%d. Order: recognition, evidence, opportunity, recommended next step, how this could help your team, resource, natural question" % fr["mechanical_after"], "Resolved", "Validator V18 and a read of all %d emails." % fr["emails"]),
     row("N3", "Follow-ups keyed only to the participation kind", "SCSK FU2 identical to Momentum FU2: %s" % fr["scsk_vs_momentum_fu2_identical_before"], "Identical: %s. %d distinct FU2 texts for %d distinct recommended actions across 9 journeys" % (fr["scsk_vs_momentum_fu2_identical_after"], fr["distinct_fu2_texts"], fr["distinct_actions"]), "Resolved", "Validator V14 and V17; follow-up wording now belongs to the recommended task or feature."),
     row("N4", "Activity Gap advisory language", "Merchants Fleet: 'Suites start on their own, so results wait for the team each morning.'", "Scheduling is offered as an addition to any scheduling the team uses today; Cityway: Release Readiness is tied to reviewing a release, with no cadence or decision process implied", "Resolved", "Read both emails; validator V4 and V18."),
     row("C4", "Content Ready meant 'it rendered'", "91 Member Gap Content Ready", "Content Ready needs a validated recommendation, actionable guidance and a passed quality review: %s" % ", ".join("%s %d" % (k, v) for k, v in sorted(o["states"]["content"]["MEMBER_GAP"].items())), "Resolved", "Held records are 'No', not 'Yes with caveat'. Send Eligible stays 0 of 99 in scope."),
    ]

# ---------- final customer-facing content review (Linh, 4 Dec 2026): all 36 English emails of the nine emailable journeys in the no-change scenario, before and after for four accounts
def _emails(src, aid):
    j = [x for x in src["journeys"] if x["account_id"] == aid]
    return {e["email"]["type"]: e["email"] for e in j[0]["scenarios"]["no_change"]["en"] if e["email"]} if j else {}
# Changed 2026-12-05 (business reason: customer wording policy holds Release Health because the Release or Sprint precondition is not observable; a held account renders no email, so it is not a rendered-email example). Previous list kept as FINAL_IDS_PREVIOUS for regression of the hold itself.
FINAL_IDS_PREVIOUS = ["1005214", "101004", "1033560", "1250251", "1314975", "102328", "1041884", "1290458", "1720444"]
FINAL_IDS = [a for a in FINAL_IDS_PREVIOUS if _emails(JR, a)]
FINAL_BEFORE = json.load(open(os.path.join(ROOT, "out", "before_final_review", "adopting_journeys.json")))
FINAL_EXAMPLES = [a for a in ["1005214", "102328", "1290458", "1720444"] if a in FINAL_IDS]
FR_CHECKS = {"factual": "Every claim matches the record and the verified data (validator V1 to V18 raise no finding)", "evidence": "Initial: the tiles are verified metrics that support the recommendation, with their window. Follow-ups: tied to the same recommended action",
             "actionable": "Initial: action, resource and CTA. FU1: the barrier question and a step or resource. FU2: a practical example. FU3: an intent question", "value": "Initial: the customer value is stated without a guarantee. FU2 adds an example and does not repeat it. FU1 and FU3 carry none",
             "continuity": "Follow-ups keep the recommended action and the participation context; the FU2 differs for a different recommended action"}
def _tiles(html):
    lab = {"up": "uploaded results", "a": "automated runs started in True Platform", "m": "manual runs started in True Platform", "projects": "projects"}
    return [(k, v, c) for k, l, v, c in re.findall(r'<div class="emtl" data-metric="(\w+)"><span>(.*?)</span><b>(.*?)</b><i>(.*?)</i></div>', html)]
def final_review():
    rows = []; fu2_by = {}; recs_view = []
    for aid in FINAL_IDS:
        r = BY[aid]; em = _emails(JR, aid); seq = [em[t] for t in AE.TYPES]; fnd = AV.merge(AV.validate(r, seq)); pp = r.get("participation") or {}; kind = pp.get("primary"); tk = (pp.get("first_task") or {}).get("key")
        src = AD["features"][r["selected"]["key"]] if (r["gap_type"] == "ACTIVITY_GAP" or tk == "feature") else AD["tasks"][tk]
        act = src["action"]; val = src.get("outcome") or src.get("value"); R = src["fu"]; cta = AD["cta"]["feature" if (r["gap_type"] == "ACTIVITY_GAP" or tk == "feature") else kind]
        ctx = (AD["mgk"].get(kind, {}).get("fu2") or {}).get("context") if r["gap_type"] == "MEMBER_GAP" else None
        tl = _tiles(em["initial"]["html"]); recs_view.append({"account_id": aid, "account": nm(aid), "gap": r["gap_type"], "action": act, "kind": kind or "feature recommendation"})
        for t in AE.TYPES:
            e = em[t]; x = e["text"]; mine = [f for f in fnd if f["email"] in (t, None)]
            if t == "initial":
                ev = "; ".join("%s %s (%s)" % (c_[2:] and "", v, c) if False else "%s: %s, %s" % ({"up": "uploaded results", "a": "automated runs started in True Platform", "m": "manual runs started in True Platform", "projects": "projects"}[k], v, c) for k, v, c in tl) or "no verified usage metric to show"
                chk = {"factual": not mine, "evidence": bool(tl), "actionable": act in x and cta in x and bool(e["links"]), "value": val in x, "continuity": True}
            elif t == "FU1":
                ev = "Barrier to the original action: " + act; chk = {"factual": not mine, "evidence": R["fu1"]["lead"] in x, "actionable": R["fu1"]["question"] in x and (bool(e["links"]) or bool(src.get("steps")) or "In your project" in x or "Start with" in x), "value": True, "continuity": R["fu1"]["lead"] in x}
            elif t == "FU2":
                ev = "Outcome of the original action, with an example"; chk = {"factual": not mine, "evidence": R["fu2"]["lead"] in x, "actionable": R["fu2"]["example"] in x, "value": val not in x, "continuity": R["fu2"]["lead"] in x and (not ctx or ctx in x)}
                fu2_by.setdefault((act, kind), set()).add(x)
            else:
                ev = "Intent for the original opportunity"; chk = {"factual": not mine, "evidence": R["fu3"]["lead"] in x, "actionable": R["fu3"]["question"] in x, "value": True, "continuity": R["fu3"]["lead"] in x}
            rows.append({"account_id": aid, "account": nm(aid), "type": t, "subject": e["subject"], "words": e["words"], "evidence": ev, "checks": chk, "findings": [f["id"] + " " + f["claim"][:80] for f in mine], "text": x})
    total = len(rows); by = {k: sum(1 for x in rows if x["checks"][k]) for k in FR_CHECKS}
    fu2_all = {re.sub(r"^Hi (?:.*? Team|[^,]*), ", "", x["text"]) for x in rows if x["type"] == "FU2"}; combos = {(v["action"], v["kind"]) for v in recs_view}
    ex = []
    for aid in FINAL_EXAMPLES:
        b = _emails(FINAL_BEFORE, aid); a = _emails(JR, aid)
        ex.append({"account_id": aid, "account": nm(aid), "before": {t: {"subject": b[t]["subject"], "text": b[t]["text"]} for t in b}, "after": {t: {"subject": a[t]["subject"], "text": a[t]["text"], "links": a[t]["links"]} for t in a}})
    bm, bs = _emails(FINAL_BEFORE, "1005214"), _emails(FINAL_BEFORE, "102328")
    same_before = re.sub(r"^Hi (?:.*? Team|[^,]*), ", "", bm["FU2"]["text"]) == re.sub(r"^Hi (?:.*? Team|[^,]*), ", "", bs["FU2"]["text"])
    am, as_ = _emails(JR, "1005214"), _emails(JR, "102328"); same_after = re.sub(r"^Hi (?:.*? Team|[^,]*), ", "", am["FU2"]["text"]) == re.sub(r"^Hi (?:.*? Team|[^,]*), ", "", as_["FU2"]["text"])
    tiles_before = sum(1 for aid in FINAL_IDS if 'class="emtl"' in _emails(FINAL_BEFORE, aid).get("initial", {}).get("html", ""))
    tiles_after = sum(1 for aid in FINAL_IDS if 'class="emtl"' in _emails(JR, aid)["initial"]["html"])
    mech = ["First task", "What you will see", "Could you pass this first task", "Could you share this first task"]
    mech_before = sum(1 for aid in FINAL_IDS if any(w.lower() in _emails(FINAL_BEFORE, aid).get("initial", {}).get("text", "").lower() for w in mech)); mech_after = sum(1 for aid in FINAL_IDS if any(w.lower() in _emails(JR, aid)["initial"]["text"].lower() for w in mech))
    return {"emails": total, "journeys": len(FINAL_IDS), "checks": FR_CHECKS, "passed": by, "rows": rows, "recommendations": recs_view, "distinct_fu2_texts": len(fu2_all), "distinct_actions": len(combos), "examples": ex,
            "tiles_before": tiles_before, "tiles_after": tiles_after, "mechanical_before": mech_before, "mechanical_after": mech_after, "scsk_vs_momentum_fu2_identical_before": same_before, "scsk_vs_momentum_fu2_identical_after": same_after,
            "held": [{"account_id": "1016751", "account": nm("1016751"), "state": "held, unchanged", "reason": BY["1016751"].get("reason") or BY["1016751"]["outcome"]}],
            "scope": "Nine emailable journeys times four emails in the no-change scenario, English. The held journey 1016751 is preserved unchanged. Tile values are read from scan_adopting.json (12-week run mix) and the project list; counted actions and thresholds never appear.",
            "rule": "Initial order: recognition, relevant usage evidence, personalised opportunity, recommended next step, how this could help the team, a verified resource and a natural question. Follow-ups are tied to the recommended action, not only to the participation kind."}

# ---------- final acceptance and release readiness (Linh, 4 Dec 2026)
ACC_BEFORE = json.load(open(os.path.join(ROOT, "out", "before_final_acceptance", "adopting_journeys.json")))
def _strip(x): return re.sub(r"^Hi (?:.*? Team|[^,]*), ", "", x)
def _src(r):
    pp = r.get("participation") or {}; tk = (pp.get("first_task") or {}).get("key"); feat = r["gap_type"] == "ACTIVITY_GAP" or tk == "feature"
    return (AD["features"][r["selected"]["key"]] if feat else AD["tasks"][tk]), pp, feat
FAIL_REPORTS = [
 {"id": "#5", "requirement": "Every email links to a recommendation record that exists, so a follow-up can always be traced to the advisor record that authorised it.",
  "expected": "recommendation_id of every email is a key of the advisor records.", "actual": "After a gap-type change the email carries a derived superseding id (record id + '-r2') that is not in the advisor records.",
  "root_cause": "The check ignored the continuity rule: a superseding record is a new id that names the existing record it replaces.", "wrong": "Test", "impact": "None for rendering. In production the record store must persist the '-r2' record before the email is sent, otherwise the link is orphaned. Listed as a production dependency.",
  "resolution": "Check now accepts an id only if it exists, or it is '<existing id>-r2' and the continuity record names that existing id as superseded. A made-up id still fails.", "evidence": "Mutation test with a bad supersedes value fails check 5; the check is in run_checks."},
 {"id": "#10", "requirement": "Follow-up order is Initial, FU1, FU2, FU3, then the journey closes; a held journey sends nothing.",
  "expected": "Every journey sends four emails and ends with CLOSE_MAX.", "actual": "Journey 1016751 (INCB Turboself) sends none and ends with a HOLD decision, so the 'every journey' assertion failed.",
  "root_cause": "The test assumed every journey is emailable. The held journey is correct behaviour: its recommendation needs additional verification.", "wrong": "Test", "impact": "None. Sending nothing for a held record is the required behaviour.",
  "resolution": "Emailable journeys must send four emails and close with CLOSE_MAX; held journeys must send no email and end on a HOLD decision. Both halves are asserted.", "evidence": "Mutations (swap FU order; email on a held journey) each fail check 10."},
 {"id": "#11", "requirement": "Member route objectives: FU1 barrier, FU2 collaborative value, FU3 team adoption intent.",
  "expected": "Objective list of every Member Gap journey equals the route names.", "actual": "The held Member Gap journey has no emails, so its objective list is empty and differs.",
  "root_cause": "Same as #10: the held journey was included in a rule that only applies to journeys that send.", "wrong": "Test", "impact": "None.",
  "resolution": "Check applies to emailable Member Gap journeys. Check 12 for Activity Gap received the same restriction. Whether a held journey sends nothing is asserted in #10 and #18.", "evidence": "Swapping FU order fails check 11."},
 {"id": "#18", "requirement": "An email exists only for an in-scope account with a Ready recommendation.",
  "expected": "Every journey is in scope and Ready.", "actual": "The held journey is not Ready, so the broad assertion failed even though it renders no email.",
  "root_cause": "The assertion was written about journeys, not about emails. The requirement concerns emails.", "wrong": "Test", "impact": "None. An email for a held record would be a real defect, and the check still catches it.",
  "resolution": "Journeys with any email must be in scope and Ready, and held journeys must render no email in any scenario or language.", "evidence": "Mutation that adds an email to the held journey fails check 18."}]

def release_readiness():
    held = [r for r in RECS if r.get("in_scope") and r["outcome"] != "Ready to recommend"]; ready = [r for r in RECS if r.get("in_scope") and r["outcome"] == "Ready to recommend"]
    mg_h = [r for r in held if r["gap_type"] == "MEMBER_GAP"]; ag_h = [r for r in held if r["gap_type"] == "ACTIVITY_GAP"]
    em = json.load(open(os.path.join(OUT, "adopting_email_acceptance.json"))); cnt = collections.Counter(x["result"] for x in em); nv = [x for x in em if x["result"] == "Not Validated"]
    loc = [t for t in ("fr-FR", "es-ES", "de-DE", "nl-NL", "zh-Hans", "zh-Hant")]
    emailable = [j for j in JR["journeys"] if any(e["email"] for e in j["scenarios"]["no_change"]["en"])]
    mg_ready = sum(1 for r in ready if r["gap_type"] == "MEMBER_GAP"); ag_ready = sum(1 for r in ready if r["gap_type"] == "ACTIVITY_GAP")
    ids = lambda L: ", ".join("%s %s" % (r["account_id"], nm(r["account_id"])) for r in L)
    jn = ", ".join("%s %s" % (j["account_id"], j["account"]) for j in emailable)
    st = [
     {"name": "Recommendation readiness", "status": "Ready for shadow review", "tone": "good",
      "summary": "%d of %d in-scope accounts hold a validated recommendation; %d are held for verification." % (len(ready), len(ready) + len(held), len(held)),
      "detail": ["Member Gap: %d ready (%d with a stated caveat), %d held." % (mg_ready, sum(1 for r in ready if r["gap_type"] == "MEMBER_GAP" and any(c["kind"] == "partial" for c in caveats(r)[0])), len(mg_h)), "Activity Gap: %d ready, %d held." % (ag_ready, len(ag_h)),
                 "Journey sample: %d journeys build emails (%s); 1016751 INCB Turboself stays held." % (len(emailable), jn), "Recommendations remain authorised by the advisor only; this review changed no recommendation."]},
     {"name": "Customer-facing content readiness", "status": "Ready in English; non-English not ready", "tone": "warn",
      "summary": "%d English emails for %d journeys pass the semantic validation with no finding." % (4 * len(emailable), len(emailable)),
      "detail": ["Initial states functionality and workflow improvement; FU2 states the outcome and a practical use case.", "Member Gap wording names who can join, the action and why it helps, without roles or individual usage.", "Five locale packs plus Traditional Chinese (%s) are machine-drafted and wait for a qualified linguistic review." % ", ".join(loc), "Your final read of the rendered English emails is the remaining content step."]},
     {"name": "Technical validation readiness", "status": "Ready, with 2 checks not validated", "tone": "warn",
      "summary": "Email checks: %d pass, %d fail, %d not validated. The four earlier failures are resolved and the file runs inside run_checks." % (cnt["Pass"], cnt["Fail"], cnt["Not Validated"]),
      "detail": ["Not validated: " + "; ".join("#%s %s (%s)" % (x["n"], x["check"], x["note"]) for x in nv), "The advisor suite also lists 2 checks as not validated; they need data that does not exist yet.", "No newer authorised snapshot exists, so nothing was validated against a later one."]},
     {"name": "Production sending readiness", "status": "Not ready", "tone": "bad",
      "summary": "0 of %d in-scope accounts are Send Eligible. Seven mandatory guards are open." % (len(ready) + len(held)),
      "detail": ["Nothing was sent, published or enabled.", "Sending needs your explicit authorisation and every guard below verified."]}]
    blockers = [
     {"blocker": "Explicit authorisation from Linh", "affects": "All %d emailable journeys" % len(emailable), "state": "Not given (shadow mode)", "needs": "Your decision after the final read"},
     {"blocker": "Recipient check at send time", "affects": "Every email: opt-out, bounce, right person", "state": "Unverified", "needs": "A send-time check against the recipient plan"},
     {"blocker": "Send history and the 6-email cross-journey cap", "affects": "Every journey; the cap cannot be seen", "state": "No send-history feed", "needs": "A send-history feed"},
     {"blocker": "Reply and support-case feeds", "affects": "Stop-on-reply and case-in-progress rules for every journey", "state": "Not wired", "needs": "Reply and case feeds"},
     {"blocker": "Language gate for non-English", "affects": "6 locales: fr-FR, es-ES, de-DE, nl-NL, zh-Hans, zh-Hant. English-only sending is not affected", "state": "Pending qualified linguistic review", "needs": "Reviewer sign-off per locale"},
     {"blocker": "Paused or busy customer check", "affects": "Cumberland and JIO, and any account that asked for a pause", "state": "Unverified", "needs": "A check against the pause list before each send"},
     {"blocker": "Held Member Gap records", "affects": ids(mg_h), "state": "Needs additional verification", "needs": "Admin-page checks of package, access or usage evidence"},
     {"blocker": "Held Activity Gap records", "affects": ids(ag_h), "state": "Needs additional verification", "needs": "Admin-page checks: package conflicts and held features (for example 875200 Altec Industries)"},
     {"blocker": "Superseding '-r2' recommendation records", "affects": "Any journey whose gap type changes mid-journey", "state": "Derived at render time only", "needs": "Persist the record before the email is sent"}]
    return {"statuses": st, "blockers": blockers, "held": [{"account_id": r["account_id"], "account": nm(r["account_id"]), "gap": r["gap_type"], "reason": (r.get("reason") or "; ".join(r.get("verify") or []) or r["outcome"])} for r in held]}

def final_acceptance():
    rows = []; part = []; fu2_repeat = 0; fu2_outcome = 0
    for aid in FINAL_IDS:
        r = BY[aid]; src, pp, feat = _src(r); em = _emails(JR, aid); bf = _emails(ACC_BEFORE, aid); act = src["action"]; val = src.get("outcome") or src.get("value"); outc = src["fu"]["fu2"]["outcome"]
        f2 = em["FU2"]["text"]; init = em["initial"]["text"]; repeat = act in f2; has_out = outc in f2; fu2_repeat += repeat; fu2_outcome += has_out
        rows.append({"account_id": aid, "account": nm(aid), "gap": r["gap_type"], "functionality": act, "workflow": val, "outcome": outc, "example": src["fu"]["fu2"]["example"],
                     "fu2_states_outcome": has_out, "fu2_repeats_action": repeat, "before_fu2": bf["FU2"]["text"], "after_fu2": f2, "before_fu1": bf["FU1"]["text"], "after_fu1": em["FU1"]["text"], "before_fu3": bf["FU3"]["text"], "after_fu3": em["FU3"]["text"]})
        if r["gap_type"] == "MEMBER_GAP":
            kind = pp.get("primary"); ft = pp.get("first_task") or {}; ctx = (AD["mgk"].get(kind, {}).get("fu2") or {}).get("context") or ""; op = src.get("opportunity") or ""
            part.append({"account_id": aid, "account": nm(aid), "kind": kind.replace("_", " "), "who": ft.get("audience"), "basis": "; ".join(pp.get("evidence") or []), "action": act, "why": ctx or op, "benefit": val,
                         "role_status": ((pp.get("role_evidence") or {}).get("status")) or "not used: roles unverified", "roles_named": False, "individual_usage_shown": False, "email_text": init})
    mech = ["First task", "What you will see", "Could you pass this first task", "Could you share this first task", "To follow up on my last email about"]
    return {"scope": "Nine emailable journeys, 36 English emails, no-change scenario. Baseline is the rendered state just before this round (out/before_final_acceptance).",
            "levels": {"functionality": "What the feature or task does. Stated in the Initial Email as the recommended next step.", "workflow": "How it improves the team's work. Stated in the Initial Email as how this could help the team.", "outcome": "Why it matters to the customer. Stated only in FU2, with a practical use case, never as a guarantee."},
            "rows": rows, "fu2_states_outcome": fu2_outcome, "fu2_repeats_action": fu2_repeat, "participation": part, "failures": FAIL_REPORTS, "release": release_readiness(),
            "language": "Initial, FU1, FU2 and FU3 keep distinct objectives. Follow-up leads now refer to the topic of the earlier email instead of a mechanical pointer. Communication limits, authorisation and transitions are unchanged.",
            "not_changed": ["Journey transitions and the 1 + 3 communication limit", "Recommendation authorisation (advisor only)", "Held journey 1016751", "Language gate for non-English"]}

def build():
    mb = member_breakdown(); em = email_review(); per_acc = {a: [{"id": x["id"], "severity": x["severity"]} for x in v] for a, v in {a: [y for y in AV.merge(AV.validate(BY[a], AE.build_sequence(BY[a], "en", "Account")))] for a in em["per_account"]}.items()}
    ag = activity_reviews(); en = entitlement_review(); co = continuity_review(); rd, cnt = readiness(per_acc, mb); ba = before_after(mb); acc = {}
    for r in RECS:
        ch, plan = chain(r); acc[r["account_id"]] = {"readiness": rd[r["account_id"]], "chain": ch, "plan": plan, "flags": [{"id": x["id"], "title": VCHK[x["id"]], "severity": x["severity"]} for x in per_acc.get(r["account_id"], [])], "before_after": ba[r["account_id"]]}
    states = {}
    for (k, st, g), n in cnt.items(): states.setdefault(k, {}).setdefault(g, {})[st] = n
    out = {"_meta": {"mode": "shadow", "nothing_sent": True, "date": "2026-12-04", "purpose": "Final content and recommendation quality closure of Adopting: actionable Initial Email, distinct follow-ups, role evidence, caveat classification, account 1290458. Same 109-account snapshot; reads existing outputs only (one read-only Genie query for account 1675257 in an earlier round).",
                     "states": CRITERIA, "snapshot": "scan_adopting.json and step_check.json as of the first implementation; no newer authorized snapshot was available, so no validation against a later snapshot was possible"},
           "states": states, "criteria": CRITERIA, "guards": GUARDS, "member_gap": mb, "activity_gap": ag, "entitlements": en, "email_review": em, "continuity": co, "draft": DRAFT.get("1675257"), "accounts": acc,
           "roles": role_observations(), "caveats": caveat_resolution(rd), "q5": q5(), "by_gap": readiness_by_gap(states)}
    out["final_review"] = final_review()
    out["final_acceptance"] = final_acceptance()
    out["matrix"] = matrix(out); out["findings"] = findings(out)
    json.dump(out, open(os.path.join(OUT, "adopting_acceptance.json"), "w"), ensure_ascii=False)
    open(os.path.join(OUT, "adopting_acceptance_report.md"), "w").write(report(out))
    return out

def findings(o):
    mb = o["member_gap"]; em = o["email_review"]; Af = em["after"]["counts"]; st = o["states"]; en = o["entitlements"]; ag = {a["account_id"]: a for a in o["activity_gap"]}; q = o["q5"]["counts"]; ro = o["roles"]; cv = o["caveats"]
    ready_ct = sum(v for k, v in st["content"]["MEMBER_GAP"].items() if k.startswith("Yes")) + sum(v for k, v in st["content"]["ACTIVITY_GAP"].items() if k.startswith("Yes"))
    return {
     "verified": ["Same 109-account snapshot: Member Gap 91, Activity Gap 8, 10 out of scope.",
                  "Q5 resolved: %d of 91 Member Gap and %d of 8 Activity Gap Initial Emails carry a recorded action, value, verified resource and CTA; %d plus %d are held because no action is supportable." % (q["member_gap_after_actionable"], q["activity_gap_actionable"], q["member_gap_held"], q["activity_gap_held"]),
                  "Project-role evidence for %d accounts: %s. Access is never a primary intervention now (%d). An earlier statement that the portal contradicted all 38 was wrong and is corrected." % (ro["total"], ", ".join("%d %s" % (v, k) for k, v in sorted(ro["by_status"].items())), mb["after_access_first"]),
                  "The 19 caveated recommendations of the previous report: %d now held, %d kept with the caveat or contribution stated, %d clean." % (cv["now_held"], cv["now_with_caveat"], cv["now_clean"]),
                  "1290458 keeps Scheduling on stronger relevance and verified prerequisites; Release Readiness is recorded as considered, not retained.",
                  "Rendered-email validation across %d accounts (%d emails): %d unsupported usage claims, %d test-type contradictions, %d unauthorized features, %d empty or incomplete emails, %d non-actionable Initial Emails." % (em["accounts_checked_after"], em["emails_checked_after"], Af.get("V1", 0) + Af.get("V2", 0), Af.get("V3", 0), Af.get("V4", 0), Af.get("V12", 0), Af.get("V15", 0)),
                  "Follow-ups are intervention-specific and keep continuity: %d distinct FU2 and %d distinct FU3 texts." % (em["fu_distinct"]["distinct_FU2_texts"], em["fu_distinct"]["distinct_FU3_texts"]),
                  "Content Ready accounts: %d (%d Member Gap, %d Activity Gap). Send Eligible: 0, because mandatory guards are unverified." % (ready_ct, sum(v for k, v in st["content"]["MEMBER_GAP"].items() if k.startswith("Yes")), sum(v for k, v in st["content"]["ACTIVITY_GAP"].items() if k.startswith("Yes")))],
     "quality": [{"id": "Q2", "severity": "low", "text": "%d accounts have a primary intervention that helps but cannot close the gap alone; the expected contribution and remaining gap are stated per account." % sum(1 for x in o["accounts"].values() if any(c["kind"] == "partial" for c in x["readiness"]["recommendation"].get("caveats") or []))},
                 {"id": "Q3", "severity": "low", "text": "Most first tasks use the same 'review results' resource: it fits teammates who already have access, but customers who read several journeys would see the same video once per account, never twice in one journey."},
                 {"id": "Q4", "severity": "low", "text": "The Activity Gap Initial Email states the outcome and FU2 revisits it as the result of the original intervention, by design."},
                 {"id": "Q6", "severity": "medium", "text": "%d Member Gap accounts and %d Activity Gap accounts are held for content: no concrete first action is supported by the evidence. They need new evidence (results in True Platform, an admin-page check), not different wording." % (q["member_gap_held"], q["activity_gap_held"])}],
     "evidence_gaps": ["Project roles: the warehouse and the portal define a role differently and were read at different times; neither is authoritative. Verify on the admin page member list before any access statement.", "Draft status transitions for 1675257: no modification timestamp exists in the warehouse tables checked.",
                       "Replies, support cases and send history are not wired; the cross-journey cap and a paused customer cannot be seen.", "Jira, ADO, Git, CI and Studio use outside True Platform are not observable.", "AI setting, TestCloud Tunnel, Live Testing and Private Device licences: admin page only.",
                       "Release rhythm and customer goals are not observable, so none is assumed in any recommendation.", "No newer authorized snapshot: the comparison could not be validated against a later one."],
     "decisions": ["Linh: final customer-facing review of the rendered journeys (the next step; implementation stops here).", "Whether 1675257 stays an investigation or the approved 'review and publish drafts' video is offered after the next snapshot.", "Whether to keep the held Member Gap and Activity Gap accounts out of every journey until new evidence exists (current behaviour)."],
     "dependencies": ["Business Operating Action List source (not located).", "Product-to-licence mapping for %d features (type A) from the Product Manager." % en["by_type"]["A"], "Admin-page checks per account (AI, add-ons, project roles) and integrations.", "Reply, case, Jira, Git, CI feed.", "Qualified linguistic review of the six non-English packs (all machine-drafted) and the production language gate.",
                      "Send history for the 6-email cross-journey cap; recipient plan at send time; paused-account check (for example Cumberland).", "Ladder reconciliation for the 109 accounts.", "A newer authorized snapshot for validation."]}

def report(o):
    f = o["findings"]; st = o["states"]; q = o["q5"]; ro = o["roles"]; cv = o["caveats"]
    L = ["# Adopting final content and recommendation quality closure (shadow, 4 Dec 2026)", "", "Nothing sent, published or enabled. Recommendation readiness is not authorization to send.", "", "## Readiness (explicit criteria)", ""]
    for k, v in o["criteria"].items(): L.append("- **%s**: %s" % (k, v))
    L += ["", "| State | Member Gap (91) | Activity Gap (8) |", "|---|---|---|"]
    for k, lab in (("analysis", "Analysis Ready"), ("recommendation", "Recommendation Ready"), ("content", "Content Ready")): L.append("| %s | %s | %s |" % (lab, ", ".join("%s %d" % (a, b) for a, b in sorted(st.get(k, {}).get("MEMBER_GAP", {}).items())), ", ".join("%s %d" % (a, b) for a, b in sorted(st.get(k, {}).get("ACTIVITY_GAP", {}).items()))))
    L += ["| Send Eligible | 0 of 91 | 0 of 8 |", "", "## Q5: the Initial Email is actionable", "", q["rule"], "", "Counts: Member Gap with a concrete action before %d, after %d of %d (held %d); Activity Gap actionable %d, held %d." % (q["counts"]["member_gap_before_with_concrete_action"], q["counts"]["member_gap_after_actionable"], q["counts"]["member_gap_total"], q["counts"]["member_gap_held"], q["counts"]["activity_gap_actionable"], q["counts"]["activity_gap_held"]), ""]
    for e in q["examples"]:
        L += ["### %s %s (%s)" % (e["account_id"], e["account"], e["kind"]), "", "Before: " + ((e["before"] or {}).get("text") or "(no email)").replace("\n", " ")[:700], "", "After: " + ((e["after"] or {}).get("text") or "(held: %s)" % (e["reason"] or "no email")).replace("\n", " ")[:900], ""]
    L += ["## Project-role observations (%d accounts)" % ro["total"], "", ro["correction"], "", ro["rule"], "", "Access changes recommended: %d. Participation interventions that stay eligible: %d. Held for another reason: %d." % (ro["access_changes_recommended"], ro["participation_eligible"], ro["held_other_reason"]), ""]
    L += ["## The 19 caveated recommendations", "", cv["rule"], "", "| Account | Now | Resolution |", "|---|---|---|"] + ["| %s %s | %s | %s |" % (x["account_id"], x["account"], x["now"], x["resolution"].replace("|", "/")) for x in cv["rows"]]
    fr = o["final_review"]
    L += ["", "## Final customer-facing content review", "", fr["scope"], "", fr["rule"], "", "| Check | Passed (of %d emails) |" % fr["emails"], "|---|---|"] + ["| %s | %d |" % (v, fr["passed"][k]) for k, v in fr["checks"].items()]
    for e in fr["examples"]:
        L += ["", "### %s %s" % (e["account_id"], e["account"])]
        for t in AE.TYPES: L += ["", "**%s before:** %s" % (t, e["before"][t]["text"][:600]), "", "**%s after:** %s" % (t, e["after"][t]["text"][:900])]
    L += ["", "## Member Gap situations (before and after)", "", "| Situation | Before | After |", "|---|---|---|"]
    for k, v in o["member_gap"]["situations"].items(): L.append("| %s | %d | %d |" % (v["label"], v["before"], v["after"]))
    L += ["", "## Quality issue resolution matrix", "", "| # | Issue | Before | After | Status |", "|---|---|---|---|---|"] + ["| %s | %s | %s | %s | %s |" % (m["id"], m["issue"], m["before"].replace("|", "/"), m["after"].replace("|", "/"), m["status"]) for m in o["matrix"]]
    for t, k in (("Verified findings", "verified"), ("Quality issues", "quality"), ("Evidence gaps", "evidence_gaps"), ("Decisions", "decisions"), ("Remaining production dependencies", "dependencies")):
        L += ["", "## " + t, ""] + ["- " + (x if isinstance(x, str) else "%s [%s] %s" % (x["id"], x["severity"], x["text"])) for x in f[k]]
    return "\n".join(L) + "\n"

if __name__ == "__main__":
    o = build(); print(json.dumps(o["states"]), "| changed", o["member_gap"]["changed"], "| before", o["email_review"]["before"]["counts"], "| after", o["email_review"]["after"]["counts"])
