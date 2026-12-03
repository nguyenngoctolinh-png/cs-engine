#!/usr/bin/env python3
"""Recipient checks (Linh, 3 Dec 2026; definitions/recipients.md). Read-only, no output of any address.
  1. tests/golden_recipients/*.json run through scripts/recipient_rules.plan_account (synthetic accounts).
  2. data/recipients/recipient_plan_<date>.json (real plan, gitignored): layout, greeting, CC, evidence, exclusion and gate rules for every account.
  3. data/recipients is git-ignored, the counts file holds no '@', the sample has 30 rows.
  4. Email wording: programs/model.json texts never mention renewal, contract or seats.
Exit 1 on any failure. Run from the repo root: python3 onboarding/scripts/check_recipients.py [--date YYYY-MM-DD]"""
import glob, json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import recipient_rules as rr
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(R)
P = lambda *p: os.path.join(R, *p)
D = sys.argv[sys.argv.index("--date") + 1] if "--date" in sys.argv else "2026-12-03"
errs = []
def need(ok, msg):
    if not ok: errs.append(msg)

# 1 golden
n_gold = 0
for f in sorted(glob.glob(P("tests", "golden_recipients", "*.json"))):
    g = json.load(open(f)); n_gold += 1; w = g["id"]
    if g.get("type") == "scope":   # scope rule rows (item 7): stage Not Started or Onboarding only for Re-Onboarding
        for r in g["rows"]: need(rr.in_scope(r["group"], r.get("group_sub"), r["stage"]) == r["in"], "%s: in_scope(%s, %s, %s) != %s" % (w, r["group"], r.get("group_sub"), r["stage"], r["in"]))
        continue
    i = g["input"]; e = g["expect"]
    p = rr.plan_account(i["acct"], i["cands"], i["leaders"], i["am"], i["holds"])
    allm = set(p.get("to", []) + p.get("cc", []) + p.get("bcc", []))
    need(bool(p.get("to")) or p.get("layout") in ("no_recipients",), "%s: To must never be empty on an email" % w)
    for k, v in e.items():
        if k == "bcc_count": need(len(p["bcc"]) == v, "%s: bcc_count %d != %d" % (w, len(p["bcc"]), v))
        elif k == "emails_count": need(len(p.get("emails", [])) == v and all(len(e["to"]) == 1 and not e["cc"] and not e["bcc"] for e in p["emails"]), "%s: one email per newly added person" % w)
        elif k == "to_count": need(len(p["to"]) == v, "%s: to_count %d != %d" % (w, len(p["to"]), v))
        elif k == "leader_email": need((p["leader"] or {}).get("email") == v if v else not p.get("leader"), "%s: leader %s != %s" % (w, (p.get("leader") or {}).get("email"), v))
        elif k == "leader_kind": need((p.get("leader") or {}).get("kind") == v, "%s: leader kind != %s" % (w, v))
        elif k == "leader_source": need((p.get("leader") or {}).get("leader_source") == v, "%s: leader_source != %s" % (w, v))
        elif k == "leader_flagged_fallback": need((p.get("leader") or {}).get("flagged_fallback") is v, "%s: leader flagged_fallback != %s" % (w, v))
        elif k == "not_anywhere":
            for x in v: need(x not in allm and x not in json.dumps(p.get("evidence", [])), "%s: %s must not appear" % (w, x))
        elif k == "note_has": need(any(v in x for x in p["notes"]), "%s: note %r missing" % (w, v))
        elif k in ("to", "cc", "bcc"): need(p.get(k) == v, "%s: %s %s != %s" % (w, k, p.get(k), v))
        else: need(p.get(k) == v, "%s: %s %r != %r" % (w, k, p.get(k), v))
