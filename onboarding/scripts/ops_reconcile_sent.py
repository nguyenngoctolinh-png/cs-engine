#!/usr/bin/env python3
"""Reconcile Gmail Sent history into the shared operational ledger (Linh, 4 Dec 2026). Read-only on Gmail; shadow mode, nothing is sent.
Input (local, gitignored): data/history/_gmail_sent_raw_<date>.py, the sent messages read through the Gmail connector (message id, thread id, To, CC, subject).
Steps: (1) derive the sent time from the Gmail message id (checked against the thread id and a plausible range); (2) map recipients to an account by exact member address in data/account_profile.json
(verified only when every matched address belongs to ONE account; a public mail domain or no match is uncertain); (3) classify: M1-M4 / FU1-FU3 only when evidence proves it, never from a subject alone, so every
history send stays 'unknown' type and keeps an objective_hint; (4) write data/history/gmail_sent_<date>.json and import it with ops_history.run (idempotent by provider message id, so reruns and the rows
already in the ledger are not duplicated); (5) derive the UI projection data/actions.json and data/history_coverage.json FROM THE LEDGER. The ledger stays the source of truth; both files are rebuilt, never edited."""
import collections, datetime, importlib.util, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import journey_engine as je
import ops_ledger as OL
import ops_history as H
DATE = "2026-12-04"
HIST = os.path.join(je.R, "data", "history")
PUBLIC = {"gmail.com", "hotmail.com", "outlook.com", "yahoo.com", "qq.com", "163.com", "icloud.com", "live.com"}
def msg_ts(mid):
    return datetime.datetime.fromtimestamp((int(mid, 16) >> 20) / 1000, datetime.timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")
def hint(subject):
    """Objective hint from the subject against known template wording (programs/model.json milestone 2 'send results to True Platform', milestone 4 schedule). A HINT, never a classification."""
    s = subject.lower()
    for pat, h in (("starter path", "program_welcome"), ("first steps", "program_welcome"), ("primeros pasos", "program_welcome"), ("bring your studio results", "milestone_2_connect_studio_results"), ("lleven sus resultados", "milestone_2_connect_studio_results"),
                   ("run on a schedule", "milestone_4_schedule_runs"), ("schedule your runs", "milestone_4_schedule_runs"), ("package at a glance", "program_overview"), ("look back", "adopting_usage_review"), ("this year", "adopting_usage_review"),
                   ("license assignment", "seat_access_license_assignment"), ("quick wins", "usage_highlights"), ("how can we support", "checkin"), ("checking in", "checkin"), ("anything i can help", "checkin")):
        if pat in s: return h
    return "unclassified"
def load_raw():
    sp = importlib.util.spec_from_file_location("raw", os.path.join(HIST, "_gmail_sent_raw_%s.py" % DATE)); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m.R
def member_index():
    prof = json.load(open(os.path.join(je.R, "data", "account_profile.json"))); by = collections.defaultdict(set)
    for aid, p in prof.items():
        if aid.startswith("_") or not isinstance(p, dict): continue
        for mb in [m for m in (p.get("members") or []) if isinstance(m, dict)]:
            if mb.get("email"): by[mb["email"].strip().lower()].add(aid)
    return by
def domain_index(idx):
    """Non-public domain -> accounts that own a member address on it. Used only to name a CANDIDATE account for an uncertain send; never counted."""
    dom = collections.defaultdict(set)
    for a, ids in idx.items():
        d = a.split("@")[1]
        if d not in PUBLIC and not d.endswith("katalon.com"): dom[d] |= ids
    return dom
def build():
    raw = load_raw(); idx = member_index(); dom = domain_index(idx); msgs, excluded, seen = [], [], set()
    for mid, tid, to, cc, subj in raw:
        if mid in seen: continue
        seen.add(mid); ts = msg_ts(mid); tts = msg_ts(tid)
        if not ("2026-01-01" <= ts[:10] <= DATE) or tts > ts: raise SystemExit("implausible id %s" % mid)
        addrs = [a.lower() for a in to + cc if not a.lower().endswith("@katalon.com")]
        if subj == "Test" or not addrs: excluded.append({"provider_message_id": mid, "why": "internal test message, not a customer send"}); continue
        accts = collections.Counter(); unmatched = 0; pub = 0; cand = []
        for a in addrs:
            d = a.split("@")[1]
            if a in idx:
                for x in idx[a]: accts[x] += 1
            else: unmatched += 1; pub += d in PUBLIC
        ids = sorted(accts); hit = len([a for a in addrs if a in idx])
        if len(ids) == 1 and hit >= 1: ver, aid, ev = "verified", ids[0], "%d of %d recipient addresses are members of account %s (exact address match in the account profile)%s" % (hit, len(addrs), ids[0], "; %d address(es) not in the profile" % unmatched if unmatched else "")
        elif len(ids) > 1: ver, aid, ev = "uncertain", "unmapped", "recipient addresses match %d accounts (%s): one email cannot be attributed to one account" % (len(ids), ",".join(ids))
        else:
            cand = sorted({x for a in addrs for x in dom.get(a.split("@")[1], ())})
            ver, aid, ev = "uncertain", "unmapped", "no recipient address is a known member of an account%s%s" % (" (public mail domain)" if pub else "", "; candidate account %s by a domain only one account uses (not counted)" % cand[0] if len(cand) == 1 else ("; domain shared by %d accounts" % len(cand) if len(cand) > 1 else "; domain unknown to every account"))
        h = hint(subj); seat = h == "seat_access_license_assignment" and len(addrs) == 1
        msgs.append({"provider_message_id": mid, "thread_id": tid, "to": to, "cc": cc, "sent_ts": ts, "sent_ts_source": "gmail message id (derived, +-3 s)", "verification": ver, "account_id": aid, "mapping_evidence": ev,
                     "objective": "individual_seat" if seat else ("account_level" if len(addrs) > 1 else "single_recipient"), "objective_hint": h, "classification": "unknown", "kind": None,
                     "scope": "individual_seat" if seat else ("account_level" if len(addrs) > 1 else "unknown"),
                     "classification_why": "type (M1-M4 / FU1-FU3) not provable: no journey record exists for a pre-ledger send and a subject alone is not evidence", "recipient_count": len(addrs), "candidate_account_id": cand[0] if (ver == "uncertain" and len(cand) == 1) else None})
    # thread order: two messages in one thread are kept as two sends; the order is evidence recorded for a person, not a type
    th = collections.defaultdict(list)
    for m in msgs: th[m["thread_id"]].append(m["provider_message_id"])
    for m in msgs: m["messages_in_thread_seen"] = len(th[m["thread_id"]])
    meta = {"source": "Gmail connector, read-only, mailbox of the onboarding sender", "read_on": DATE, "sent_mail_window": {"first": min(m["sent_ts"] for m in msgs)[:10], "last": max(m["sent_ts"] for m in msgs)[:10]},
            "queries": ["in:sent -to:katalon.com (windows before 2026/09/27, 09/27-10/09, 10/09-10/14, after 10/14)"], "resultCountEstimate_sum": 7 + 24 + 34 + 3, "messages_reconciled": len(msgs), "excluded": excluded,
            "note": "Gmail returns no page token here; coverage was taken by date windows and checked against each window's resultCountEstimate"}
    out = {"_meta": meta, "messages": msgs, "signals": [], "searched_without_result": [], "holds": [],
           "blind_spots": ["No external sent mail exists in this mailbox after 2026-10-23. Sends after that date came from another mailbox, Mandrill or an AM, or were not sent: none is visible to any authorized source",
                           "Only the connected mailbox was searched. Account Manager mail, Mandrill campaigns and support-tool replies are not visible", "Customer replies were not read (out of scope here)"]}
    json.dump(out, open(os.path.join(HIST, "gmail_sent_%s.json" % DATE), "w"), indent=1, ensure_ascii=False); return out
def projection(L):
    """UI projection derived from the ledger. Never the source: rebuilt on every run."""
    by = collections.defaultdict(list); unmapped = []
    for e in L.events:
        if e["type"] != "HISTORICAL_SEND": continue
        d = e["data"]
        if d["verification"] == "verified": by[e["account_id"]].append({"date": e["ts"][:10], "kind": d.get("kind") or "SENT", "scope": d.get("scope"), "mid": d["provider_message_id"]})
        else: unmapped.append(d["provider_message_id"])
    for v in by.values(): v.sort(key=lambda x: (x["date"], x["mid"]))
    return by, unmapped
def run():
    out = build(); L = OL.Ledger(OL.REAL, "real"); res = H.run(L, os.path.join(HIST, "gmail_sent_%s.json" % DATE)); by, unm = projection(L)
    last = out["_meta"]["sent_mail_window"]["last"]
    acts = {a: [{"date": x["date"], "kind": x["kind"]} for x in v] for a, v in by.items()}
    json.dump(acts, open(os.path.join(je.R, "data", "actions.json"), "w"), indent=1)
    cands = sorted({m["candidate_account_id"] for m in out["messages"] if m.get("candidate_account_id")})
    cov = {"_meta": {"derived_from": "out/operational/ledger.jsonl (HISTORICAL_SEND) and programs/ops_guards.json history", "rule": "verified absence needs every counted channel confirmed and the window covered; until then an account with no send is 'incomplete', never 'not emailed'",
                     "counted_channels_confirmed": bool(H.CHAN.get("counted_channels_confirmed")), "mailbox_window": out["_meta"]["sent_mail_window"], "blind_spots": out["blind_spots"], "built_at": OL.now_iso()},
           "accounts_with_verified_sends": len(by), "verified_absence_accounts": [], "candidate_accounts_uncounted": cands, "mapped_unverified_messages": len(unm)}
    json.dump(cov, open(os.path.join(je.R, "data", "history_coverage.json"), "w"), indent=1)
    return {"ledger": res["added"], "duplicates": res["duplicates_skipped"], "verified_accounts": len(by), "verified_msgs": sum(len(v) for v in by.values()), "uncertain": len(unm), "chain_ok": L.verify(), "window": out["_meta"]["sent_mail_window"]}
if __name__ == "__main__": print(json.dumps(run(), indent=1))
