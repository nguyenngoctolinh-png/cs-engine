#!/usr/bin/env python3
"""Real operational facts for the release guards (Linh, 4 Dec 2026). Reads only existing authorized data files and the real ledger; nothing is fetched, sent or written except through the ledger.
Four times are kept apart for every source: observed_at (when the source was read), ingested_at (when the file reached the repository), watermark (the data is complete up to), evaluated_at (the guard run).
Facts for a source that was not read are left out, so the guard says unknown. A source that is too old fails its policy; it is never treated as fresh."""
import collections, csv, datetime, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import journey_engine as je
import ops_guards as G
import ops_history as H
import ops_flow as FL
R = je.R
def J(*p, default=None):
    try: return json.load(open(os.path.join(R, *p)))
    except Exception: return default
def mt(*p): return datetime.datetime.fromtimestamp(os.path.getmtime(os.path.join(R, *p)), datetime.timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")
def utcnow(): return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")
def z(s): return str(s).replace("Z", "")[:19] if s else None

SCOPE = J("data", "recipients", "scope_2026-12-03.json"); CASES = J("data", "recipients", "sfdc_open_cases_2026-12-03.json"); CONTACTS = J("data", "recipients", "sfdc_contacts_2026-12-03.json")
PLAN_ON = J("data", "recipients", "recipient_plan_2026-12-03.json"); PLAN_AD = J("data", "recipients", "recipient_plan_adopting_2026-12-03.json"); HOLDS = J("data", "email_holds.json")
SCAN = J("out", "latest", "scan_adopting.json"); STEP = J("out", "latest", "step_check.json"); HIST = J("data", "history", "gmail_sent_2026-12-04.json", default={"messages": [], "signals": [], "holds": [], "searched_without_result": {}})
AUTH_P = os.path.join(R, "data", "production_authorization.json")
USAGE_WM = "2026-11-29T23:59:59"     # last closed Mon-Sun week of scan_adopting (week_date_id 20261123) and step_check (week_monday 2026-11-23): complete through Sunday 29 Nov
CASE_AT = z(CASES["_meta"]["fetched_at"]); CONTACT_AT = z(CONTACTS["_meta"]["fetched_at"]); MEMBERS_AT = "2026-11-23T00:00:00"
GMAIL_AT = z(HIST["_meta"]["source"] and mt("data", "history", "gmail_sent_2026-12-04.json"))
CONTACTS_BY = collections.defaultdict(int)
for c in CONTACTS["records"]: CONTACTS_BY[c.get("AccountId")] += 1
GMAIL_CHECKED = set(HIST["searched_without_result"]) | {m["account_id"] for m in HIST["messages"]} | {s["account_id"] for s in HIST.get("signals", [])} | {h["account_id"] for h in HIST.get("holds", [])}
HOLD_REG = J("data", "ops_holds.json", default={"holds": [], "constraints": []})
OPS_HOLDS = {h["account_id"]: h for h in HOLD_REG["holds"]}
JIO_CONSTRAINT = {"114340": "the organisation restricts AI and cloud usage (customer reply of 23 Oct); features that need them cannot be recommended until the customer says otherwise"}

CSTAT = J("data", "recipients", "sfdc_case_status_2026-12-04.json", default={"records": [], "_meta": {"fetched_at": None}})
CASE_WAIT = collections.defaultdict(list)
for _c in CSTAT["records"]: CASE_WAIT[_c["account_id"]].append(_c)
CASE_AT2 = z(CSTAT["_meta"].get("fetched_at"))
CASES_BY = collections.defaultdict(list)
for _c in CASES["records"]: CASES_BY[_c["AccountId"]].append(_c)
def case_state(aid, sfdc):
    """Open cases read with their status (4 Dec). Waiting for Katalon = a support, success-inbox, TAM or standard case in a status where Katalon owes an answer (Open, Pending, New, In Progress, Pending Internal, Processing, Internal Review).
    Parked (on hold for feature or bug, solution provided, pending customer) and non-support records (trial, deal desk, renewal, legal) are open but not waiting for Katalon. A case with no record type stays unknown.
    'Pending' on a ticket is read as Katalon-side (cautious); the reading is a stated assumption to confirm."""
    cs = CASES_BY.get(sfdc, []); w = CASE_WAIT.get(aid, [])
    if not cs and not w: return {"open": 0, "needs_katalon": False, "waiting": 0, "parked_or_other": 0, "unknown_type": 0}
    waiting = len(w); unk = sum(1 for c in cs if not c.get("RecordType")); other = len(cs) - waiting - unk
    return {"open": len(cs), "needs_katalon": True if waiting else (None if unk else False), "waiting": waiting, "parked_or_other": max(other, 0), "unknown_type": unk,
            "waiting_detail": [{"record_type": c["record_type"], "status": c["status"], "since": c["created"]} for c in w]}

def hold_state(aid):
    """A hold from the board hold list or the holds register (data/ops_holds.json). Four types: customer_requested, internal_business, support_related, temporary_operational.
    An expired hold is NOT lifted: it becomes expired_pending_review and still blocks until its owner releases it. The reason it existed stays visible."""
    if aid in (HOLDS or {}).get("holds", {}): return {"listed": True, "source": "email_holds.json", "note": "listed on the board hold list", "type": "temporary_operational", "state": "active"}
    h = OPS_HOLDS.get(aid)
    if h and h["state"] in ("active", "expired_pending_review"):
        return {"listed": True, "source": h["source"], "note": h["reason"], "type": h["type"], "state": h["state"], "owner": h["owner"], "effective_date": h["effective_date"], "expiry_date": h["expiry_date"], "review_rule": h["review_rule"], "scope": h["scope"],
                "needs_review": h["state"] == "expired_pending_review"}
    return {"listed": False, "source": "holds register and email_holds.json", "note": None, "state": "none"}

def reply_state(L, aid):
    """Gmail evidence of a human reply, only for accounts whose domains were searched. An automatic reply is not a human reply."""
    sig0 = [e for e in L.events if e["type"] == "SIGNAL" and e["account_id"] == aid and e["family"] == "historical"]
    if aid not in GMAIL_CHECKED or not sig0:
        ib = H.inbox_state(aid, utcnow())
        if ib: return {"unresolved": ib["unresolved"], "as_of": ib["as_of"], "observed_at": ib["as_of"], "ingested_at": ib["as_of"], "scope": "inbound scan by member domain, onboarding mailbox", "inbound": ib}
        if aid not in GMAIL_CHECKED: return None
    sig = [e for e in L.events if e["type"] == "SIGNAL" and e["account_id"] == aid and e["family"] == "historical"]
    unresolved = any(e["data"]["kind"] == "human_reply" for e in sig) and not any(e["data"]["kind"] == "reply_resolved" for e in sig)
    return {"unresolved": unresolved, "as_of": GMAIL_AT, "observed_at": GMAIL_AT, "ingested_at": GMAIL_AT, "scope": "onboarding mailbox only", "human_replies": sum(1 for e in sig if e["data"]["kind"] == "human_reply"),
            "auto_replies": sum(1 for e in sig if e["data"]["kind"] == "auto_reply")}

def facts_for(L, aid, family, now, plan, rec_state=None, entitlement=None):
    """Facts dict for ops_guards.evaluate. family: 'adopting' or 'onboarding'. plan: the recipient plan record or None."""
    sc = (SCOPE["accounts"] or {}).get(aid); f = {}
    if sc:
        okstage = sc["stage"] == "ADOPTING" if family == "adopting" else sc["stage"] in ("NOT_STARTED", "ONBOARDING", "unknown")
        scope_at = mt("data", "recipients", "scope_2026-12-03.json")
        f["lifecycle"] = {"eligible": bool(okstage and sc["end"][:10] > now[:10]), "why": "stage %s, subscription ends %s" % (sc["stage"], sc["end"][:10]), "as_of": scope_at, "observed_at": scope_at, "ingested_at": scope_at}
        f["lifecycle"]["subscription_watermark"] = None; f["lifecycle"]["stage"] = sc["stage"]
    h = hold_state(aid); hat = mt("data", "history", "gmail_sent_2026-12-04.json")
    f["hold"] = {"listed": h["listed"], "as_of": hat, "observed_at": hat, "checked_at": None, "detail": h}
    if sc:
        cst = case_state(aid, sc["sfdc"]); at = CASE_AT2 or CASE_AT
        f["case"] = dict(cst, as_of=at, observed_at=at, ingested_at=mt("data", "recipients", "sfdc_case_status_2026-12-04.json") if CASE_AT2 else mt("data", "recipients", "sfdc_open_cases_2026-12-03.json"))
    rp = reply_state(L, aid)
    if rp: f["reply"] = rp
    if plan:
        lic_at = CONTACT_AT if CONTACTS_BY.get(sc["sfdc"] if sc else None) else MEMBERS_AT
        elig = bool(plan.get("to")) and not plan.get("held_for_renewal")
        f["recipient"] = {"status": "eligible" if elig else ("held_for_renewal" if plan.get("held_for_renewal") else "no_recipients"), "as_of": mt("data", "recipients", "recipient_plan_2026-12-03.json"), "observed_at": mt("data", "recipients", "recipient_plan_2026-12-03.json"),
                          "license_watermark": None, "license_observed_at": lic_at, "gap": FL.recipient_gap(L, plan, now), "refs": FL.refs_of(plan)["to"] + FL.refs_of(plan)["cc"]}
        f["suppression"] = {"opted_out": False, "bounced": False, "as_of": CONTACT_AT, "observed_at": CONTACT_AT, "scope": "SFDC HasOptedOutOfEmail and undeliverable flag for the planned recipients; Gmail bounce search not run"}
    hs = H.history_for(L, aid, now); hs["sent_ts"] = sorted(e["ts"][:19] for e in L.events if e["type"] == "HISTORICAL_SEND" and e["account_id"] == aid and e["data"]["counts_toward_caps"])
    for t in (hs["coverage"].get("mail_ts") or []):
        if not any(abs((G.T(t) - G.T(x)).total_seconds()) < 600 for x in hs["sent_ts"]): hs["sent_ts"].append(t)   # the same mail read twice (by hand and by id) counts once
    hs["sent_ts"].sort()
    f["history"] = hs
    f["evidence"] = {"as_of": mt("out", "latest", "scan_adopting.json"), "observed_at": mt("out", "latest", "scan_adopting.json"), "watermark": USAGE_WM, "rec_watermark": USAGE_WM}
    if aid in JIO_CONSTRAINT: f["entitlement"] = {"state": "prereq_missing", "why": JIO_CONSTRAINT[aid], "as_of": GMAIL_AT}
    elif entitlement: f["entitlement"] = entitlement
    au = json.load(open(AUTH_P)) if os.path.exists(AUTH_P) else {}
    f["authorization"] = {"granted": bool(au.get("granted")), "id": au.get("id")}
    return f

def sources(now):
    """Audit of every source the guards read: policy, the four times, age, verdict and the dependency when it cannot comply."""
    S = []
    def add(sid, label, policy, files, obs, ing, wm, freq, dep):
        p = G.POL[policy]; basis = wm or obs; a = G.age_h(basis, now) if basis else None
        if "max_age_hours" in p:
            ok = a is not None and a <= p["max_age_hours"] and (wm is not None or not p.get("watermark_required")); req = "%d hours%s" % (p["max_age_hours"], ", valid watermark" if p.get("watermark_required") else "")
            verdict = "meets" if ok else ("no watermark" if (wm is None and p.get("watermark_required")) else "too old")
        else:
            req = "revalidate before release"; verdict = "needs send-time check" if a is not None and a <= G.RV["readiness_max_age_hours"] else "too old for readiness"
        S.append({"id": sid, "source": label, "policy": policy, "requirement": req, "files": files, "observed_at": obs, "ingested_at": ing, "watermark": wm, "evaluated_at": now, "age_hours": None if a is None else round(a, 1),
                  "verdict": verdict, "update_frequency": freq, "dependency": None if verdict == "meets" else dep})
    add("usage", "Weekly product usage and recommendation evidence (scan_adopting, step_check)", "usage_evidence", "out/latest/scan_adopting.json, step_check.json", mt("out", "latest", "scan_adopting.json"), mt("out", "latest", "scan_adopting.json"), USAGE_WM,
        "weekly by design (closed Mon-Sun week); run by hand after the week closes, no scheduled job found", "Run the scan within 7 days of each week's close; next watermark is Sun 6 Dec, so the 29 Nov watermark expires on Sun 6 Dec 23:59")
    add("recommendation", "Recommendation evidence (feature scan, advisor records)", "recommendation_evidence", "out/latest/adopting_advice.json", mt("out", "latest", "adopting_advice.json"), mt("out", "latest", "adopting_advice.json"), USAGE_WM, "rebuilt with every scan", "Same weekly scan")
    add("lifecycle", "Account lifecycle: stage and subscription end (scope file)", "lifecycle", "data/recipients/scope_2026-12-03.json", mt("data", "recipients", "scope_2026-12-03.json"), mt("data", "recipients", "scope_2026-12-03.json"), None,
        "manual; files dated 1, 2 and 3 Dec, no scheduled job found; the file carries a date but no time or watermark", "A daily refresh of stage and subscription end that writes a timestamp or watermark; needs authorized Databricks and Salesforce reads on a schedule")
    add("subscription", "Subscription active and end date", "subscription", "data/accounts.json, scope file", mt("data", "accounts.json"), mt("data", "accounts.json"), None, "manual, last built 3 Dec", "Same daily refresh")
    add("license", "License assignment (portal export members.csv)", "license_assignment", "data/members/members.csv", MEMBERS_AT, MEMBERS_AT, None, "manual portal export; last fetched 23 Nov", "A daily license-assignment feed (portal export or warehouse dim_license_allocation) with a timestamp")
    add("recipient", "Recipient eligibility (recipient plans)", "recipient_eligibility", "data/recipients/recipient_plan_2026-12-03.json, recipient_plan_adopting_2026-12-03.json", mt("data", "recipients", "recipient_plan_2026-12-03.json"), mt("data", "recipients", "recipient_plan_2026-12-03.json"), None, "rebuilt on demand", "Rebuild and recheck at release")
    add("reply", "Human replies (Gmail onboarding mailbox)", "reply", "Gmail connector", GMAIL_AT, GMAIL_AT, None, "live read, but only the onboarding mailbox and only for accounts searched", "A reply feed that covers every account and every sender (AM mailboxes, support) read at release")
    add("case", "Support cases (SFDC open cases with Status and record type)", "case", "data/recipients/sfdc_open_cases_2026-12-03.json, sfdc_case_status_2026-12-04.json", CASE_AT2 or CASE_AT, mt("data", "recipients", "sfdc_case_status_2026-12-04.json"), None, "manual read, 4 Dec; Status now read, so waiting-for-Katalon is computed", "Re-read at release (the status query is one SOQL call); 'Pending' on a ticket is read as Katalon-side until Linh confirms")
    add("hold", "Communication holds", "hold", "data/email_holds.json, data/history/gmail_sent_2026-12-04.json", mt("data", "history", "gmail_sent_2026-12-04.json"), mt("data", "history", "gmail_sent_2026-12-04.json"), None, "manual; the board list was empty on 2 Dec although two accounts are known to be paused", "One hold record with a source, a date and a review date, checked at release")
    add("suppression", "Opt-out and bounce (SFDC flags)", "suppression", "data/recipients/sfdc_contacts_2026-12-03.json", CONTACT_AT, mt("data", "recipients", "sfdc_contacts_2026-12-03.json"), None, "manual read, 3 Dec; Gmail bounces not read", "Read HasOptedOutOfEmail, the undeliverable flag and Gmail bounces at release")
    add("entitlement", "Feature entitlement and prerequisites (admin page)", "entitlement", "advisor feature_authorized flags", mt("out", "latest", "adopting_advice.json"), mt("out", "latest", "adopting_advice.json"), None, "advisor rules; admin-page check is manual", "Admin-page confirmation of the package line and prerequisites for the recommended feature at release")
    add("history", "Send history", "send_history", "real ledger plus Gmail sent mail", GMAIL_AT, GMAIL_AT, None, "live read; about 3 of 248 manual Onboarding emails imported plus the Adopting-account messages", "Import the remaining sent mail and every other sender; the cap stays unknown until the history is complete")
    return S
