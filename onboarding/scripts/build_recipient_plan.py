#!/usr/bin/env python3
"""Recipient plan (Linh, 3 Dec 2026; definitions/recipients.md). LOCAL ONLY: sends nothing, reads no Gmail, writes no Salesforce.
Run from the repo root: python3 onboarding/scripts/build_recipient_plan.py [--date YYYY-MM-DD]
Reads  data/recipients/scope_<date>.json (account scope), data/members/members.csv (portal export and Salesforce fallback), data/members/seat_contacts.json (new seat people),
       data/recipients/sfdc_owners|sfdc_open_cases_<date>.json (Salesforce reads, gitignored; the OCR file holds ContactId only and cannot name a leader), renewal/data/outreach.json (freshness only),
       accounts.json, out/latest/support_issues.json, data/board_data.json (needs-fix gate).
Writes data/recipients/recipient_plan_<date>.json and recipient_sample_30_<date>.json (customer emails: gitignored), and out/latest/recipient_plan_counts.json (counts only).
Rules: To = licensed members (a missing or unknown licence is not addressed); warehouse-only members are never used (2 Dec rule); opt-out and bounce are NOT stored: they are checked at send time.
Accounts with no row in members.csv were never read: layout 'not_read', leader unknown (not 'none found')."""
import argparse, collections, csv, datetime, json, os, random, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import recipient_rules as rr
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(R)
P = lambda *p: os.path.join(R, *p)
COMMERCIAL = re.compile(r"licen[cs]|renew|billing|contract|quote|order|subscription|commercial|invoice|pricing|deal desk|legal requirement", re.I)   # Deal Desk and Legal Requirement added (Linh, 3 Dec 2026)

