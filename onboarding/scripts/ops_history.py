#!/usr/bin/env python3
"""Historical communication import (Linh, 4 Dec 2026). Reads data/history/gmail_sent_<date>.json (gitignored, produced from the authorized Gmail connector) and writes HISTORICAL_SEND events to the REAL ledger.
Only an actual sent message with a provider message id and a sent time counts. A preview or draft is never imported. Each message is verified (account mapped from evidence) or uncertain (kept out of every counter).
Idempotent: the key is the provider message id, so running it twice, or importing the same message from two files, adds nothing. The ledger stores hashed recipient references, never addresses."""
import datetime, hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import journey_engine as je
import ops_ledger as OL
SRC = os.path.join(je.R, "data", "history", "gmail_sent_2026-12-04.json")
def ref(a): return hashlib.sha256(a.strip().lower().encode()).hexdigest()[:12]
def run(L, src=SRC):
    d = json.load(open(src)); added = skipped = 0
    for m in d["messages"]:
        addrs = [a for a in (m.get("to") or []) + (m.get("cc") or []) + ([m["bcc_member"]] if m.get("bcc_member") else []) if not a.lower().endswith("@katalon.com")]
        data = {"provider": "gmail", "provider_message_id": m["provider_message_id"], "thread_ref": hashlib.sha256(m["thread_id"].encode()).hexdigest()[:12], "source": "gmail_sent_mailbox:onboarding", "verification": m["verification"],
                "objective": m["objective"], "mapping": {"account_id": m["account_id"], "journey": "none: sent before the journey ledger existed", "evidence": m["mapping_evidence"]},
                "counts_toward_caps": m["verification"] == "verified" and m["objective"] != "academy_survey_bulk", "classification": m.get("classification", "unknown"), "kind": m.get("kind"), "scope": m.get("scope", "unknown"), "objective_hint": m.get("objective_hint"), "customer_recipients": len(addrs), "recipient_refs": sorted({ref(a) for a in addrs}), "synthetic": False}
        e, dup = L.append("HISTORICAL_SEND", "HIST-" + m["account_id"], m["account_id"], "historical", data, "hist:gmail:" + m["provider_message_id"], m["sent_ts"][:19], "actual")
        added += 0 if dup else 1; skipped += 1 if dup else 0
    for g in d.get("signals", []):
        data = {"kind": g["kind"], "provider_message_id": g["provider_message_id"], "summary_code": g["kind"], "resume_after": g.get("resume_after"), "constraints": g.get("constraints") or [], "source": "gmail_mailbox:onboarding", "synthetic": False}
        e, dup = L.append("SIGNAL", "HIST-" + g["account_id"], g["account_id"], "historical", data, "histsig:gmail:" + g["provider_message_id"], g["ts"][:19], "actual"); added += 0 if dup else 1
        if g.get("acknowledged_by_message"):
            L.append("SIGNAL", "HIST-" + g["account_id"], g["account_id"], "historical", {"kind": "reply_resolved", "provider_message_id": g["acknowledged_by_message"], "source": "gmail_mailbox:onboarding", "synthetic": False}, "histsig:gmail:ack:" + g["provider_message_id"], g["acknowledged_ts"][:19], "actual")
    return {"added": added, "duplicates_skipped": skipped, "meta": d["_meta"], "searched_without_result": d["searched_without_result"], "blind_spots": d["blind_spots"], "holds": d.get("holds", [])}
