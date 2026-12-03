#!/usr/bin/env python3
"""Recipient rules, one pure function (Linh, 3 Dec 2026; onboarding/definitions/recipients.md and her decisions after the first review). No I/O, no sending, no Salesforce, no Gmail.
plan_account(acct, cands, leaders, am, holds, today) -> dict used by build_recipient_plan.py and by the golden cases in tests/golden_recipients/.

Inputs (plain dicts):
  acct     {id, company, group ('Onboarding'|'Re-onboarding'), group_sub}
  cands    [{email, first, source ('sfdc_contact'|'portal'|'seat_contacts'|'warehouse_member'), role, licensed (True|False|None), admin (True|False|None), flags [..], opted_out, bounced, title, verified, newly_added?}]
  leaders  [{email, title, source ('sfdc_contact_title'|'sfdc_contact_role'|'account_admin'), contact_role, verified, opted_out, flags}]
  am       {email} or None (SFDC account owner)
  holds    {open_commercial_case, active_renewal_thread, plan_ends_within_2_weeks} each True, False or None (unknown)
Rules:
  - Always excluded: opted-out (when known), bounced (undeliverable), Katalon-internal addresses (except the fixed CC and the onboarding address), noreply addresses, test accounts, warehouse-only members (2 Dec rule).
  - To/BCC = licensed members PLUS Account Admins/Owners (an unlicensed admin stays in); the rest are listed in not_licensed_or_unknown. Shared mailboxes are recipients (greeting Hi <Company> Team).
    partner_domain, personal_address, external_contractor stay out and are listed for Linh.
  - Leader order (Linh, 3 Dec 2026): 1 senior title (CTO, VP, Head, Director, QA or Engineering Manager), 2 SFDC renewal owner (Contact Role Decision Maker or Economic Buyer), 3 Account Admin (fallback, flagged).
    Never a shared mailbox. leader_source is recorded; the Account Admin fallback is flagged.
  - The 10-recipient limit counts the customer addresses visible in To and CC only (not the AM, not thanh.nguyen). Up to 10 and one domain among the To members: names visible, greeting by first name for
    1 to 4 people else Hi <Company> Team. Over 10, or several domains among the To members (the leader's domain never causes BCC): members in BCC, leader in To (no leader or leader held:
    onboarding@katalon.com in To, never empty), greeting Hi <Company> Team. CC = leader (visible layout), the AM and thanh.nguyen@katalon.com.
  - Seat events (New License Assignment, License Reassignment): one email per newly added person, to that person only, no CC. Holds are recorded for the AM.
  - Hold: open commercial case, active renewal thread or plan ending within 2 weeks drops the CC of a leader chosen as the SFDC renewal owner and lists the account for the AM.
  - Scope: in_scope(group, group_sub, stage). Re-Onboarding = stage Not Started or Onboarding only (never emailed is a send gate: unknown without a send log).
"""
import re

FIXED_CC = "thanh.nguyen@katalon.com"
ONBOARDING_ADDR = "onboarding@katalon.com"
INTERNAL = re.compile(r"@(katalon\.com|katalon\.io)$", re.I)
NOREPLY = re.compile(r"(^|[._-])(no[._-]?reply|donotreply|do[._-]not[._-]reply|mailer-daemon|postmaster)([._-]|@)", re.I)
SHARED = re.compile(r"(licen[cs]|procure|purchas|helpdesk|help\.desk|accountspayable|payable|^dl[_\-.]|^noreply|^no-reply|^test[_\-.]|^admin@|^support@|^info@|^qa@|^devops@|shared|^sm\.|^00_|^it[-_.]?order|subscription|billing)", re.I)
HELD_OUT_FLAGS = ("partner_domain", "personal_address", "external_contractor")
SEAT_SUBS = ("New License Assignment", "License Reassignment")
MAX_VISIBLE = 10
SENIOR = [   # (rank, kind, regex): senior titles first
    (1, "cto_or_chief", re.compile(r"\b(cto|cio)\b|\bchief\b", re.I)),
    (2, "vp", re.compile(r"\b(vp|svp|evp|vice president)\b", re.I)),
    (3, "head", re.compile(r"\bhead\b", re.I)),
    (4, "director", re.compile(r"\bdirector\b", re.I)),
    (5, "qa_or_engineering_manager", re.compile(r"\b(qa|quality assurance|quality|test|testing|engineering|software|development)\b.*\bmanager\b|\bmanager\b.*\b(qa|quality assurance|software testing|engineering)\b", re.I)),
]
RENEWAL_OWNER_ROLES = re.compile(r"decision maker|economic buyer", re.I)
SOURCE_OF = {1: "senior_title", 2: "senior_title", 3: "senior_title", 4: "senior_title", 5: "senior_title", 6: "sfdc_renewal_owner", 7: "account_admin_fallback"}