def jload(path, default=None):
    try: return json.load(open(path))
    except Exception: return default

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--date", default="2026-12-03"); ap.add_argument("--adopting", action="store_true", help="plan the in-scope Adopting accounts (adopting_advice.json) with the same rules; writes recipient_plan_adopting_<date>.json only"); a = ap.parse_args()
    D = a.date; today = datetime.date.fromisoformat(D)
    scope = jload(P("data", "recipients", "scope_%s.json" % D))["accounts"]
    adopt_ids = set()
    if a.adopting:
        adopt_ids = {str(r["account_id"]) for r in jload(P("out", "latest", "adopting_advice.json"))["records"] if r.get("in_scope")}
        scope = {k: v for k, v in scope.items() if k in adopt_ids}
    acc = jload(P("data", "accounts.json"))
    rows = list(csv.DictReader(open(P("data", "members", "members.csv"), encoding="utf-8-sig")))
    by_acc = collections.defaultdict(list)
    for r in rows: by_acc[r["account_id"]].append(r)
    seat_file = jload(P("data", "members", "seat_contacts.json")) or {}
    seat = seat_file.get("contacts") or {}
    seat_date = str((seat_file.get("_meta") or {}).get("updated_at") or "")[:10] or None   # from the file, never typed (QA N4)
    seat_by = collections.defaultdict(list)
    for k, v in seat.items(): seat_by[k.split(":")[0]].append(v.get("email"))
    contacts = jload(P("data", "recipients", "sfdc_contacts_%s.json" % D)) or {}
    c_by = collections.defaultdict(list)
    for c in contacts.get("records") or []: c_by[c.get("AccountId")].append(c)
    contacts_date = str((contacts.get("_meta") or {}).get("fetched_at") or "")[:10]
    contacts_complete = bool(contacts) and not ((contacts.get("_meta") or {}).get("over_cap_accounts")) and len(contacts.get("records") or []) == (contacts.get("_meta") or {}).get("records_total", (contacts.get("_meta") or {}).get("total_records", len(contacts.get("records") or [])))
    owners = (jload(P("data", "recipients", "sfdc_owners_%s.json" % D)) or {})
    cases = (jload(P("data", "recipients", "sfdc_open_cases_%s.json" % D)) or {})
    renew = jload(os.path.join(ROOT, "renewal", "data", "outreach.json"), {}) or {}
    sup = (jload(P("out", "latest", "support_issues.json"), {}) or {}).get("accounts") or {}
    bd = {str(c["id"]): c for c in (jload(P("data", "board_data.json"), {}) or {}).get("cohort", [])}
    owner_by_sfdc = (owners.get("owners") or {}) if isinstance(owners, dict) else {}
    cases_by = collections.defaultdict(list)
    for c in (cases.get("records") or []) if isinstance(cases, dict) else []: cases_by[c.get("AccountId")].append(c)
    plans, out_of_scope = {}, {}
    for i, s in scope.items():
        if not a.adopting and not rr.in_scope(s["group"], s.get("group_sub"), s.get("stage")):
            out_of_scope[i] = {"group": s["group"], "stage": s.get("stage"), "program": s.get("program"), "reason": "Re-Onboarding scope is stage Not Started or Onboarding (Linh, 3 Dec 2026); stage is %s" % s.get("stage")}
            continue
        ac = acc.get(i) or {}
        company = ac.get("name") or s.get("name") or "your"
        cands, leaders = [], []
        for r in by_acc.get(i, []):
            em = (r["email"] or "").strip()
            fl = [f for f in (r["flags"] or "").split(";") if f]
            lic = bool((r["licenses"] or "").strip()) if r["source"] == "portal_export" else None
            oo = True if r["opted_out"] == "True" else False if r["opted_out"] == "False" else None
            vd = (r["fetched_at"] or "")[:10]
            cands.append({"email": em, "first": (r["name"] or "").split(" ")[0] if r["name"] else None, "source": "portal" if r["source"] == "portal_export" else "sfdc_contact",
                          "role": r["role"], "licensed": lic, "admin": ("Account Admin" in (r["role"] or "")) if r["source"] == "portal_export" else None, "flags": fl, "opted_out": oo, "title": r["title"], "verified": vd})
            if r["title"].strip(): leaders.append({"email": em, "title": r["title"], "source": "sfdc_contact_title", "verified": vd, "opted_out": oo, "flags": fl})
            if "Account Admin" in (r["role"] or "") and r["source"] == "portal_export":
                leaders.append({"email": em, "title": None, "source": "account_admin", "contact_role": None, "verified": vd, "opted_out": oo, "flags": fl})
        by_email = {}
        for cd in cands:
            by_email[cd["email"].lower()] = cd
        for c in c_by.get(s.get("sfdc"), []):
            em = (c.get("Email") or "").strip()
            if not em: continue
            lic = c.get("License_type__c") == "Enterprise"; adm = c.get("K1_Role__c") in ("Owner", "Admin")
            bounced = c.get("UseBouncer_Email_Status_Contact__c") == "undeliverable"
            vd = contacts_date
            ex = by_email.get(em.lower())
            if ex is None:
                ex = {"email": em, "first": c.get("FirstName"), "source": "sfdc_contact", "role": c.get("K1_Role__c"), "licensed": lic, "admin": adm, "flags": [], "opted_out": bool(c.get("HasOptedOutOfEmail")), "title": c.get("Title"), "verified": vd}
                cands.append(ex); by_email[em.lower()] = ex
            else:
                ex["licensed"] = True if (ex.get("licensed") is True or lic) else ex.get("licensed")
                ex["admin"] = True if (ex.get("admin") is True or adm) else ex.get("admin")
                if c.get("HasOptedOutOfEmail"): ex["opted_out"] = True
                ex["first"] = ex.get("first") or c.get("FirstName"); ex["title"] = ex.get("title") or c.get("Title")
            if bounced: ex["bounced"] = True
            if c.get("K1_Role__c") == "Removed": ex["removed"] = True
            if c.get("Inactive__c"): ex["inactive"] = True
            t = c.get("Title") or ""
            leaders.append({"email": em, "title": t, "source": "sfdc_contact_title", "contact_role": c.get("Contact_Role__c"), "verified": vd, "opted_out": bool(c.get("HasOptedOutOfEmail")), "bounced": bounced, "flags": []})
            if adm: leaders.append({"email": em, "title": None, "source": "account_admin", "contact_role": c.get("Contact_Role__c"), "verified": vd, "opted_out": bool(c.get("HasOptedOutOfEmail")), "bounced": bounced, "flags": []})
        grp_sub = s.get("group_sub")
        if grp_sub in rr.SEAT_SUBS:
            for em in seat_by.get(i, []):
                if not em: continue
                ex = by_email.get(em.lower())
                if ex is not None:   # the person is also a Salesforce contact: keep its opt-out, bounce and name evidence, mark it as the newly added person
                    ex.update(newly_added=True, licensed=True, source="seat_contacts", verified=seat_date)
                else:
                    cands.append({"email": em, "first": None, "source": "seat_contacts", "role": None, "licensed": True, "flags": [], "opted_out": None, "title": None, "verified": seat_date, "newly_added": True})
        o = owner_by_sfdc.get(s.get("sfdc")) or {}
        am = {"email": o["email"]} if o.get("email") else None
        commercial = (any(COMMERCIAL.search(" ".join(str(c.get(k) or "") for k in ("Type", "Reason", "RecordType"))) for c in cases_by.get(s.get("sfdc"), []))) if cases else None
        # active renewal thread: unknown for every account. renewal/data/outreach.json holds adoption outreach seeded on 12 Nov, not renewal threads (QA 3 Dec 2026).
        thread = None
        end = (ac.get("subscription_end") or "")[:10]
        ends = (today <= datetime.date.fromisoformat(end) <= today + datetime.timedelta(days=14)) if end else None
        holds = {"open_commercial_case": commercial, "active_renewal_thread": thread, "plan_ends_within_2_weeks": ends}
        read = bool(by_acc.get(i)) or grp_sub in rr.SEAT_SUBS or bool(contacts and contacts_complete and s.get("sfdc") not in set((contacts.get("_meta") or {}).get("over_cap_accounts") or []))
        pl = rr.plan_account({"id": i, "company": company, "group": s["group"], "group_sub": grp_sub}, cands, leaders, am, holds, today)
        pl["coverage"] = "read" if read else "not_read"
        if not read:
            pl.update(layout="not_read", leader=None, to=[], bcc=[], cc=[], recipients_total=0)
            pl["notes"] = ["not read: no row in data/members/members.csv (portal export) and the Contact read is blocked; leader unknown, not 'none found'"]
        sg = sup.get(i) or {}
        pl["gates"] = {"passes_invariants": (not bool(bd[i].get("fx"))) if i in bd else None, "open_support_issue": any(c.get("group") in ("pending", "open", "eng") or c.get("may_block") for c in (sg.get("cases") or [])) if sg else False,
                       "not_emailed_before": None, "not_emailed_in_7_days": None, "recipient_evidence_reverified_at_send_time": False,
                       "note": "send log (data/actions.json) not connected: first-send and 7-day gates are unknown, so nothing is ready to send"}
        pl["scope_group"] = "Seat" if grp_sub in rr.SEAT_SUBS else ("Re-Onboarding" if s["group"] == "Re-onboarding" else "New accounts")
        pl["program"] = s.get("program"); pl["stage"] = s.get("stage")
        plans[i] = pl
    if a.adopting:
        json.dump({"_meta": {"date": D, "scope": "in-scope Adopting accounts, same recipient rules; addresses are never shown on the safe board", "accounts": len(plans), "sources": "members.csv (portal export 2026-11-23), SFDC contacts, owners and open cases 2026-12-03"}, "accounts": plans}, open(P("data", "recipients", "recipient_plan_adopting_%s.json" % D), "w"), indent=1)
        print("adopting plans:", len(plans)); return
    stage_counts = collections.Counter((s["group"], s.get("stage")) for s in scope.values())
    bcohort = {str(c["id"]): c for c in (jload(P("data", "board_data.json"), {}) or {}).get("cohort", [])}
    diff = {}   # accounts of the first plan scope (stage_scan group Re-onboarding, 1,140) that are out of the new scope or differ from the board hero basis, one by one
    for i, o in out_of_scope.items():
        b = bcohort.get(i) or {}
        diff[i] = dict(o, board_group=b.get("g"), board_stage=b.get("stg"), basis="out of the new Re-Onboarding scope")
    json.dump({"_meta": {"date": D, "note": "gitignored; account ids and reasons only", "new_scope_accounts": len(plans), "first_scope_accounts": len(scope), "out_of_scope": len(out_of_scope),
                         "figure_1075": "the board hero figure 1,075 Re-Onboarding cannot be reproduced: the archived 12:45 board and the current board_data.json hold %d Re-onboarding accounts that are not Adopting (board groups differ from the stage_scan groups used here)" % sum(1 for c in bcohort.values() if c.get("g") == "Re-onboarding" and c.get("stg") != "ADOPTING")},
               "accounts": diff}, open(P("data", "recipients", "scope_difference_%s.json" % D), "w"), indent=1)
    ren_dates = [(x.get("date") or "") for v in renew.values() if isinstance(v, dict) for x in (v.get("outreach") or [])]
    meta = {"date": D, "rule": "definitions/recipients.md and the 3 Dec 2026 recipient rules; To = licensed members; warehouse-only members excluded; opt-out and bounce checked at send time, never stored",
            "scope_accounts": len(plans),
            "coverage": {"accounts_read (rows in members.csv or seat people)": sum(1 for p in plans.values() if p["coverage"] == "read"), "accounts_not_read": sum(1 for p in plans.values() if p["coverage"] != "read"),
                         "reason": "an account is read when it has a row in data/members/members.csv (portal export, fetched 23 Nov, 163 accounts), seat people, or the filtered Salesforce Contact read is complete for it; warehouse members are blocked by the 2 Dec rule"},
            "sources_present": {"members_csv": True, "seat_contacts": bool(seat), "sfdc_owners": bool(owners), "sfdc_open_cases": bool(cases), "sfdc_contacts": bool(contacts),
                                "sfdc_contacts_complete": contacts_complete, "sfdc_contacts_over_cap_accounts": (contacts.get("_meta") or {}).get("over_cap_accounts") or []},
            "sources_missing": ([] if contacts_complete else ["sfdc_contacts (not complete: the Salesforce tool returns 2,000 rows per query)"]) + ["send log (data/actions.json): never emailed and last 7 days are unknown"],
            "input_freshness": {"members_csv": "portal export and Salesforce fallback fetched 2026-11-23 (10 days old)", "seat_contacts": "seat scan of %s; the 3 Dec seat scan was stopped by a Genie row cap" % seat_date,
                                "sfdc_owners_and_open_cases": "read 2026-12-03", "renewal_outreach_file": "renewal/data/outreach.json generated %s, newest outreach entry %s: adoption outreach, not renewal threads; not used" % ((renew.get("_meta") or {}).get("generated_at"), max(ren_dates) if ren_dates else None)},
            "hold_rule": "open commercial case (open Case RecordType, Type or Reason matching the regex) or plan ending within 14 days; active renewal thread is unknown for every account (no source). A held account is listed for the AM; the renewal-owner CC is dropped only for a leader chosen by an OCR renewal role (none can be chosen today)",
            "commercial_case_regex": COMMERCIAL.pattern, "commercial_open_question": "RecordType Deal Desk (6 cases) and Legal Requirement (3) are not matched; Linh decides", "am_field": "Account.Owner (SFDC owner)",
            "scope_reconciliation": {"rule": "stage_scan group Onboarding or Re-onboarding, accounts.json stage not OPERATING, active subscription", "by_group_and_stage": {"%s|%s" % k: v for k, v in sorted(stage_counts.items(), key=str)},
                                     "note": "recipients.md says 1,075 Re-Onboarding accounts; this scope has %d. The 1,075 is the board hero figure; its basis is not reproducible from the stage_scan groups (14 / 1,264) and is not matched here. Linh decides the send scope (for example whether Adopting accounts belong to Re-Onboarding)" % sum(v for (g, _), v in stage_counts.items() if g == "Re-onboarding")}}
    json.dump({"_meta": meta, "accounts": plans}, open(P("data", "recipients", "recipient_plan_%s.json" % D), "w"), indent=1)
    rng = random.Random(20261203); pools = collections.defaultdict(list)
    for i, pl in plans.items(): pools[(pl["scope_group"], pl.get("layout"), bool(pl.get("leader")), bool(pl.get("held_for_renewal")))].append(i)
    keys = sorted(pools, key=str); sample = []
    while len(sample) < 30 and any(pools.values()):
        for k in keys:
            if pools[k] and len(sample) < 30: sample.append(pools[k].pop(rng.randrange(len(pools[k]))))
    json.dump({"_meta": {"date": D, "rows": len(sample), "method": "stratified round-robin over (group, layout, has leader, held), seed 20261203"}, "accounts": {i: plans[i] for i in sample}},
              open(P("data", "recipients", "recipient_sample_30_%s.json" % D), "w"), indent=1)
    # counts only
    emails = collections.Counter(); dist = collections.defaultdict(collections.Counter); lead_kind = collections.Counter(); held = collections.Counter(); layout = collections.Counter()
    read_accounts = [p for p in plans.values() if p["coverage"] == "read"]
    for pl in plans.values():
        g = pl["scope_group"]; layout[pl.get("layout")] += 1
        if pl.get("layout") == "individual":
            for e in pl.get("emails", []): emails[g] += 1; dist[g]["1"] += 1
        elif pl.get("layout") in ("visible", "bcc"):
            emails[g] += 1; n = pl.get("recipients_total", 0)
            dist[g]["2-4" if n <= 4 else "5-10" if n <= 10 else "11-20" if n <= 20 else "21+"] += 1
        if pl.get("held_for_renewal"): held["held for renewal (any reason)"] += 1
        for k in pl.get("hold_reasons", []): held[k] += 1
        if pl.get("renewal_cc_dropped"): held["renewal-owner CC dropped"] += 1
        for k in pl.get("hold_unknown", []): held["unknown: " + k] += 1
    held.setdefault("renewal-owner CC dropped", 0)
    held["held accounts that still copy a leader"] = sum(1 for p in plans.values() if p.get("held_for_renewal") and p.get("layout") in ("visible", "bcc") and p.get("leader") and not p.get("renewal_cc_dropped"))
    lsrc = collections.Counter(p["leader"]["leader_source"] for p in plans.values() if p.get("leader"))
    for p in read_accounts:
        if p.get("layout") == "individual": continue
        lead_kind["no leader found (account read)" if not p.get("leader") else {"senior_title": "leader by senior title", "sfdc_renewal_owner": "leader by SFDC renewal owner", "account_admin_fallback": "leader by Account Admin (fallback, flagged)"}[p["leader"]["leader_source"]]] += 1
    lead_kind["leader unknown (account not read)"] = sum(1 for p in plans.values() if p["coverage"] != "read")
    counts = {"_meta": {"date": D, "note": "counts only: no email, name or title", "scope_accounts": len(plans), "accounts_read": len(read_accounts), "accounts_not_read": len(plans) - len(read_accounts),
                        "sources_missing": meta["sources_missing"], "reason_not_read": meta["coverage"]["reason"]},
              "emails_per_group": dict(emails), "emails_total": sum(emails.values()), "accounts_per_group": dict(collections.Counter(p["scope_group"] for p in plans.values())),
              "recipients_per_email_distribution": {g: dict(v) for g, v in dist.items()}, "leader": dict(lead_kind), "leader_source": dict(lsrc), "leader_account_admin_fallback_flagged": sum(1 for p in plans.values() if p.get("leader") and p["leader"].get("flagged_fallback")),
              "accounts_leader_domain_differs_visible_layout": sorted(i for i, p in plans.items() if p.get("leader_domain_differs") and p.get("layout") == "visible"), "layout": dict(layout), "holds": dict(held),
              "scope": {"in_scope": len(plans), "out_of_scope": len(out_of_scope), "reasons": dict(collections.Counter("%s|%s" % (o["group"], o["stage"]) for o in out_of_scope.values()))},
              "accounts_not_read": len(plans) - len(read_accounts), "accounts_read_without_licensed_member": sum(1 for p in read_accounts if p.get("layout") == "no_recipients"),
              "excluded_counts": dict(collections.Counter(x["why"] for p in plans.values() for x in p["excluded"])),
              "not_addressed_no_licence_or_unknown": sum(len(p["not_licensed_or_unknown"]) for p in plans.values()),
              "flagged_for_linh": sum(len(p["flagged_for_linh"]) for p in plans.values()),
              "bcc_layout_to_onboarding_address": sum(1 for p in plans.values() if p.get("layout") == "bcc" and p.get("to") == [rr.ONBOARDING_ADDR]),
              "bcc_layout_with_empty_to": sum(1 for p in plans.values() if p.get("layout") == "bcc" and not p.get("to")),
              "accounts_with_only_shared_mailboxes": sum(1 for p in plans.values() if p.get("evidence") and all(e.get("shared") for e in p["evidence"]))}
    json.dump(counts, open(P("out", "latest", "recipient_plan_counts.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in counts.items() if k != "_meta"}, indent=1))

if __name__ == "__main__": main()
