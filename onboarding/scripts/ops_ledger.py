#!/usr/bin/env python3
"""Shared operational ledger for Onboarding and Adopting journeys (Linh, 4 Dec 2026). One append-only, hash-chained JSON-lines file per scope.
Scope 'real' holds actual operational history (shadow decisions are real decisions; no email was sent). Scope 'synthetic' holds test scenarios and can never be mixed with the real file.
A rendered email is the event COMMUNICATION_RENDERED and never counts as sent: counters come only from SEND_CONFIRMED (or a reconciled delivery).
Sending is two-phase (SEND_INTENT, then SEND_CONFIRMED or SEND_FAILED), so a crash between the two is visible after a restart and is never resent automatically.
The ledger stores identifiers, codes, counters, hashes and timestamps only: no email body, recipient address or personal name (journey_engine.lint)."""
import contextlib, datetime, fcntl, hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import journey_engine as je
OPS = os.path.join(je.R, "out", "operational")
REAL = os.path.join(OPS, "ledger.jsonl"); SYN = os.path.join(OPS, "ledger_synthetic.jsonl")
TYPES = {"JOURNEY_OPENED", "TRIGGER_DUPLICATE", "RECOMMENDATION_RECORDED", "COMMUNICATION_PLANNED", "COMMUNICATION_RENDERED", "DECISION", "SEND_INTENT", "SEND_CONFIRMED", "SEND_FAILED", "SEND_BLOCKED",
         "SEND_RECONCILED", "HISTORICAL_SEND", "SUPPRESSED", "SIGNAL", "OUTCOME_OBSERVED", "DEADLINE_SET", "JOURNEY_CLOSED", "MONITOR_WAKE", "STRATEGY_DECISION"}