need(n_gold >= 23, "golden_recipients: expected at least 21 cases, found %d" % n_gold)
for req in ("members_12", "cto_opted_out_next_leader", "cto_opted_out_only", "active_renewal_thread", "licensed_only_to", "leader_is_only_member_in_to", "seat_two_people_two_emails", "shared_mailbox_never_leader",
            "leader_order_senior_title_first", "leader_order_renewal_owner_second", "leader_order_account_admin_fallback_flagged", "bcc_without_leader_to_onboarding", "ten_limit_ignores_am_and_thanh",
            "ten_limit_counts_the_leader", "leader_domain_is_not_a_reason_for_bcc", "unlicensed_admin_stays_in", "scope_rule_re_onboarding_stage"):
    need(os.path.exists(P("tests", "golden_recipients", req + ".json")), "required golden case missing: " + req)

# 2 real plan
def jl(path, default):
    return json.load(open(path)) if os.path.exists(path) else default
plan_path = P("data", "recipients", "recipient_plan_%s.json" % D)
owners = jl(P("data", "recipients", "sfdc_owners_%s.json" % D), {}).get("owners") or {}
scope = jl(P("data", "recipients", "scope_%s.json" % D), {}).get("accounts") or {}
seat_c = (jl(P("data", "members", "seat_contacts.json"), {}).get("contacts")) or {}
seat_n = {}
for k_ in seat_c: seat_n[k_.split(":")[0]] = seat_n.get(k_.split(":")[0], 0) + 1
n_plan = 0; counts = {"visible": 0, "bcc": 0, "individual": 0, "no_recipients": 0, "not_read": 0}
if not os.path.exists(plan_path): errs.append("recipient plan missing: run scripts/build_recipient_plan.py")
else:
    plan = json.load(open(plan_path))["accounts"]; n_plan = len(plan)
    for i, p in plan.items():
        w = "plan %s" % i
        to, cc, bcc = p.get("to", []), p.get("cc", []), p.get("bcc", [])
        lay = p.get("layout"); counts[lay] = counts.get(lay, 0) + 1
        allm = to + cc + bcc
        need(len(allm) == len(set(allm)), w + ": an address is in more than one of To, CC, BCC")
        need("active_renewal_thread" in p.get("hold_unknown", []) and "active_renewal_thread" not in p.get("hold_reasons", []), w + ": active renewal thread must stay unknown (no source), also for seat accounts")
        need("hold_reasons" in p and "listed_for_am" in p, w + ": hold fields missing (seat accounts record holds too)")
        if p.get("coverage") == "not_read":
            need(lay == "not_read" and not to and not bcc and not cc and p.get("leader") is None, w + ": an unread account must have no recipients, no CC and an unknown leader")
            continue
        if lay == "individual":
            need(bool(p.get("emails")) and len(p["emails"]) == len(to) and all(len(e["to"]) == 1 and not e["cc"] and not e["bcc"] for e in p["emails"]), w + ": one seat email per newly added person, no CC")
            need(len(p["emails"]) == seat_n.get(i, 0), w + ": seat emails %d differ from the %d people in seat_contacts.json" % (len(p["emails"]), seat_n.get(i, 0)))
            for x in p.get("evidence", []): need(x["source"] == "seat_contacts" and bool(x.get("verified")), w + ": seat evidence needs source seat_contacts and a verified date")
        else:
            need(rr.FIXED_CC in cc, w + ": thanh.nguyen CC missing")
            am = (owners.get((scope.get(i) or {}).get("sfdc")) or {}).get("email")
            if am: need(am.lower() in cc, w + ": the AM (SFDC owner) is not in CC")
            need(lay != "no_recipients" or (not to and not bcc), w + ": no_recipients with addresses")
            if lay != "no_recipients": need(bool(to), w + ": an email with an empty To")
            for x in p.get("evidence", []): need(x.get("licensed") is True or x.get("admin") is True, w + ": an addressed member is neither a known licensed member nor an Account Admin/Owner (D1 and item 8)")
            if p.get("leader"): need(not rr.is_shared(p["leader"]["email"]), w + ": a shared mailbox is the leader")
            for e in allm:
                if rr.INTERNAL.search(e): need(e in cc or (lay == "bcc" and to == [rr.ONBOARDING_ADDR] and e == rr.ONBOARDING_ADDR), w + ": a Katalon address outside CC")
            ev = {x["email"] for x in p.get("evidence", [])}
            ld0 = p.get("leader") or {}
            lonly = p.get("member_count") == 0 and bool(to) and to == [ld0.get("email")]   # the leader is the only addressable person
            if lay == "visible":
                cust = [e for e in to + cc if not rr.INTERNAL.search(e)]
                need(len(cust) <= rr.MAX_VISIBLE, w + ": visible layout shows more than 10 customer addresses in To and CC (item 5)")
                need(not bcc, w + ": visible layout with BCC")
                dom = {rr.domain(e) for e in to}
                need(len(dom) <= 1 or lonly, w + ": visible layout with several domains among the To members (the leader's domain never counts)")
                need(set(to) == ev or lonly, w + ": To differs from the evidence list")
                m = len(to); sh = any(x.get("shared") for x in p.get("evidence", []))
                nofirst = any(not x.get("first_known") for x in p.get("evidence", []))
                if sh or m == 0 or m > 4 or lonly or nofirst: need(p["greeting"] == "Hi %s Team" % p["company"], w + ": greeting must be Hi <Company> Team")
                else: need(p["greeting"].startswith("Hi ") and "Team" not in p["greeting"], w + ": 1 to 4 people need a first-name greeting")
                if ld0 and not p.get("renewal_cc_dropped") and not lonly: need(ld0["email"] in cc, w + ": the leader is not in CC")
            elif lay == "bcc":
                need(bool(bcc), w + ": BCC layout without BCC")
                need(set(bcc) == ev, w + ": BCC differs from the evidence list")
                need(p["greeting"] == "Hi %s Team" % p["company"], w + ": BCC layout needs the Team greeting")
                want = [ld0["email"]] if ld0 and not p.get("renewal_cc_dropped") else [rr.ONBOARDING_ADDR]
                need(to == want, w + ": in BCC layout To is the leader, or onboarding@katalon.com with no leader (item 4)")
                dom = {rr.domain(e) for e in bcc}
                cust_n = len(bcc) + (1 if ld0 and not p.get("renewal_cc_dropped") else 0)
                need(cust_n > rr.MAX_VISIBLE or len(dom) > 1, w + ": BCC layout without more than 10 customer addresses or several domains among the members")
        ld = p.get("leader")
        if ld:
            need(ld.get("leader_source") in ("senior_title", "sfdc_renewal_owner", "account_admin_fallback"), w + ": leader_source missing or unknown")
            need(ld.get("flagged_fallback") is (ld.get("leader_source") == "account_admin_fallback"), w + ": the Account Admin fallback must be flagged")
            need(bool(ld.get("evidence_source")) and bool(ld.get("kind")) and bool(ld.get("verified")), w + ": leader evidence needs source, kind and date")
            need(bool(ld.get("title")) or bool(ld.get("contact_role")) or ld.get("leader_source") == "account_admin_fallback", w + ": leader evidence needs title or role")
            if p.get("renewal_cc_dropped"): need(ld["email"] not in allm, w + ": held renewal-owner is still addressed")
        else:
            need(any("no leader" in x or "no addressable" in x for x in p.get("notes", [])) or lay in ("individual", "no_recipients"), w + ": account without leader must be listed (note)")
        for x in p.get("evidence", []):
            for k in ("email", "source", "role", "licensed", "flags", "verified", "send_time_checks"): need(k in x, w + ": evidence field %s missing" % k)
            need(x["source"] in ("portal", "sfdc_contact", "seat_contacts", "warehouse_member"), w + ": unknown source")
            need(x["source"] != "warehouse_member", w + ": warehouse-only member used (2 Dec rule)")
            need("opt_out" in x["send_time_checks"] and "bounce" in x["send_time_checks"], w + ": opt-out and bounce must be send-time checks")
        for x in p.get("flagged_for_linh", []): need(x["email"] not in allm, w + ": flagged address is addressed")
        for x in p.get("excluded", []): need(x["email"] not in allm, w + ": excluded address is addressed (%s)" % x["why"])
        g = p.get("gates") or {}
        need("not_emailed_before" in g and g.get("recipient_evidence_reverified_at_send_time") is False, w + ": gates must say that nothing is verified at send time yet")
    need(sum(counts.values()) == n_plan, "layout counts do not add up to the plan")
    meta = json.load(open(plan_path))["_meta"]
    need("input_freshness" in meta and "scope_reconciliation" in meta and "coverage" in meta, "plan _meta needs input_freshness, scope_reconciliation and coverage")
    # every account of the plan is in the new scope (Re-Onboarding = Not Started or Onboarding; Adopting and unknown are out)
    for i, p in plan.items(): need(rr.in_scope(p["group"], p.get("group_sub"), p.get("stage")), "plan %s: stage %s is out of the Re-Onboarding scope" % (i, p.get("stage")))
    cf = json.load(open(P("out", "latest", "recipient_plan_counts.json")))
    need(cf["emails_total"] == counts.get("visible", 0) + counts.get("bcc", 0) + sum(len(p["emails"]) for p in plan.values() if p["layout"] == "individual"), "counts file emails_total differs from the plan")
    need("renewal-owner CC dropped" in cf["holds"] and "held accounts that still copy a leader" in cf["holds"] and cf["_meta"]["accounts_not_read"] == counts.get("not_read", 0), "counts file must show the renewal CC dropped, held accounts that still copy a leader, and accounts not read")
    need("leader_source" in cf and "scope" in cf and "accounts_leader_domain_differs_visible_layout" in cf, "counts file must show leader_source, scope and the leader-domain list")

