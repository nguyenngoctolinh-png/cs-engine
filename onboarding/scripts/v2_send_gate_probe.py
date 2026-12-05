#!/usr/bin/env python3
"""Synthetic probes of the existing send gate for the v2 acceptance scenarios (AC16 deadline, AC25 no production release).
Kept outside the strategy_*.py files because check_strategy.py forbids any call to the delivery function inside the strategy engine. The probes use a private synthetic ledger or a temporary ledger and never the real one."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ops_engine as E, ops_ledger as OL


def synthetic_first_send(L, jid, comm_id, now):
    """A guard-free synthetic send in a synthetic ledger; returns the result word."""
    res, _ = E.send(L, jid, comm_id, [], now, "shadow", None, lambda c: (True, "SYN"))
    return res


def real_scope_blocked(now):
    """A real-scope ledger in a temporary file: shadow mode and no authorization must block the send and confirm nothing."""
    LR = OL.Ledger(os.path.join(tempfile.mkdtemp(), "real_like.jsonl"), "real")
    jr = LR.open_journey("SYN", "adopting", "Adopting", "syn2:AC25", "scan", "x", False, now, "MEMBER_GAP")[0]
    LR.append("COMMUNICATION_PLANNED", jr, "SYN", "adopting", {"comm_id": "C25", "seq_no": 1, "type": "initial", "objective": "x", "rec_id": "x", "locale": "en"}, "plan:C25", now)
    res, why = E.send(LR, jr, "C25", [], now, "shadow", None, lambda c: (True, "X"))
    return res, why, [e for e in LR.events if e["type"] == "SEND_CONFIRMED"]
