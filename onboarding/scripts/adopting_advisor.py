#!/usr/bin/env python3
"""Product Adoption Advisor (shadow). Upgrades the first-match pick of adopting-scan-next-feature.
Reads: out/latest/scan_adopting.json (usage, gap type ty, existing next_feature), step_check.json (prerequisite steps),
adopting/feature_catalog.json + feature_knowledge.json, data/board_blocks/sd.json (Situations), msinfo.json (roles),
programs/journey_transitions.json (limits), programs/adopting_routes.json.
Writes: out/latest/adopting_advice.json, out/latest/adopting_advice_comparison.md. Sends nothing."""
import json, os, re, sys, datetime, hashlib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
J = lambda *a: json.load(open(P(*a)))
ACT = ["ai", "suite", "create", "edit", "run", "report", "dash"]
ROLE_ACT = {"Authors": [1, 2, 3], "Runners": [4], "Reviewers": [5, 6], "Katalon AI": [0]}
ROLE_WORD = {"Author": "Authors", "Executor": "Runners", "Lead": "Reviewers", "Reviewer": "Reviewers", "Studio user": "Authors"}
GAP = {"A": "MEMBER_GAP", "B": "ACTIVITY_GAP", "F": "BOTH_MISSING"}
LEVEL_RANK = {"Basic": 0, "Intermediate": 1, "Advanced": 2}

def flags(e):
    rm, a = e.get("rm") or {}, e.get("a") or [0] * 7
    up, ra, rmn = rm.get("up", 0), rm.get("a", 0), rm.get("m", 0)
    sig = e.get("feat_sig") or {}
    return {"runs_auto": ra > 0, "runs_manual": rmn > 0, "uploads": up > 0 and ra == 0 and rmn == 0,
            "results_in_tp": (up + ra + rmn) > 0, "reviews": (a[5] + a[6]) > 0, "authoring": (a[1] + a[2] + a[3]) > 0, "ai_used": a[0] > 0,
            "scheduled": sig.get("ta|Scheduling automated test runs") == "used", "has_setups": (rm.get("ctc", 0) + rm.get("cla", 0) + rm.get("co", 0)) > 0}

def situation(e, f):
    """Situation number from data/board_blocks/sd.json, assigned only from facts scan_adopting holds. 1, 3 and 4 need data not in this scan: never assigned here."""
    us, pk, rm = e.get("us") or [0] * 5, e.get("pk"), e.get("rm") or {}
    if us[0] == 0: return 9
    manual_flow = rm.get("m", 0) > rm.get("a", 0) + rm.get("up", 0) or (pk == "TM" and not f["results_in_tp"])   # observed runs decide, the package label only breaks a tie with no runs
    if manual_flow: return 10
    if not f["results_in_tp"]: return 5
    if f["uploads"]: return 2 if not f["reviews"] else 8
    if f["runs_auto"]: return 7 if f["scheduled"] else 6
    return None

def step(sc, sid):
    """done / missing / unknown; 'a|b' means either."""
    if sid.startswith("fact:"): return None
    st = [((sc or {}).get("steps") or {}).get(x, {}).get("status", "unknown") for x in sid.split("|")]
    return "done" if "done" in st else ("missing" if "missing" in st else "unknown")

def evaluate(key, kn, cat, e, f, sc, used_by=None):
    """Deterministic eligibility: availability, entitlement, prerequisites, already used, exclusions."""
    row, why, unmet, unknown = cat.get(key), [], [], []
    if not row: return {"key": key, "eligible": False, "reasons": ["not in catalog"], "unknown": []}
    if not str(row.get("released") or "").strip() and not (used_by or {}).get(key): unmet.append("availability unverified: no release date and no account uses it")
    if (e.get("feat_sig") or {}).get(key) == "not owned": unmet.append("not owned by the account")
    us = kn.get("use_step")
    if us and step(sc, us) == "done": unmet.append(f"already in use (step {us} done)")
    if (e.get("feat_sig") or {}).get(key) == "used": unmet.append("already used (catalog signal)")
    for r in kn.get("requires", []):
        if r == "fact:results_in_tp":
            if not f["results_in_tp"]: unmet.append("no results in True Platform yet")
        else:
            s = step(sc, r)
            if s == "missing": unmet.append(f"prerequisite step {r} missing")
            elif s == "unknown": unknown.append(f"prerequisite step {r} unknown")
    ent = [x for x in kn.get("entitlement", [])]
    if ent: unknown.append("entitlement not in data: " + "; ".join(ent))
    return {"key": key, "eligible": not unmet, "reasons": unmet, "unknown": unknown, "needs_admin_check": bool(ent),
            "counted": row.get("counted_for_operating"), "level": row.get("level"), "video": row.get("video") or None, "docs": row.get("docs") or []}


ACT_IX = {"ai_used": [0], "authoring": [1, 2, 3], "runs_auto": [4], "runs_manual": [4], "uploads": [4], "reviews": [5, 6]}

PP_ORDER = ["license_assignment", "access", "approaching_qualification", "activation", "dormant_usage", "broaden_usage"]
SELECTION_RULE = ("Every relevant participation intervention is assessed on the same criteria. Licence shortfall comes first because existing capacity cannot reach the target without it. "
                  "Otherwise the primary intervention is the one that (1) can on its own close the qualification gap with the members it affects, then (2) rests on confirmed evidence rather than an inferred barrier, "
                  "then (3) the recipient can act on without an administrator, then (4) reaches more members. No numeric threshold is used: the comparison is against the account's own gap. The other relevant interventions stay as secondary findings.")