# 3 hygiene
ign = subprocess.run(["git", "check-ignore", "-q", P("data", "recipients", "recipient_plan_%s.json" % D)], cwd=ROOT).returncode
need(ign == 0, "data/recipients is not git-ignored")
cp = P("out", "latest", "recipient_plan_counts.json")
if os.path.exists(cp): need("@" not in open(cp).read(), "recipient_plan_counts.json holds an '@' (counts only)")
sp = P("data", "recipients", "recipient_sample_30_%s.json" % D)
if os.path.exists(sp): need(len(json.load(open(sp))["accounts"]) == min(30, n_plan), "sample must hold 30 rows")
else: errs.append("sample of 30 missing")

# 4 wording: the email never mentions renewal, contract, seats
m = json.load(open(P("programs", "model.json")))
BAN = re.compile(r"renew|contract|\bseats?\b", re.I)
texts = []
for pg in ("true_automation", "true_manual", "studio_kre"):
    for k, s in m[pg].items():
        if s.get("plan_only"): continue
        for f in ("do", "first", "who", "clause", "done_text"): texts.append(("%s.%s.%s" % (pg, k, f), str(s.get(f, ""))))
def walk(o, path):
    if isinstance(o, str): texts.append((path, o))
    elif isinstance(o, dict):
        for k, v in o.items(): walk(v, path + "." + k)
    elif isinstance(o, list):
        for j, v in enumerate(o): walk(v, "%s[%d]" % (path, j))
walk(m.get("email"), "email")
for w, t in texts:
    if BAN.search(t): errs.append("wording: %s mentions renewal, contract or seats: %r" % (w, t[:80]))

if errs:
    print("recipients: %d failure(s)" % len(errs))
    for e in errs[:25]: print(" -", e)
    sys.exit(1)
print("recipients: ok (%d golden cases, %d plan accounts: %s, wording clean)" % (n_gold, n_plan, ", ".join("%s %d" % (k, v) for k, v in sorted(counts.items()))))