def domain(email):
    return email.rsplit("@", 1)[-1].lower() if "@" in email else ""


def is_shared(email):
    return bool(SHARED.search(email.split("@", 1)[0]))


def in_scope(group, group_sub, stage):
    """Seat people and New accounts stay in scope; Re-Onboarding only when the stage is Not Started or Onboarding (Adopting and unknown are out)."""
    if group_sub in SEAT_SUBS or group == "Onboarding": return True
    return str(stage).upper() in ("NOT_STARTED", "ONBOARDING")


def excluded_reason(c, include_warehouse=False):
    e = (c.get("email") or "").strip().lower()
    if not e or "@" not in e: return "no_email"
    if c.get("opted_out") is True: return "opted_out"
    if c.get("bounced") is True: return "bounced"
    if c.get("removed") is True: return "removed_from_account"   # K1_Role__c = Removed
    if c.get("inactive") is True: return "inactive_contact"
    if INTERNAL.search(e): return "katalon_internal"
    if NOREPLY.search(e): return "noreply"
    if c.get("source") == "warehouse_member" and not include_warehouse: return "warehouse_only_pending_data_team"
    if c.get("is_test_account"): return "test_account"
    return None


def leader_rank(l):
    t = l.get("title") or ""
    for r, k, rx in SENIOR:
        if rx.search(t): return r, k
    if RENEWAL_OWNER_ROLES.search(l.get("contact_role") or l.get("ocr_role") or ""): return 6, "sfdc_renewal_owner"
    if l.get("source") in ("account_admin", "portal_role"): return 7, "account_admin_fallback"
    return None


def pick_leader(leaders):
    best = None
    for l in leaders or []:
        if excluded_reason(l) or is_shared(l.get("email") or "") or any(f in HELD_OUT_FLAGS for f in (l.get("flags") or [])): continue   # never a shared mailbox as leader
        rk = leader_rank(l)
        if not rk: continue
        key = (rk[0], l["email"].lower())
        if best is None or key < best[0]: best = (key, l, rk)
    if not best: return None
    _, l, rk = best
    return {"email": l["email"].lower(), "title": l.get("title"), "kind": rk[1], "leader_source": SOURCE_OF[rk[0]], "flagged_fallback": rk[0] == 7, "evidence_source": l.get("source"),
            "contact_role": l.get("contact_role") or l.get("ocr_role"), "verified": l.get("verified"), "renewal_owner": rk[0] == 6}


def greeting(company, people, any_shared):
    if any_shared or len(people) == 0 or len(people) > 4: return "Hi %s Team" % company
    names = [p.get("first") for p in people]
    if any(not n for n in names): return "Hi %s Team" % company
    return "Hi " + (names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1])


HOLD_KEYS = ("open_commercial_case", "active_renewal_thread", "plan_ends_within_2_weeks")


def _holds(out, holds):
    out["hold_reasons"] = [k for k in HOLD_KEYS if (holds or {}).get(k) is True]
    out["hold_unknown"] = [k for k in HOLD_KEYS if (holds or {}).get(k) is None]
    out["held_for_renewal"] = bool(out["hold_reasons"])
    out["listed_for_am"] = bool(out["hold_reasons"])