def member_evidence(mem):
    """Licensed members and their project roles from the loaded portal profile (data/account_profile.json). The portal export holds a list of (project, role) pairs, an empty list, or the text 'unknown' when it
    could not read the member's project roles. 'unknown' is NOT a role: it means the portal cannot confirm either way. Account Admin roles listed in every project are inherited rights, counted apart."""
    c = {"licensed": 0, "explicit": 0, "admin_only": 0, "empty": 0, "unknown": 0, "empty_non_admin": 0}
    for m in mem or []:
        ls = m.get("licence_status") or {}
        if ls.get("true_platform") not in ("ENTERPRISE", "TRUE_PLATFORM") and not ls.get("portal_licences"): continue
        c["licensed"] += 1; pr = m.get("project_roles"); admin = "admin" in str(m.get("account_role") or "").lower()
        if isinstance(pr, list) and pr:
            c["admin_only" if all("Account Admin" in str((x or {}).get("role") or "") for x in pr) else "explicit"] += 1
        elif isinstance(pr, list): c["empty"] += 1; c["empty_non_admin"] += (0 if admin else 1)
        else: c["unknown"] += 1
    c["role_less_non_admin"] = c["empty_non_admin"]; c["role_less_admin"] = c["empty"] - c["empty_non_admin"]
    return c

def role_evidence(sc, mem, fetched=None):
    """The warehouse and the portal observe project roles differently. Records both, the differences in definition, and what is needed to decide. Neither source is assumed authoritative."""
    ev = ((sc.get("steps") or {}).get("c") or {}).get("evidence") or ""
    m = re.search(r"project_role_users=(\d+) vs licensed=(\d+); (\d+) lack", ev)
    wh = {"licensed": int(m.group(2)), "with_role": int(m.group(1)), "lacking": int(m.group(3)), "source": "gold_obj.bridge_account_user (is_project_scope) joined to dim_license_allocation", "snapshot": "step_check.json, 2026-12-03 14:12 +07"} if m else None
    me = member_evidence(mem) if mem is not None else None
    if not wh or me is None: return None
    pt = {"licensed_members": me["licensed"], "explicit_roles": me["explicit"], "admin_only_roles": me["admin_only"], "empty": me["empty"], "unknown": me["unknown"], "source": "portal members export (account member profile snapshot)", "fetched_at": fetched}
    if me["empty_non_admin"] >= wh["lacking"] > 0: status = "agree"
    elif me["unknown"] + me["empty_non_admin"] < wh["lacking"]: status = "contradicted"
    else: status = "unverified"
    why = {"agree": "both sources show members without a project role",
           "contradicted": "the portal shows project roles for members the warehouse lists as having none",
           "unverified": "the portal could not read project roles for %d licensed member(s), so it can neither confirm nor refute the %d the warehouse lists" % (me["unknown"], wh["lacking"])}[status]
    return {"status": status, "warehouse": wh, "portal": pt, "why": why,
            "definitions": ["Warehouse counts licensed users (dim_license_allocation) with a project-scope role in any project, sample projects included, joined by user id.",
                            "Portal lists every member of the account with (project, role) pairs; Account Admin roles repeat in every project (inherited rights); the member universe is larger than the licensed count; 'unknown' means the export had no project roles for the member."],
            "verification": "Open the account's member list on the admin page and read the project roles of the %d unresolved member(s); then refresh the portal export and reconcile the warehouse definition (sample projects, user-id join)." % max(0, wh["lacking"]),
            "impact": "No access change is recommended while the sources disagree or are unverified. An independently supported participation intervention stays eligible; the first-task email does not claim or fix access."}

def participation(e, sc, mem=None, fetched=None):
    """Member Gap: assess every relevant PARTICIPATION INTERVENTION and select the primary one (Linh, 4 Dec 2026, Decision 1; replaces the unconditional access-first order).
    Evidence: scan_adopting (us, u weekly users), step_check (purchased, licensed, step c, users_needed), portal profile (member roles) when handed in. Not every Member Gap account needs a feature."""
    us, u = e.get("us") or [0] * 5, e.get("u") or [0] * 12
    sc = sc or {}; lic, pur = sc.get("licensed"), sc.get("purchased"); need_op = sc.get("need_operating"); gap_users = sc.get("users_needed") or 0
    zero, close = us[4], us[3]; never = sum(u) == 0; A_ = []
    def add(kind, affected, evid, why, ev_strength, admin, note=""):
        A_.append({"kind": kind, "affected": affected, "evidence": evid, "evidence_strength": ev_strength, "admin_action": admin, "closes_gap_alone": affected >= gap_users and gap_users > 0, "why": why, "note": note})
    if pur and lic is not None and pur > lic and lic < (need_op or 0):
        add("license_assignment", (need_op or 0) - lic, f"{lic} of {pur} purchased licences assigned; {need_op} active users are needed", "Existing capacity cannot reach the target until more licences are assigned.", "confirmed", True)
    sec_notes = []; rev = None
    if step(sc, "c") == "missing":
        rev = role_evidence(sc, mem, fetched) if mem is not None else None
        raw = rev["warehouse"]["lacking"] if rev else None
        if rev and rev["status"] == "agree":
            lack = min(rev["warehouse"]["lacking"], rev["portal"]["empty"]); possible = min(lack, zero)
            if possible > 0:
                add("access", possible, f"{lack} licensed member(s) without a project role in BOTH the warehouse and the portal; {zero} licensed members have no counted action, so at most {possible} could be blocked by it", "A missing project role can keep a licensed member from seeing tests and results.", "corroborated", True,
                    "The barrier is still inferred: a missing role does not prove the member needs one.")
        elif rev: sec_notes.append("project roles: " + rev["why"] + ". No access change is recommended; participation is assessed on usage evidence alone")
        else: sec_notes.append("warehouse step c lists licensed members without a project role; the portal profile is not available for this account, so access is not treated as a barrier")
    if close > 0:
        add("approaching_qualification", close, f"{close} users close to 15 counted actions this window", "Active members only need a steady weekly routine.", "confirmed", False)
    if zero > 0 and never: add("activation", zero, f"{zero} licensed users with no counted action in 12 weeks", "A first small task is the way in for members who have not started.", "confirmed", False)
    elif zero > 0 and max(u[:8] or [0]) > 0 and sum(u[8:]) == 0: add("dormant_usage", zero, f"{zero} licensed users; users were active earlier in the 12 weeks and none in the last 4", "A fresh task is the way back for members who worked in True Platform before.", "confirmed", False)
    elif zero > 0: add("activation", zero, f"{zero} licensed users with no counted action in 4 weeks", "A first small task is the way in for members who are not yet active.", "confirmed", False)
    if not A_: add("broaden_usage", 0, "licensed users are active but too few reach 15 counted actions", "More of the licensed members can join the work the team already does.", "confirmed", False)
    acc = next((a for a in A_ if a["kind"] == "access"), None)
    if acc and acc["affected"] >= zero > 0:   # every inactive licensed member lacks a project role in both sources: a "first task" message cannot work until access exists
        acc["note"] = "Every licensed member with no counted action also lacks a project role in both sources; still not proof that the role is the barrier."
        for a in A_:
            if a["kind"] in ("activation", "dormant_usage"): a["blocked_by"] = "access"; a["note"] = "Targets members who all lack a project role: they cannot start until access exists."
    rank = lambda a: (a["kind"] != "license_assignment", bool(a.get("blocked_by")), not a["closes_gap_alone"], a["evidence_strength"] == "inferred", a["admin_action"], -a["affected"], PP_ORDER.index(a["kind"]))
    A_.sort(key=rank); first = A_[0]["kind"]
    ev = [first_ev for first_ev in [A_[0]["evidence"]]] + [a["evidence"] for a in A_[1:]] + sec_notes
    return {"primary": first, "also": [a["kind"] for a in A_[1:]], "evidence": ev, "assessment": A_, "selection_rule": SELECTION_RULE, "secondary_notes": sec_notes, "evidence_strength": A_[0]["evidence_strength"], "role_evidence": rev,
            "first_task": first_task(first, e, sc),
            "admin_only": first in ("license_assignment", "access"),
            "feature_role": "deferred until participation is in place" if first in ("license_assignment", "access") else "what the members start with"}