class LedgerError(Exception): pass
def _h(e): return hashlib.sha256(json.dumps({k: v for k, v in e.items() if k != "hash"}, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
def now_iso(): return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")   # UTC, like the source timestamps

class Ledger:
    def __init__(self, path, scope):
        if scope not in ("real", "synthetic"): raise LedgerError("scope")
        self.path, self.scope, self.events, self.keys, self.repaired = path, scope, [], {}, False
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if not os.path.exists(path): open(path, "ab").close()
        with self.lock(): pass   # the first read happens under the lock, so a partial line is never mistaken for a crash while another process is writing
    @contextlib.contextmanager
    def lock(self):
        """Cross-process exclusive lock: re-reads the file inside the lock so two processes can never both reserve the same communication."""
        if getattr(self, "_depth", 0):
            self._depth += 1
            try: yield
            finally: self._depth -= 1
            return
        fh = open(self.path + ".lock", "a"); fcntl.flock(fh, fcntl.LOCK_EX); self._depth = 1
        try:
            if os.path.getsize(self.path) != getattr(self, "_size", -1):   # reload only when another process wrote
                self.events, self.keys, self.repaired = [], {}, False; self._load()
            yield
        finally:
            self._depth = 0; fcntl.flock(fh, fcntl.LOCK_UN); fh.close()
    def _load(self):
        raw = open(self.path, "rb").read(); parts = raw.split(b"\n"); prev = "0" * 64; good = 0
        for i, line in enumerate(parts):
            if i == len(parts) - 1:
                if line: self.repaired = True   # a partial last line is an interrupted write: dropped, never trusted
                break
            try: e = json.loads(line)
            except ValueError: raise LedgerError("integrity: unreadable line %d" % (i + 1))
            if e["prev"] != prev or _h(e) != e["hash"]: raise LedgerError("integrity: chain broken at seq %s" % e.get("seq"))
            if e["origin"] != self.scope: raise LedgerError("integrity: %s event in the %s ledger" % (e["origin"], self.scope))
            self.events.append(e); self.keys[e["key"]] = e; prev = e["hash"]; good += len(line) + 1
        if self.repaired: open(self.path, "r+b").truncate(good)
        self._size = os.path.getsize(self.path)
    def verify(self):
        prev = "0" * 64
        for e in self.events:
            if e["prev"] != prev or _h(e) != e["hash"]: return False
            prev = e["hash"]
        return True
    def append(self, etype, jid, aid, family, data, key, ts=None, ts_kind=None):
        with self.lock(): return self._append(etype, jid, aid, family, data, key, ts, ts_kind)
    def _append(self, etype, jid, aid, family, data, key, ts=None, ts_kind=None):
        if etype not in TYPES: raise LedgerError("unknown event type " + etype)
        if key in self.keys: return self.keys[key], True
        if data.get("synthetic", False) != (self.scope == "synthetic"): raise LedgerError("a %s event cannot enter the %s ledger" % ("synthetic" if data.get("synthetic") else "real", self.scope))
        if etype == "HISTORICAL_SEND" and (self.scope != "real" or not data.get("provider_message_id") or not data.get("verification")): raise LedgerError("a historical send needs the real ledger, a provider message id and a verification state")
        if etype == "SEND_CONFIRMED" and self.scope == "real" and not (data.get("authorization_id") and data.get("mode") == "production"): raise LedgerError("a real send needs production mode and an authorization id")
        bad = je.lint(data)
        if bad: raise LedgerError("privacy lint: %s" % bad[:2])
        if etype == "RECOMMENDATION_RECORDED" and data.get("supersedes") and not any(x["type"] == "RECOMMENDATION_RECORDED" and x["journey_id"] == jid and x["data"]["rec_id"] == data["supersedes"] for x in self.events):
            raise LedgerError("supersedes a record that is not persisted: %s" % data["supersedes"])
        e = {"seq": len(self.events) + 1, "key": key, "origin": self.scope, "type": etype, "journey_id": jid, "account_id": aid, "family": family,
             "ts_kind": ts_kind or ("actual" if self.scope == "real" else "simulated"), "ts": ts or now_iso(), "data": data, "prev": self.events[-1]["hash"] if self.events else "0" * 64}
        e["hash"] = _h(e)
        with open(self.path, "ab") as f: f.write((json.dumps(e, ensure_ascii=False) + "\n").encode()); f.flush(); os.fsync(f.fileno())
        self._size = os.path.getsize(self.path)
        self.events.append(e); self.keys[key] = e
        return e, False
    def ev(self, jid, *types): return [e for e in self.events if e["journey_id"] == jid and (not types or e["type"] in types)]
    def journeys(self): return list(dict.fromkeys(e["journey_id"] for e in self.events))
    def find_trigger(self, key):
        for e in self.events:
            if e["type"] == "JOURNEY_OPENED" and e["data"]["trigger"]["key"] == key: return e["journey_id"]
    # ---- folded state
    def state(self, jid):
        s = {"journey_id": jid, "account_id": None, "family": None, "journey_type": None, "trigger": None, "closed": False, "close_reason": None, "deadline": None, "deadline_basis": None, "recs": {}, "active_rec": None,
             "comms": {}, "decisions": [], "outcomes": [], "suppressed": None, "paused": False, "duplicates": 0, "events": 0, "signals": [], "historical": [], "strategy": []}
        for e in self.ev(jid):
            d = e["data"]; t = e["type"]; s["events"] += 1; s["account_id"] = e["account_id"]; s["family"] = e["family"]
            if t == "JOURNEY_OPENED": s["journey_type"] = d["journey_type"]; s["trigger"] = d["trigger"]
            elif t == "TRIGGER_DUPLICATE": s["duplicates"] += 1
            elif t == "RECOMMENDATION_RECORDED":
                if d.get("supersedes"):
                    if d["supersedes"] not in s["recs"]: raise LedgerError("supersedes a record that is not persisted: %s" % d["supersedes"])
                    s["recs"][d["supersedes"]]["status"] = "superseded"; s["recs"][d["supersedes"]]["superseded_by"] = d["rec_id"]
                    for c in s["comms"].values():
                        if c["rec_id"] == d["supersedes"] and c["status"] in ("planned", "rendered"): c["status"] = "void_superseded"
                s["recs"][d["rec_id"]] = {"rec_id": d["rec_id"], "version": d["version"], "supersedes": d.get("supersedes"), "kind": d.get("kind"), "gap_type": d.get("gap_type"), "status": "active", "evidence": d["evidence"], "expected_behavior": d.get("expected_behavior"), "ts": e["ts"]}
                s["active_rec"] = d["rec_id"]
            elif t == "COMMUNICATION_PLANNED": s["comms"][d["comm_id"]] = {"comm_id": d["comm_id"], "seq_no": d["seq_no"], "type": d["type"], "objective": d["objective"], "rec_id": d["rec_id"], "locale": d["locale"], "status": "planned", "attempts": 0, "rendered": False, "sent_ts": None}
            elif t == "COMMUNICATION_RENDERED": s["comms"][d["comm_id"]]["rendered"] = True; s["comms"][d["comm_id"]]["content_hash"] = d["content_hash"]; s["comms"][d["comm_id"]]["status"] = s["comms"][d["comm_id"]]["status"] if s["comms"][d["comm_id"]]["status"] != "planned" else "rendered"
            elif t == "SEND_INTENT": c = s["comms"][d["comm_id"]]; c["status"] = "send_intent"; c["attempts"] += 1
            elif t == "SEND_CONFIRMED": c = s["comms"][d["comm_id"]]; c["status"] = "sent"; c["sent_ts"] = e["ts"]
            elif t == "SEND_FAILED": s["comms"][d["comm_id"]]["status"] = "failed"; s["comms"][d["comm_id"]]["failure"] = d["reason"]
            elif t == "SEND_BLOCKED": s["comms"][d["comm_id"]]["blocked"] = d["reasons"]
            elif t == "SEND_RECONCILED":
                c = s["comms"][d["comm_id"]]
                if d["outcome"] == "delivered": c["status"] = "sent"; c["sent_ts"] = e["ts"]
                else: c["status"] = "rendered" if c["rendered"] else "planned"
            elif t == "HISTORICAL_SEND": s["historical"].append({"provider_message_id": d["provider_message_id"], "sent_ts": e["ts"], "verification": d["verification"], "objective": d.get("objective"), "recipients": d.get("recipient_count")})
            elif t == "SUPPRESSED": s["suppressed"] = d["reason"]
            elif t == "SIGNAL":
                s["signals"].append(d)
                if d["kind"] == "human_reply": s["paused"] = True
                if d["kind"] == "reply_resolved": s["paused"] = False
            elif t == "DECISION": s["decisions"].append({"decision": d["decision"], "intended": d.get("intended"), "rule": d["rule"], "reason": d["reason"], "comm_id": d.get("comm_id"), "ts": e["ts"], "guards": d.get("guards")})
            elif t == "OUTCOME_OBSERVED": s["outcomes"].append(d)
            elif t == "DEADLINE_SET": s["deadline"] = d["deadline"]; s["deadline_basis"] = d["basis"]
            elif t == "JOURNEY_CLOSED": s["closed"] = True; s["close_reason"] = d["reason"]
            elif t == "STRATEGY_DECISION": s["strategy"].append({"rec_id": d.get("rec_id"), "version": d["version"], "supersedes": d.get("supersedes"), "strategy": d.get("strategy"), "entry_step": d.get("entry_step"), "outcome": d["outcome"], "mode": d.get("mode"), "progression": d.get("progression"), "digest": d["digest"], "ts": e["ts"]})
        sent = sorted([c for c in s["comms"].values() if c["status"] == "sent"], key=lambda c: c["seq_no"])
        s["counters"] = {"sent": len(sent), "total_proactive": len(sent), "consecutive_followups": sum(1 for c in sent if c["type"].startswith("FU")), "rendered_not_sent": sum(1 for c in s["comms"].values() if c["rendered"] and c["status"] != "sent"), "last_sent_ts": sent[-1]["sent_ts"] if sent else None, "historical_sent": sum(1 for h in s["historical"] if h["verification"] == "verified")}
        s["unconfirmed"] = [c["comm_id"] for c in s["comms"].values() if c["status"] == "send_intent"]
        return s
    # ---- journey operations
    def open_journey(self, aid, family, journey_type, trigger_key, trigger_kind, trigger_id, synthetic, ts=None, gap_type=None):
        jid = self.find_trigger(trigger_key)
        if jid:
            n = len(self.ev(jid, "TRIGGER_DUPLICATE")) + 1
            self.append("TRIGGER_DUPLICATE", jid, aid, family, {"trigger_key": trigger_key, "synthetic": synthetic}, "dup:%s:%d" % (trigger_key, n), ts); return jid, False
        jid = "JN-" + hashlib.sha256((family + ":" + trigger_key).encode()).hexdigest()[:12]
        self.append("JOURNEY_OPENED", jid, aid, family, {"journey_type": journey_type, "gap_type": gap_type, "trigger": {"kind": trigger_kind, "id": trigger_id, "key": trigger_key}, "synthetic": synthetic}, "open:" + trigger_key, ts); return jid, True
    def intent(self, jid, comm_id, synthetic, ts=None):
        with self.lock():   # atomic reservation: the check and the write happen under one cross-process lock
            c = self.state(jid)["comms"][comm_id]; first = self.ev(jid)[0]
            if c["status"] in ("send_intent", "sent"): raise LedgerError("duplicate send refused for %s (status %s)" % (comm_id, c["status"]))
            return self._intent(jid, comm_id, synthetic, ts, c, first)
    def reconcile(self, jid, comm_id, lookup, synthetic, ts=None):
        """Resolve an unconfirmed send intent from the provider. lookup(comm_id) returns ('delivered', ref) | ('not_delivered', None) | ('unknown', None); unknown leaves the intent open and blocks resending."""
        with self.lock():
            c = self.state(jid)["comms"][comm_id]; first = self.ev(jid)[0]
            if c["status"] != "send_intent": return "nothing_to_reconcile"
            res, ref = lookup(comm_id)
            if res == "unknown": return "unknown"
            self._append("SEND_RECONCILED", jid, first["account_id"], first["family"], {"comm_id": comm_id, "outcome": res, "provider_ref": ref, "synthetic": synthetic}, "reconcile:%s:%d" % (comm_id, c["attempts"]), ts)
            return res
    def _intent(self, jid, comm_id, synthetic, ts, c, first):
        return self._append("SEND_INTENT", jid, first["account_id"], first["family"], {"comm_id": comm_id, "attempt": c["attempts"] + 1, "synthetic": synthetic}, "intent:%s:%d" % (comm_id, c["attempts"] + 1), ts)[0]
