#!/usr/bin/env python3
"""Entitlement verification per proposed action (Linh, 4 Dec 2026). Replaces the blanket 'unverified' for Onboarding with a computed state per recommended step.
For each step: product or capability, class (core purchased, Studio or Runtime Engine, add-on, AI capability, integration or admin action), purchased SKU, account-level evidence, user-level permission, remaining check.
Rules: nothing is assumed from historical usage. The warehouse can miss add-ons, so 'not found' is never 'not owned'. AI is an organisation setting on the admin page and is never a requirement of a step: it is the optional with-AI variant.
The guard is not weakened: 'verified' still needs a send-time admin-page check (the guard marks it pending revalidation), and any step whose evidence is missing makes the state 'unverified'."""
import csv, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import journey_engine as je
R = je.R
MODEL = json.load(open(os.path.join(R, "programs", "model.json")))
ACC = json.load(open(os.path.join(R, "data", "accounts.json")))
ADMIN = {}
_p = os.path.join(R, "data", "members", "members.csv")
if os.path.exists(_p):
    for r in csv.DictReader(open(_p, encoding="utf-8")):
        if str(r.get("is_admin")) in ("1", "True", "true"): ADMIN.setdefault(r["account_id"], set()).add(r["email"].strip().lower())
CORE_PROGRAMS = {"true_automation": "True Automation (Studio Enterprise, True Platform)", "true_manual": "True Manual (True Platform only)", "studio_kre": "Studio with Runtime Engine"}
def _owned(acc, key):
    o = (acc.get("owns") or {}).get(key) or {}
    return o.get("owned") if isinstance(o, dict) else None
def _tc_owned(acc):
    o = (acc.get("owns") or {}).get("testcloud") or {}
    return o.get("owned") if isinstance(o, dict) else None
def step_row(aid, acc, prog, key, step, recipients_lower):
    prod = step.get("product") or ""; own = step.get("requires_ownership"); who = step.get("who") or ""
    sku = acc.get("sku"); active = acc.get("has_active_subscription"); tp = acc.get("true_platform_license_type")
    row = {"step": key, "action": step.get("do") or step.get("first"), "product": prod, "purchased_sku": sku}
    if own:
        o = _tc_owned(acc) if own == "testcloud" else _owned(acc, own)
        row.update({"class": "add-on", "account_level": "owned" if o is True else ("not found in the warehouse, which can miss add-ons" if o is False else "unknown"), "evidence": "dim_license_source (is_live, is_root) for %s" % own,
                    "state": "verified" if o is True else "unverified", "remaining": None if o is True else "Admin page, Account > License Management: confirm the exact %s line before suggesting it" % own})
    elif "Studio" in prod or "Runtime Engine" in prod:
        o = _owned(acc, "studio"); inc = prog == "true_automation" and "True Automation" in (sku or "")
        ok = o is True or inc
        row.update({"class": "core (Studio)", "account_level": "owned" if o is True else ("included in True Automation" if inc else ("not owned" if o is False else "unknown")), "evidence": "dim_license_source studio; True Automation includes Katalon Studio Enterprise",
                    "state": "verified" if ok else "unverified", "remaining": None if ok else "Admin page: confirm a Katalon Studio Enterprise licence line"})
        if "Runtime Engine" in prod:
            r_ = _owned(acc, "runtime_engine"); row["account_level"] += "; Runtime Engine " + ("owned" if r_ is True else ("not found" if r_ is False else "unknown")); row["state"] = "verified" if (ok and r_ is True) else "unverified"
            row["remaining"] = None if row["state"] == "verified" else "Admin page: confirm the Runtime Engine line"
    elif "Jira" in prod:
        row.update({"class": "integration (admin-controlled)", "account_level": "True Platform purchased; the Jira connection is an organisation setting", "evidence": "dim_testops_project (Jira linked)", "state": "unverified", "remaining": "Confirm the Jira connection and that the To recipient is an Account Admin"})
    else:
        ok = bool(active) and tp == "ENTERPRISE" and ("True" in (sku or ""))
        row.update({"class": "core (True Platform)", "account_level": "purchased" if ok else "not shown", "evidence": "SFDC subscription %s; True Platform licence type %s; active subscription %s" % (sku, tp, active), "state": "verified" if ok else "unverified",
                    "remaining": None if ok else "Confirm the True Platform subscription on the admin page"})
    admin_only = who.startswith("Account Admin") or "Account Admin" in who.split(":")[0]
    if admin_only:
        adm = ADMIN.get(aid) or set(); to_admin = sorted(a for a in adm if a in recipients_lower)
        row["user_level"] = "needs an Account Admin: %d known, %d of them in the recipient plan" % (len(adm), len(to_admin))
        if not to_admin:
            row["state"] = "unverified"; row["remaining"] = (row.get("remaining") or "") + ("; " if row.get("remaining") else "") + "Put an Account Admin in To, or ask the To to pass this step to the admin"
    else: row["user_level"] = "any licensed user (role: %s)" % (who.split(":")[0] if ":" in who else "team member")
    if step.get("with_ai"): row["ai_option"] = "optional with-AI variant: organisation AI setting, shown only as 'available when AI is on'; it is never required"
    return row