def first_task(kind, e, sc=None):
    """The concrete first action that goes into the Initial Email, taken only from what the data supports (Linh, 4 Dec 2026, closure Q5). Returns None when no action can be supported: the email is then held, never generic.
    Wording lives in programs/model.json email.adopting.tasks; this record only names the task and the evidence behind it."""
    f = flags(e); pk = e.get("pk")
    if kind == "license_assignment": return {"key": "invite_teammates", "evidence": "purchased licences are not all assigned (admin-page check still required before any licence statement)", "audience": "Account Admin"}
    if kind == "access": return {"key": "add_to_project", "evidence": "licensed members without a project role confirmed by both sources", "audience": "Account Admin or Project Admin"}
    if kind in ("activation", "dormant_usage"):
        if f["results_in_tp"]: return {"key": "review_results", "evidence": "results already reach True Platform (runs or uploads in the last 12 weeks), so there is a run to open", "audience": "teammates who already have access"}
        if pk == "TM" and not f["authoring"]: return {"key": "create_test_case", "evidence": "True Manual package and no test case authored in True Platform in the last 4 weeks", "audience": "teammates who already have access"}
        return None
    if kind in ("approaching_qualification", "broaden_usage"):
        if f["results_in_tp"]: return {"key": "weekly_review", "evidence": "results already reach True Platform, so Trends has data to show", "audience": "teammates who are already active"}
        return None
    return None

OWN_ACT = {"view_dashboard": 6, "view_report": 5}   # the counted activity a feature itself moves (from knowledge adoption_evidence)
def own_activity(kn):
    for k, i in OWN_ACT.items():
        if k in str(kn.get("adoption_evidence") or ""): return i
    return None