def plan_account(acct, cands, leaders, am, holds, today=None):
    out = {"id": acct["id"], "company": acct["company"], "group": acct["group"], "group_sub": acct.get("group_sub"), "excluded": [], "flagged_for_linh": [], "not_licensed_or_unknown": [], "notes": []}
    seen, members = set(), []
    for c in cands or []:
        e = (c.get("email") or "").strip().lower()
        why = excluded_reason(c)
        if why:
            out["excluded"].append({"email": e, "why": why, "source": c.get("source")}); continue
        if e in seen: continue
        fl = [f for f in (c.get("flags") or []) if f in HELD_OUT_FLAGS]
        if fl:
            out["flagged_for_linh"].append({"email": e, "flags": fl, "source": c.get("source")}); seen.add(e); continue
        seen.add(e)
        if acct.get("group_sub") not in SEAT_SUBS and c.get("licensed") is not True and c.get("admin") is not True:   # licensed members plus Account Admins/Owners (unlicensed admins stay in)
            out["not_licensed_or_unknown"].append({"email": e, "licensed": c.get("licensed"), "source": c.get("source")}); continue
        members.append(dict(c, email=e, shared=is_shared(e)))
    _holds(out, holds)
    # seat events: one email per newly added person, to that person only; the hold is recorded for the AM
    if acct.get("group_sub") in SEAT_SUBS:
        ns = [m for m in members if m.get("newly_added")]
        emails = [{"to": [m["email"]], "cc": [], "bcc": [], "greeting": ("Hi %s" % m["first"]) if m.get("first") and not m["shared"] else "Hi %s Team" % acct["company"]} for m in ns]
        out.update(kind="individual", layout="individual", emails=emails, to=[m["email"] for m in ns], cc=[], bcc=[], greeting=emails[0]["greeting"] if emails else "Hi %s Team" % acct["company"],
                   leader=None, recipients_total=len(ns), evidence=[_ev(m) for m in ns], renewal_cc_dropped=False)
        if not ns: out["notes"].append("no newly added person known (seat scan stale or blocked)")
        return out
    excl_emails = {x["email"] for x in out["excluded"]} | {x["email"] for x in out["flagged_for_linh"]}
    leader = pick_leader([l for l in (leaders or []) if (l.get("email") or "").strip().lower() not in excl_emails])   # an address excluded as a candidate is never the leader
    lem = leader["email"] if leader else None
    held = out["held_for_renewal"]
    out["renewal_cc_dropped"] = bool(held and leader and leader["renewal_owner"])
    cc_leader = leader if leader and not out["renewal_cc_dropped"] else None
    to_members = [m for m in members if m["email"] != lem]
    leader_addressable = bool(leader) and any(m["email"] == lem for m in members)
    am_cc = [am["email"].lower()] if am and am.get("email") else []
    base_cc = list(dict.fromkeys(am_cc + [FIXED_CC]))
    n = len(to_members)
    cust_visible = n + (1 if cc_leader else 0)   # customer addresses visible in To and CC (not the AM, not thanh)
    domains = {domain(m["email"]) for m in to_members}   # the leader's domain never causes BCC
    out["leader_domain_differs"] = bool(leader and to_members and domain(lem) not in domains and len(domains) <= 1)
    out["leader"] = leader
    if n == 0 and not (cc_leader and leader_addressable):
        out.update(kind="account", layout="no_recipients", to=[], cc=base_cc, bcc=[], greeting="Hi %s Team" % acct["company"], recipients_total=0, evidence=[], member_count=0, domain_count=0)
        out["notes"].append("no addressable member (licensed or account admin)" + ("; the leader is not a licensed member or admin: Linh decides" if leader and not leader_addressable else ""))
        return out
    if n == 0:   # the leader is the only addressable person: leader in To
        out.update(kind="account", layout="visible", to=[lem], bcc=[], cc=base_cc, greeting="Hi %s Team" % acct["company"], member_count=0, domain_count=1)
        out["notes"].append("the leader is the only addressable member: leader in To")
        out["evidence"] = [_ev(m) for m in members if m["email"] == lem]
    elif cust_visible <= MAX_VISIBLE and len(domains) <= 1:
        shared_any = any(m["shared"] for m in to_members)
        out.update(kind="account", layout="visible", to=[m["email"] for m in to_members], bcc=[], cc=list(dict.fromkeys(([lem] if cc_leader else []) + base_cc)), greeting=greeting(acct["company"], to_members, shared_any),
                   member_count=n, domain_count=len(domains))
        out["evidence"] = [_ev(m) for m in to_members]
    else:
        out.update(kind="account", layout="bcc", bcc=[m["email"] for m in to_members], cc=base_cc, greeting="Hi %s Team" % acct["company"], member_count=n, domain_count=len(domains))
        out["to"] = [lem] if cc_leader else [ONBOARDING_ADDR]
        if not cc_leader: out["notes"].append("no leader (or leader held): To = %s, members in BCC" % ONBOARDING_ADDR)
        out["evidence"] = [_ev(m) for m in to_members]
    out["recipients_total"] = len(out["to"]) + len(out["cc"]) + len(out["bcc"])
    if not leader: out["notes"].append("no leader found: sent to members, account listed")
    return out


def _ev(m):
    return {"email": m["email"], "source": m.get("source"), "role": m.get("role"), "licensed": m.get("licensed"), "admin": m.get("admin"), "flags": m.get("flags") or [], "shared": m.get("shared"), "verified": m.get("verified"),
            "first_known": bool(m.get("first")), "send_time_checks": ["opt_out", "bounce"]}