def onboarding_matrix(aid, step_keys, plan):
    acc = ACC.get(aid) or {}; prog = acc.get("program"); steps = MODEL.get(prog) or {}
    rec = {(e.get("email") if isinstance(e, dict) else e).lower() for e in (plan or {}).get("to", []) + (plan or {}).get("cc", []) + (plan or {}).get("bcc", [])} if plan else set()
    rows = [step_row(aid, acc, prog, k, steps[k], rec) for k in step_keys if k in steps]
    return rows
def state_of(rows, label="first email steps"):
    if not rows: return {"state": "unverified", "why": "no recommended step is known for this account"}
    bad = [r for r in rows if r["state"] != "verified"]
    if not bad: return {"state": "verified", "why": "every %s is a purchased capability (%s); user permission is in the recipient plan; the admin page is checked again at send time" % (label, rows[0]["purchased_sku"])}
    return {"state": "unverified", "why": "%d of %d steps need a check: %s" % (len(bad), len(rows), "; ".join("%s: %s" % (r["step"], r["remaining"]) for r in bad)[:300])}
def adopting_matrix(rec):
    """Adopting: the participation lever (get members to their first action) is a core True Platform action. A feature needs the advisor's own check."""
    aid = rec["account_id"]; acc = ACC.get(aid) or {}
    if rec.get("recommendation_kind") == "feature":
        chk = (rec.get("checks") or {}).get("entitlement") or "unknown"
        ok = bool(rec.get("feature_authorized"))
        return [{"step": "feature", "action": (rec.get("selected") or {}).get("name"), "product": "True Platform feature", "class": "core feature" if chk.startswith("none") else "feature needing a check", "purchased_sku": acc.get("sku"), "account_level": "advisor check: " + str(chk),
                 "user_level": "role: " + ", ".join((rec.get("selected") or {}).get("roles") or []), "evidence": "feature catalog and advisor checks", "state": "verified" if ok else "unverified", "remaining": None if ok else "Admin-page check of package, feature and prerequisites"}]
    ok = bool(acc.get("has_active_subscription")) and acc.get("true_platform_license_type") == "ENTERPRISE"
    return [{"step": "participation", "action": rec.get("reason") and "Get licensed users to their first counted action", "product": "Katalon True Platform", "class": "core (True Platform)", "purchased_sku": acc.get("sku"), "account_level": "purchased" if ok else "not shown",
             "user_level": "any licensed user", "evidence": "SFDC subscription and True Platform licence type", "state": "verified" if ok else "unverified", "remaining": None if ok else "Confirm the True Platform subscription"}]