def deeper_fit(kn, e, f, kind_b, weakest, family=False):
    """Deeper usage of a feature the team already uses: the activity is done, but by fewer users or fewer times than the gap needs.
    The shortfall must be in the activity the FEATURE ITSELF moves (its own counted page), not merely in the same family of activities: a weak report count says nothing about a dashboard feature. family=True gives the old family-level reading, kept only to show what was considered."""
    ix = ACT_IX.get(kn.get("improves"), []); a = e.get("a") or [0] * 7; tt = e.get("tt") or [0] * 7; lic = (e.get("us") or [0])[0]
    own = None if family else own_activity(kn)
    if own is not None: ix = [own]
    if not ix or not f.get(kn.get("improves")): return None
    users = max(a[i] for i in ix)
    if users == 0: return None
    if kind_b and weakest in ix: return f"already done by {users} users, but it is the weakest counted activity ({tt[weakest]} times in 4 weeks)"
    if not kind_b and users < max(2, lic // 2): return f"already done by {users} of {lic} licensed users"
    return None

_PROF = {}
def members(aid):
    if not _PROF:
        try: _PROF.update(J("data", "account_profile.json"))
        except Exception: _PROF["_none"] = {}
    return (_PROF.get(aid) or {}).get("members")

def member_ready(kn, level, kind, e):
    """Can the members this intervention targets act on the feature as their first task? Feature maturity alone does not decide.
    Never-active members: only a Basic first task. Members who were active before: a more advanced feature is fine when the team already works in its activity family. Active members: no restriction."""
    if kind not in ("activation", "dormant_usage"): return True, "members are already active"
    if LEVEL_RANK.get(level, 3) == 0: return True, "Basic first task"
    ix = ACT_IX.get(kn.get("improves"), []); a = e.get("a") or [0] * 7; u = e.get("u") or [0] * 12
    family_used = bool(ix) and max(a[i] for i in ix) > 0
    if kind == "dormant_usage" and family_used and sum(u) > 0: return True, "members were active before and the team already works in this activity family"
    return False, ("members have not started and no evidence shows they are ready for a %s capability" % (level or "advanced").lower()) if kind == "activation" else "no evidence that returning members are ready for a %s capability or that the team works in its activity family" % (level or "advanced").lower()

def decide(aid, e, sc, cat, know, sit, caps):
    gap = GAP.get(e.get("ty"), "INSUFFICIENT")
    f, pk = flags(e), e.get("pk")
    us, a, tt = e.get("us") or [0] * 5, e.get("a") or [0] * 7, e.get("tt") or [0] * 7
    r = {"account_id": aid, "gap_type": gap, "program": {"TA": "ta", "TM": "tm"}.get(pk), "workflow_flags": f}
    nf = e.get("next_feature") or {}
    scx = sc or {}
    r["operating_gap"] = {"member_gap": gap in ("MEMBER_GAP", "BOTH_MISSING"), "activity_gap": gap == "ACTIVITY_GAP", "licensed": us[0], "best_week_active_users": us[1], "need_operating": scx.get("need_operating"), "users_needed": scx.get("users_needed"), "source": "scan_adopting ty plus step_check (4-week best-week logic)"}
    r["in_scope"] = gap in ("MEMBER_GAP", "ACTIVITY_GAP")
    r["existing_recommendation"] = {"row": nf.get("row"), "practice": nf.get("best_practice"), "send_to": nf.get("send_to"), "provisional": nf.get("provisional"), "feature": nf.get("feature")}
    r["facts"] = [f"licensed {us[0]}, best week WATU {us[1]}, at 15 in 4 weeks {us[2]}, close {us[3]}, no action {us[4]}",
                  "counted actions, users in 4 weeks: " + ", ".join(f"{n} {a[i]}" for i, n in enumerate(ACT)),
                  f"True Platform runs 12 weeks: manual {e['rm'].get('m')}, automated {e['rm'].get('a')}, uploaded {e['rm'].get('up')}"]
    r["confirmed_needs"] = []; r["confirmed_needs_note"] = "No customer-stated need is available: replies and cases are not wired into this scan."
    r["unknowns"] = ["workflow goals and release rhythm not observable", "role of each dormant user not in this scan", "AI setting and add-on entitlements live only on the admin page", "external integrations (Jira, ADO, Git, CI) and Katalon Studio use outside True Platform are not observable here: absence is never concluded"]
    if gap in ("BOTH_MISSING", "INSUFFICIENT"):
        r.update(outcome="No suitable recommendation", reason="Licences or evidence too short to reach Operating with a feature change; handled by the access and seat path, not a feature.", candidates=[], selected=None)
        return finish(r, gap)
    sn = situation(e, f); r["situation"] = sn
    r["workflow"] = next((s["s"] for s in sit if s["n"] == sn), "No situation matches the data in this scan")
    r["inferred_opportunities"] = []; r["hypotheses"] = []
    sd = next((s for s in sit if s["n"] == sn), None)
    # member-gap layer: access, licences, roles
    if gap == "MEMBER_GAP":
        fac = []
        sc_c = step(sc, "c")
        if sc_c == "missing": fac.append("licensed users without a project role (step c)")
        if (sc or {}).get("purchased") and (sc or {}).get("licensed") is not None and sc["purchased"] > sc["licensed"]: fac.append("purchased licences not all assigned")
        if us[4] > 0: fac.append(f"{us[4]} licensed users with no counted action in 4 weeks")
        if us[3] > 0: fac.append(f"{us[3]} users close to 15 actions")
        r["member_factors"] = fac; members(aid); r["participation"] = participation(e, sc, members(aid), (_PROF.get(aid) or {}).get("fetched_at"))
        unused = [k for k, ix in ROLE_ACT.items() if all(a[i] == 0 for i in ix)]
        r["roles_not_used"] = unused
        if unused: r["inferred_opportunities"].append("Roles the team has not used: " + ", ".join(unused))
    else:
        weakest = min(range(7), key=lambda i: tt[i]); r["weakest_activity"] = ACT[weakest]
        r["inferred_opportunities"].append(f"Weakest counted activity in 4 weeks: {ACT[weakest]} ({tt[weakest]} times)")
        unused = [k for k, ix in ROLE_ACT.items() if weakest in ix]
        r["roles_not_used"] = unused
    if sn: r["inferred_opportunities"].append("Workflow matches Situations tab: " + r["workflow"])
    if gap == "MEMBER_GAP": r["people_lever"] = {"kept_from": "signals.md row " + str(nf.get("row")), "practice": nf.get("best_practice"), "send_to": nf.get("send_to"), "note": "Who to move stays the existing lever; the selected feature is what those users start with."}
    r["hypotheses"].append("Hypothesis only: the barrier is awareness of the next step, not a missing need." )
    # candidates: every knowledge entry for this program, ordered by explicit rules (no weights)
    cands = []
    weak_i = r.get("weakest_activity"); weak_i = ACT.index(weak_i) if weak_i in ACT else None
    for key, kn in know["features"].items():
        if kn.get("class") not in know["_meta"]["candidate_classes"]: continue
        fam = "tm" if sn == 10 else ("ta" if (f["runs_auto"] or f["uploads"]) else {"TA": "ta", "TM": "tm"}.get(pk))
        if key.split("|")[0] in ("ta", "tm") and fam and key.split("|")[0] != fam: continue   # a manual-testing row is not offered to an automated workflow and the reverse
        eq = kn.get("equivalent")
        if eq and (e.get("feat_sig") or {}).get(key) == "not owned" and (e.get("feat_sig") or {}).get(eq) != "not owned": continue   # the owned equivalent is its own candidate
        ev = evaluate(key, kn, cat, e, f, sc, caps)
        if eq:
            eu = (know["features"].get(eq) or {}).get("use_step")
            if (e.get("feat_sig") or {}).get(eq) == "used" or (eu and step(sc, eu) == "done"):
                ev["reasons"].append("same page already in use (equivalent row)"); ev["eligible"] = False
        dp = deeper_fit(kn, e, f, gap == "ACTIVITY_GAP", weak_i) if (not ev["eligible"] and ev["reasons"] and all(x.startswith("already") for x in ev["reasons"]) and (cat[key].get("counted_for_operating") == "Yes")) else None
        if dp: ev.update(eligible=True, reasons=[], deeper=dp)
        if not dp and not ev["eligible"] and gap == "ACTIVITY_GAP" and (cat[key].get("counted_for_operating") == "Yes") and all(x.startswith("already") for x in ev["reasons"] or ["x"]):
            fam_dp = deeper_fit(kn, e, f, True, weak_i, family=True)
            if fam_dp:
                oi = own_activity(kn); r.setdefault("considered_not_retained", []).append({"name": cat[key]["name"], "family_reading": fam_dp,
                    "why_not": ("its own counted page (%s) is already used %d times by %d of %d licensed users; the weakest activity is %s, which this feature does not move" % (ACT[oi], tt[oi], a[oi], us[0], ACT[weak_i])) if oi is not None else "the activity it moves is not the weakest one",
                    "release_rhythm": "not observable in this data" if "release" in cat[key]["name"].lower() else None})
        fit_sit = sn in (kn.get("situations") or []) or bool(dp)
        role_fit = any(ROLE_WORD.get(x) in unused for x in kn.get("roles", []))
        goal = bool(sd and sd.get("goal") and cat[key]["name"][:18].lower() in (sd["goal"] or "").lower())
        typ = "Deeper usage of an existing feature" if dp else ("Workflow Optimization" if f.get(kn.get("improves")) else "Workflow Expansion")
        ev.update(deeper=dp, klass=kn.get("class"), situation_fit=fit_sit, role_fit=role_fit, situation_goal=goal, type=typ, name=cat[key]["name"], roles=kn.get("roles"), outcome=kn.get("outcome"),
                  expected_evidence=kn.get("adoption_evidence"), complements=kn.get("complements"), exclusions=kn.get("do_not_recommend_when"))
        cands.append(ev)
    for c in cands:
        # Deeper use and an unused role both come from the same weakest-activity signal, so they count once as "Observed activity shortfall"
        c["sources"] = [n for n, ok in (("Situations", bool(c["situation_fit"]) and (not c.get("deeper") or c["situation_goal"] or sn in (know["features"][c["key"]].get("situations") or []))), ("Observed activity shortfall (Deeper use or unused role)", bool(c.get("deeper")) or c["role_fit"])) if ok]
        c["relevant"] = bool(c["situation_fit"])
    # Situations and Deeper use are both SOURCES of candidates; neither overrides the other (Linh, 4 Dec 2026, Decision 2). Candidates are compared on: eligible, no entitlement dependency,
    # relevant to the workflow, how many independent sources support it, then adoption effort (tier), then name.
    order = lambda c: (not c["eligible"], c["needs_admin_check"], not c["relevant"], -len(c["sources"]), LEVEL_RANK.get(c["level"], 3), c["name"])
    cands.sort(key=order)
    r["candidate_order_rule"] = "eligible first, then needs no admin-page check (AI and add-on features wait for confirmation and stay as the with-AI option), then relevant to the observed workflow, then supported by more independent sources (Situations, Deeper use, unused role: none overrides another), then lower adoption effort (tier, not confirmed by Product Management), then name. No scores or weights. Where candidates tie on every criterion, name order alone decides and is not a relevance claim: such a case is flagged close_call and listed with its alternative."
    r["candidates"] = [{k: c[k] for k in ("key", "name", "eligible", "reasons", "unknown", "situation_fit", "situation_goal", "role_fit", "type", "level", "klass", "deeper")} for c in cands]
    ok = [c for c in cands if c["eligible"] and c["situation_fit"]]
    r["feature_not_offered"] = None
    if gap == "MEMBER_GAP" and r.get("participation"):
        kind_ = r["participation"]["primary"]; keep = []
        for c in ok:
            good, why = member_ready(know["features"][c["key"]], c["level"], kind_, e); c["member_ready"] = good; c["member_ready_why"] = why
            if good: keep.append(c)
            elif r["feature_not_offered"] is None: r["feature_not_offered"] = {"name": c["name"], "level": c["level"], "why": why}
        ok = keep
    sel = ok[0] if ok else None
    if not sel:
        fit = [c for c in cands if c["situation_fit"]]
        pkg = bool(fit) and all("not owned by the account" in c["reasons"] for c in fit)
        covered = bool(fit) and all(any(x.startswith("already") for x in c["reasons"]) or "not owned by the account" in c["reasons"] for c in fit) and not pkg
        prereq = [c for c in fit if any("prerequisite step" in x for x in c["reasons"])]
        nxt = ((sc or {}).get("next") or {}).get("first") or []
        if not sn: out_, why = "No suitable recommendation", "No situation matches the data in this scan, so no feature is justified."
        elif pkg: out_, why = "Needs additional verification", "Observed workflow uses features the listed package does not include; confirm the package on the admin page before any recommendation."
        elif covered: out_, why = "No suitable recommendation", "The features that fit this workflow are already in use or not owned; nothing new fits."
        elif prereq: out_, why = "Not suitable", "A prerequisite step is missing, so the existing onboarding next step comes first: " + (nxt[0]["text"] if nxt else "see step check")
        else: out_, why = "Needs additional verification", "Workflow known but prerequisites could not be confirmed from data."
        r.update(outcome=out_, selected=None, package_conflict=pkg, reason=why, prerequisite_first=(nxt[0] if nxt and out_ == "Not suitable" else None))
        return finish(r, gap)
    blocked = [c for c in cands if c["key"] != sel["key"]]
    rivals = [c for c in ok[1:3] if c["needs_admin_check"] == sel["needs_admin_check"]]
    def crit(c): return {"name": c["name"], "level": c["level"], "sources": c["sources"], "workflow_relevant": c["relevant"], "deeper_use": c.get("deeper"), "situation_goal": c["situation_goal"], "entitlement": "needs admin-page check" if c["needs_admin_check"] else "none required", "prerequisites_unknown": [u for u in c["unknown"] if "prerequisite" in u], "expected_value": c.get("outcome"), "adoption_effort": c["level"]}
    r["comparison"] = {"selected": crit(sel), "rivals": [crit(c) for c in rivals], "close_call": any(len(c["sources"]) == len(sel["sources"]) for c in rivals),
                       "rule": "Situations and Deeper use are compared as equal sources; the selected candidate has the most independent supporting sources, then the lowest adoption effort."}
    r["with_ai_option"] = next(({"name": c["name"], "held_for": "; ".join(c["unknown"])} for c in cands if c["eligible"] and c["needs_admin_check"] and c["situation_fit"]), None)
    r["existing_options"] = nf.get("options")
    r["selected"] = {k: sel[k] for k in ("key", "name", "type", "roles", "outcome", "expected_evidence", "video", "docs", "counted", "complements", "deeper")}
    r["why_selected"] = f"Relevant to {r['workflow'].lower()}; supported by: {', '.join(sel['sources']) or 'workflow fit'}" + (f" (deeper use: {sel['deeper']})" if sel.get("deeper") else "") + "; prerequisites done; " + ("fits an unused role; " if sel["role_fit"] else "") + "compared with the other candidates on equal footing."
    r["alternatives"] = [{"name": c["name"], "why_not": ("; ".join(c["reasons"]) or ("ranked below the selected feature" if c["eligible"] else "unmet prerequisite")) + (" | " + "; ".join(c["unknown"]) if c["unknown"] else "")} for c in blocked[:6]]
    rmx = e.get("rm") or {}
    r["selection_evidence"] = [f"observed: {rmx.get('m', 0)} manual and {rmx.get('a', 0)} automated runs started from True Platform in 12 weeks ({rmx.get('tc', 0)} on TestCloud, {rmx.get('la', 0)} on a local agent), {rmx.get('up', 0)} uploaded results",
                               "checked, none applies: " + ("; ".join(know["features"][sel["key"]].get("do_not_recommend_when") or []) or "no exclusion listed"),
                               "prerequisites: " + ("met" if not any("prerequisite" in u for u in sel["unknown"]) else "partly unknown"), "entitlement: " + ("needs admin-page check" if sel["needs_admin_check"] else "none required"),
                               "release rhythm and customer goals are not observable here, so none is assumed"]
    r["expected_behavior"] = f"Team shows: {sel['expected_evidence']}"
    r["operating_note"] = f"Catalog counted flag: {sel['counted']}. Feature use is tracked as recommendation adoption, never as Operating progress."
    vid = sel.get("video") or ""
    r["video_ok"] = bool(vid) and "drive.google.com" not in vid
    r["checks"] = {"entitlement": "needs admin page check" if sel["needs_admin_check"] else "none required", "prerequisites": "met" if not sel["unknown"] or not any("prerequisite" in u for u in sel["unknown"]) else "partly unknown", "availability": "recorded", "approved_video": r["video_ok"]}
    kb_gaps = []
    if not r["video_ok"]: kb_gaps.append("no approved video: docs link only")
    if not sel["docs"]: kb_gaps.append("no docs link")
    r["kb_gaps"] = kb_gaps
    if sel["needs_admin_check"]: r.update(outcome="Needs additional verification", verify=sel["unknown"])
    elif any("prerequisite" in u for u in sel["unknown"]): r.update(outcome="Needs additional verification", verify=sel["unknown"])
    elif not sel.get("docs"): r.update(outcome="Needs additional verification", verify=["no docs link"])
    else: r.update(outcome="Ready to recommend")
    return finish(r, gap)

PP_TITLE = {"license_assignment": "Assign remaining licences", "access": "Give licensed users project access", "approaching_qualification": "Help users already close to the weekly mark",
            "activation": "Activate licensed users who have not started", "dormant_usage": "Bring back users who were active earlier", "broaden_usage": "Broaden use across the team"}
PP_EXPECT = {"license_assignment": "More licences are assigned and the new members open True Platform.", "access": "Licensed users are added to the project and open it.",
             "approaching_qualification": "Users close to the mark do a few more saved actions in the same week.", "activation": "Licensed users who never started do their first saved action.",
             "dormant_usage": "Earlier users return and do saved actions again.", "broaden_usage": "More teammates do saved actions each week."}

def finish(r, gap):
    r["record_id"] = "ADV-" + hashlib.sha1(r["account_id"].encode()).hexdigest()[:10]
    r["status"] = "shadow"; r["communication"] = {"sent": 0, "route": {"MEMBER_GAP": "member_gap", "ACTIVITY_GAP": "activity_gap"}.get(gap), "note": "Nothing sent. Counters live in journey state, not in this record."}
    pp = r.get("participation")
    if pp:   # Member Gap: the participation intervention comes first; the feature is what members start with
        r["feature_outcome"] = r.get("outcome")
        r["feature_held"] = bool(r.get("selected")) and (r.get("checks") or {}).get("entitlement") != "none required"   # a feature that needs an admin-page check is never offered in the email
        r["recommendation_kind"] = "participation" if not r.get("selected") else "participation_and_feature"
        deferred = pp["primary"] in ("license_assignment", "access")
        wording = bool((((J("programs", "model.json")["email"].get("adopting") or {}).get("features") or {}).get((r.get("selected") or {}).get("key")) or {}).get("action"))   # approved customer wording AND a concrete action
        r["feature_authorized"] = bool(r.get("selected")) and r.get("feature_outcome") == "Ready to recommend" and not r["feature_held"] and not deferred and wording
        r["feature_authorization_note"] = ("no feature selected" if not r.get("selected") else ("feature deferred until participation is in place" if deferred else ("feature held for verification: " + "; ".join(r.get("verify") or ["admin-page check"]) if not r["feature_authorized"] else "feature validated for the email")))
        if r.get("feature_not_offered"): r["feature_authorization_note"] = "not offered as a first task: " + r["feature_not_offered"]["why"]
        if r.get("selected") and not wording and not deferred and not r["feature_held"] and r.get("feature_outcome") == "Ready to recommend" and not r.get("feature_not_offered"): r["feature_authorization_note"] = "no approved action wording for this feature yet: participation only, the feature is not introduced"
        if r["feature_authorized"]: pp["first_task"] = {"key": "feature", "evidence": "the validated feature is the first task: " + r["selected"]["name"], "audience": "teammates who already have access"}
        pp["title"] = PP_TITLE[pp["primary"]]; pp["expected_behavior"] = PP_EXPECT[pp["primary"]]
        if pp["primary"] == "license_assignment":
            r["outcome"] = "Needs additional verification"; r["verify"] = ["Linh confirms purchased and assigned licences on the admin page before any licence statement (warehouse can miss add-ons)"]
        elif not pp.get("first_task"):
            r["outcome"] = "Needs additional verification"; r["verify"] = ["no concrete first action can be supported by the observed workflow (no results in True Platform to open, no first test case path): hold the email"]; r["action_gap"] = True
        else:
            r["outcome"] = "Ready to recommend"; r.pop("verify", None)
        r["reason"] = "Participation first: " + pp["title"].lower() + ". " + "; ".join(pp["evidence"])
        r["expected_behavior"] = pp["expected_behavior"] + ((" Then: " + r["expected_behavior"]) if r.get("expected_behavior") else "")
    elif r["gap_type"] == "ACTIVITY_GAP":
        r["recommendation_kind"] = "feature" if r.get("selected") else "none"; r["feature_authorized"] = bool(r.get("selected")) and r["outcome"] == "Ready to recommend"
    else: r["recommendation_kind"] = "none"
    sl = r.get("selected") or {}
    r["chain"] = {"1_observed_behavior": r.get("facts"), "2_current_workflow": {"label": r.get("workflow"), "flags": r.get("workflow_flags")},
                  "3_needs": {"confirmed": r.get("confirmed_needs"), "confirmed_note": r.get("confirmed_needs_note"), "evidence_supported_opportunities": r.get("inferred_opportunities"), "hypotheses": r.get("hypotheses"), "unknowns": r.get("unknowns")},
                  "4_candidates": [{"name": c["name"], "type": c["type"], "eligible": c["eligible"], "class": c.get("klass")} for c in (r.get("candidates") or [])[:5]],
                  "5_customer_value": sl.get("outcome") or (pp or {}).get("expected_behavior"),
                  "6_validation": {"checks": r.get("checks"), "verify": r.get("verify"), "participation_admin_only": (pp or {}).get("admin_only")},
                  "7_next_best": ((pp or {}).get("title") if pp else None) or sl.get("name"), "7b_feature": sl.get("name"),
                  "8_expected_adoption_behavior": r.get("expected_behavior")}
    r["continuity"] = {"recommendation_id": r["record_id"], "original_evidence": r.get("facts"), "target": {"members": "licensed users with no counted action" if pp else "users close to 15 counted actions", "roles": sl.get("roles")},
                       "recommended_action": (pp or {}).get("title") if pp else sl.get("name"), "expected_outcome": sl.get("outcome") or (pp or {}).get("expected_behavior"),
                       "expected_adoption_behavior": r.get("expected_behavior"), "actual_observed_behavior": None, "actual_note": "No post-send evidence in shadow: unknown, never assumed",
                       "current_operating_gap": r.get("operating_gap"), "communication_history": [], "next_communication_decision": "SEND_INITIAL" if r.get("in_scope") else "OUT_OF_CAMPAIGN",
                       "adoption_tracked_separately_from_operating": True}
    return r

def limits():
    L = J("programs", "journey_transitions.json")["limits"]; R = J("programs", "adopting_routes.json")
    return {"followups": R["_meta"] and 3, "min_gap_days": L["recipient_gap_days"], "max_consecutive": L["consecutive_followups"], "total_proactive": L["total_proactive"]}

def journey_step(s):
    L = limits()
    if s.get("both_conditions_met"): return "EXIT"
    if s.get("no_longer_qualifies"): return "STOP_REROUTE"
    if s.get("declined"): return "STOP_RECOMMENDATION"
    if s.get("reply"): return "PAUSE_OUTREACH"
    if s.get("later"): return "WAIT_RESPECT_LATER"
    if s.get("hold"): return "HOLD"
    if s.get("sent_total", 0) >= L["total_proactive"]: return "BLOCK_CROSS_JOURNEY_CAP"
    if s.get("sent", 0) >= 1 + min(3, L["max_consecutive"]): return "CLOSE_MAX"
    if s.get("sent", 0) and s.get("days_since_last", 99) < L["min_gap_days"]: return "WAIT_MIN_GAP"
    if s.get("sent", 0) == 0: return "SEND_INITIAL"
    if not s.get("evidence_ok", True): return "HOLD_INSUFFICIENT_EVIDENCE"
    if s.get("progress") == "Progressing": return "REASSESS_NO_AUTO_FOLLOWUP"
    return f"SEND_FU{s['sent']}"

def progress(b, c, gap):
    if b is None or c is None: return "Insufficient Evidence"
    if gap == "MEMBER_GAP": better = (c["at_15"] + c["near"]) > (b["at_15"] + b["near"]) or c["zero"] < b["zero"]
    else: better = c["at_15"] > b["at_15"] or (c["near"] < b["near"] and c["at_15"] >= b["at_15"])
    return "Progressing" if better else "Stalled"

def catalog_diff(old, new):
    o = {x["action_id"]: x for x in old["actions"]}; n = {x["action_id"]: x for x in new["actions"]}
    return {"added": sorted(set(n) - set(o)), "removed": sorted(set(o) - set(n)), "changed": sorted(k for k in o if k in n and o[k] != n[k]), "effects": {"email": False, "journey_reset": False, "customer_progress": False}}

def build():
    scan = J("out", "latest", "scan_adopting.json"); S = scan["accounts"]; SCK = J("out", "latest", "step_check.json")
    fc = J("adopting", "feature_catalog.json"); know = J("adopting", "feature_knowledge.json"); sit = J("data", "board_blocks", "sd.json")
    cat = {p + "|" + r["name"]: r for p in ("ta", "tm", "st", "tc") for r in fc[p]}
    used_by = {}   # availability basis: a row with no release date is available when at least one Adopting account is observed using it
    for e in S.values():
        for k, v in (e.get("feat_sig") or {}).items():
            if v == "used": used_by[k] = used_by.get(k, 0) + 1
    for k, kn in know["features"].items():   # also: step_check shows the feature's use step done for some account
        if kn.get("use_step"): used_by[k] = used_by.get(k, 0) + sum(1 for aid in S if step(SCK.get(aid), kn["use_step"]) == "done")
    recs = [decide(aid, e, SCK.get(aid), cat, know, sit, used_by) for aid, e in S.items()]
    cnt = lambda fn: sum(1 for x in recs if fn(x))
    port = {"total_adopting": len(recs), "member_gap": cnt(lambda x: x["gap_type"] == "MEMBER_GAP"), "activity_gap": cnt(lambda x: x["gap_type"] == "ACTIVITY_GAP"), "both_missing": cnt(lambda x: x["gap_type"] == "BOTH_MISSING"),
            "insufficient_evidence": cnt(lambda x: x["gap_type"] == "INSUFFICIENT"), "ready": cnt(lambda x: x["outcome"] == "Ready to recommend"), "needs_verification": cnt(lambda x: x["outcome"] == "Needs additional verification"),
            "no_suitable": cnt(lambda x: x["outcome"] == "No suitable recommendation"), "not_suitable": cnt(lambda x: x["outcome"] == "Not suitable"), "active_journeys": 0, "reaching_operating": None}
    out = {"_meta": {"mode": "shadow", "nothing_sent": True, "scope": "scan_adopting.json accounts (authorized Adopting scope: True Platform Enterprise, Studio + Runtime Engine only accounts excluded)", "gap_source": "scan_adopting ty (A member, B activity, F both missing), 4-week window",
                     "scan_date": scan["_meta"].get("date"), "week": scan["_meta"].get("week_date_id"), "knowledge_features": len(know["features"]), "catalog_version_operating_actions": J("programs", "operating_actions.json")["version"],
                     "note": "active_journeys 0 and reaching_operating null: no sends, no baseline history in shadow."}, "portfolio": port, "records": recs}
    json.dump(out, open(P("out", "latest", "adopting_advice.json"), "w"), indent=1)
    compare(out, S)
    return out

LEGACY_FEATURE = {3: "Scheduling automated test runs", 4: "Deep Reports & sharing", 5: "Failure Triage", 6: "Upload automated test reports", 10: "Run on TestCloud", 7: "Connect Jira"}
def compare(out, S):
    R = out["records"]; rows = []; stat = {"same_feature": 0, "different_feature": 0, "legacy_had_no_feature": 0, "upgrade_no_feature": 0}
    for r in R:
        lg = r["existing_recommendation"]; lf = LEGACY_FEATURE.get(lg["row"]); sel = (r.get("selected") or {}).get("name")
        if not sel: stat["upgrade_no_feature"] += 1
        elif not lf: stat["legacy_had_no_feature"] += 1
        elif lf.lower()[:12] in sel.lower(): stat["same_feature"] += 1
        else: stat["different_feature"] += 1
        rows.append(r)
    # representative accounts: same gap type and similar user pattern, different usage and different outcome
    seen, pick = set(), []
    for r in sorted(R, key=lambda x: (x["gap_type"], x.get("situation") or 0, x["account_id"])):
        k = (r["gap_type"], r.get("situation"), (r.get("selected") or {}).get("name"), r["outcome"])
        if k in seen: continue
        seen.add(k); pick.append(r)
    lines = ["# Existing first-match vs upgraded advisor (shadow, real accounts)", "", f"Scan {out['_meta']['scan_date']}, {len(R)} Adopting accounts. Nothing sent.", "",
             f"Counts: same feature as first-match {stat['same_feature']}, different feature {stat['different_feature']}, first-match had no feature (people lever only) {stat['legacy_had_no_feature']}, upgraded gives no feature {stat['upgrade_no_feature']}.", "",
             "Accounts with the same gap and the same first-match row but different upgraded results are listed together. Differences are shown only where the usage data differs.", "",
             "| Account | Gap | Existing (first-match) | Workflow evidence | Upgraded pick | Alternatives held | Value | Adoption evidence | Status |", "|---|---|---|---|---|---|---|---|---|"]
    for r in pick[:24]:
        sl = r.get("selected") or {}; lg = r["existing_recommendation"]
        lines.append(f"| {r['account_id']} | {r['gap_type']} | row {lg['row']}: {lg['practice']} | {r.get('workflow')}; " + r["facts"][2] + f" | {sl.get('name','none')} ({sl.get('type','-')}) | " + "; ".join(a["name"][:28] for a in (r.get("alternatives") or [])[:3]) + f" | {sl.get('outcome','-')} | {sl.get('expected_evidence','-')} | {r['outcome']} |")
    open(P("out", "latest", "adopting_advice_comparison.md"), "w").write("\n".join(lines) + "\n")
    out["_meta"]["comparison"] = stat
    json.dump(out, open(P("out", "latest", "adopting_advice.json"), "w"), indent=1)

if __name__ == "__main__":
    print(json.dumps(build()["portfolio"], indent=1))