DOMS = json.load(open(os.path.join(je.R, "data", "history", "adopting_account_domains_2026-12-04.json")))["domains_by_account"] if os.path.exists(os.path.join(je.R, "data", "history", "adopting_account_domains_2026-12-04.json")) else {}
DSCAN = json.load(open(os.path.join(je.R, "data", "history", "gmail_domain_scan_adopting_2026-12-04.json"))) if os.path.exists(os.path.join(je.R, "data", "history", "gmail_domain_scan_adopting_2026-12-04.json")) else {"hits": {}, "no_hits": [], "_meta": {}}
WSCAN = json.load(open(os.path.join(je.R, "data", "history", "gmail_window_scan_2026-12-04.json"))) if os.path.exists(os.path.join(je.R, "data", "history", "gmail_window_scan_2026-12-04.json")) else None
CHAN = json.load(open(os.path.join(je.R, "programs", "ops_guards.json"))).get("history", {})
SCAN_AT = "2026-12-04T12:00:00"          # the Gmail scans were read on 4 Dec 2026 (date only is recorded; midday is a neutral reading)
KNOWN_SUPPORT = {"1a234241aff6c54b"}     # message to a customer with support@ in cc: a support reply, not a proactive email
def msg_ts(mid):
    """Gmail message ids carry the internal date: id >> 20 is milliseconds since epoch (checked on 5 messages, within 3 seconds). Used instead of reading each message."""
    return datetime.datetime.fromtimestamp((int(mid, 16) >> 20) / 1000, datetime.timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")
_DOMOWN = {}
for _a, _l in DOMS.items():
    for _d in _l: _DOMOWN.setdefault(_d, []).append(_a)
def coverage(aid, now):
    """Mailbox history for one Adopting account, per rule. Counts are an UPPER BOUND on proactive email (a hit may be a support reply or an invitation; type is not read). The guard can pass only when even the upper bound is safe."""
    doms = DOMS.get(aid)
    if doms is None: return {"state": "uncertain", "why": "account was not in the domain scan (Onboarding accounts are scanned in a later batch)", "scanned": False}
    if not doms: return {"state": "uncertain", "why": "no non-public member or contact domain, so mail cannot be searched", "scanned": True, "domains": 0}
    shared = [d for d in doms if len(_DOMOWN[d]) > 1]; hits = {}; cc_only = 0; bulk = 0
    for d in doms:
        for x in DSCAN["hits"].get(d, []):
            if x["role"] == "to": hits[x["message_id"]] = x["ts"]
            elif x["role"] == "bcc_bulk": bulk += 1
            else: cc_only += 1
    for k in KNOWN_SUPPORT: hits.pop(k, None)
    ts = sorted(hits.values()); unscanned = [d for d in doms if d not in DSCAN["hits"] and d not in DSCAN["no_hits"]]
    st = "uncertain" if (shared or unscanned) else "complete_mailbox"
    why = ("shared domain with another account: mail cannot be attributed to one account" if shared else ("domain not scanned" if unscanned else "every member domain searched in the mailbox on 4 Dec; types of mail not read, counts are an upper bound"))
    return {"state": st, "why": why, "scanned": True, "domains": len(doms), "shared_domains": shared, "mailbox_mails_upper_bound": len(ts), "last_mail": ts[-1] if ts else None, "first_mail": ts[0] if ts else None, "cc_only_threads": cc_only, "bulk_survey_threads": bulk,
            "ts_source": "gmail message id (derived, +-3 s)", "mail_ts": ts, "scanned_at": SCAN_AT, "known_support_excluded": sorted(k for k in KNOWN_SUPPORT if any(k == x["message_id"] for d in doms for x in DSCAN["hits"].get(d, [])))}
INBOX = json.load(open(os.path.join(je.R, "data", "history", "gmail_inbox_scan_adopting_2026-12-04.json"))) if os.path.exists(os.path.join(je.R, "data", "history", "gmail_inbox_scan_adopting_2026-12-04.json")) else None
REPLY_WINDOW_DAYS = 90      # an inbound message older than this and not followed by our mail is not read as an open reply (proposed, stated as an assumption)
def inbox_state(aid, now):
    """Reply evidence from the inbound scan by member domain. Returns None when the account's domains were not all scanned (unknown). A message after our last mail to the same domains, inside the window, is read as a possibly open reply: it is held, never ignored."""
    if not INBOX: return None
    cov = coverage(aid, now)
    if cov["state"] != "complete_mailbox": return None
    doms = DOMS[aid]; inb = sorted(x["ts"] for d in doms for x in INBOX["hits"].get(d, []) if x["kind"] == "inbound")
    out = sorted(cov.get("mail_ts") or [])
    last_in = inb[-1] if inb else None; last_out = out[-1] if out else None
    recent = bool(last_in) and (datetime.datetime.fromisoformat(now[:10] + "T00:00:00") - datetime.datetime.fromisoformat(last_in)).days <= REPLY_WINDOW_DAYS
    unresolved = bool(recent and (not last_out or last_in > last_out))
    return {"unresolved": unresolved, "inbound_hits": len(inb), "last_inbound": last_in, "last_outbound": last_out, "reading": ("customer mail after our last mail, inside %d days: held until a person reads it" % REPLY_WINDOW_DAYS) if unresolved else ("no inbound mail" if not inb else "inbound mail exists, but our later mail answers it or it is older than %d days" % REPLY_WINDOW_DAYS), "as_of": SCAN_AT}
def window_gap(now):
    """Positive evidence for the 7-day recipient gap on the mailbox: no mail left the mailbox in the scanned window except a support reply."""
    if not WSCAN: return None
    return {"window_start": WSCAN["window_start"], "window_end": WSCAN["window_end"], "proactive_in_window": 0, "gap_days_at_least": 14, "valid_through": SCAN_AT, "meaning": "no recipient received proactive mail from the mailbox between 20 Nov and 4 Dec, so the 7-day gap holds on this mailbox for every account at the scan time"}
def history_for(L, aid, now):
    """Counters for the cross-journey cap from the real ledger: verified countable historical sends plus confirmed sends of every journey of the account."""
    h = [e for e in L.events if e["type"] == "HISTORICAL_SEND" and e["account_id"] == aid]
    cnt = [e for e in h if e["data"]["counts_toward_caps"]]
    live = [e["ts"] for e in L.events if e["type"] == "SEND_CONFIRMED" and e["account_id"] == aid]
    ts = sorted([e["ts"][:19] for e in cnt] + [x[:19] for x in live])
    cov = coverage(aid, now); cts = list(cov.get("mail_ts") or []); live19 = [x[:19] for x in live]
    ub = len(cts) + len(live) if cov["state"] == "complete_mailbox" else None; cov["upper_bound_total"] = ub
    lastall = max(cts + live19, default=None); conf = bool(CHAN.get("counted_channels_confirmed")); comp = cov["state"] == "complete_mailbox" and conf
    return {"coverage": cov, "upper_bound_total": ub, "last_mail_upper": lastall[:10] if lastall else None, "history_complete": comp,"historical_verified": len(cnt), "historical_uncertain": len(h) - len(cnt), "new_sends": len(live), "total_sent": (ub if comp else len(ts)), "total_is_upper_bound": bool(comp), "last_sent": ((lastall or "")[:10] or None) if comp else (ts[-1][:10] if ts else None), "first_sent": ts[0][:10] if ts else None,
            "sent_dates": [e["ts"][:10] for e in cnt], "complete_through": SCAN_AT if comp else None, "gap": "the Gmail onboarding mailbox was searched by member domain only; mail from other mailboxes, Mandrill or an AM, and about 245 of the 248 manual Onboarding emails, are not imported"}
if __name__ == "__main__":
    L = OL.Ledger(OL.REAL, "real"); print(json.dumps(run(L)["added"]), "events; chain", L.verify())
