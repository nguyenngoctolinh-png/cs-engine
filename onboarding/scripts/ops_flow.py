#!/usr/bin/env python3
"""Decision flow from the Technical Design of 4 Dec 2026 (Linh): three independent assessments (Guard, Recipient, Evidence), one aggregation that applies the rule precedence, arbitration between journeys of one account,
and a recipient-level 7-day gap. Existing components are reused: the legacy decision rules (adopting_advisor.journey_step, journey_transitions) stay the source for progress and limits.

Functional correctness vs execution: the three assessments are pure functions of the same facts and state. They never read each other's output, so the order they run in cannot change the result (tested by running them in all six orders).
They run one after the other. Parallel execution would only save milliseconds here and would add locking risk on the ledger, so it is not introduced.

Early stops: every run evaluates all three assessments, then the aggregation picks the first finding in precedence order as the outcome and records the others as 'also'. An early stop is therefore a property of the aggregation, not of the execution.
Suppress is produced by the Guard (lifecycle or rule suppression) and by the Recipient (opt-out or bounce). The Planner only aggregates; the decision record carries both the outcome and the agent that produced it."""
import hashlib, itertools, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ops_guards as G
import ops_history as H
PRECEDENCE = ["lifecycle_suppression", "case", "reply", "recipients", "freshness", "progress", "limits"]
RANK = {c: i for i, c in enumerate(PRECEDENCE)}
OUT_RANK = {"Suppress": 0, "Close": 1, "Hold": 2}      # tie inside one class: the stronger outcome is reported first
def F(agent, cls, code, outcome, why): return {"agent": agent, "class": cls, "code": code, "outcome": outcome, "why": why}

def guard_assess(st, facts, cur=None):
    """Guard: lifecycle, rule suppression, communication hold, open case, human reply. Positive conditions only: a missing fact is not a finding (the release guards report it as unknown)."""
    out = []
    lc = facts.get("lifecycle") or {}
    if st.get("suppressed"): out.append(F("guard", "lifecycle_suppression", "SUPPRESSED", "Suppress", "suppressed: " + str(st["suppressed"])))
    if lc.get("eligible") is False: out.append(F("guard", "lifecycle_suppression", "LIFECYCLE_NOT_ELIGIBLE", "Suppress", "lifecycle: " + str(lc.get("why", "not eligible"))))
    if cur and cur.get("lifecycle_ok") is False: out.append(F("guard", "lifecycle_suppression", "NO_LONGER_QUALIFIES", "Close", "the account no longer qualifies for this journey"))
    h = facts.get("hold") or {}
    if h.get("listed"):
        d = h.get("detail") or {}; why = "communication hold" + (" (%s, owner %s%s)" % (d["type"].replace("_", " "), d.get("owner", "unknown"), ", expired: awaiting review" if d.get("needs_review") else "") if d.get("type") else "")
        out.append(F("guard", "lifecycle_suppression", "HOLD", "Hold", why))
    if (facts.get("case") or {}).get("needs_katalon"): out.append(F("guard", "case", "CASE_WAITING_FOR_KATALON", "Hold", "an open case waits for Katalon"))
    if st.get("paused") or (facts.get("reply") or {}).get("unresolved"): out.append(F("guard", "reply", "REPLY_UNRESOLVED", "Hold", "an unresolved human reply"))
    return out

def recipient_assess(facts, refs_gap=None):
    """Recipient: plan status, opt-out and bounce. A recipient who received mail less than seven days ago is a limit (recipient-level gap), reported in the limits class."""
    out = []; rc = facts.get("recipient") or {}; sp = facts.get("suppression") or {}
    if sp.get("opted_out") or sp.get("bounced"): out.append(F("recipient", "recipients", "RECIPIENT_SUPPRESSED", "Suppress", "every planned recipient is opted out or bounced" if rc.get("status") != "eligible" else "an opt-out or bounce is recorded"))
    st = rc.get("status")
    if st == "held_for_renewal": out.append(F("recipient", "recipients", "HELD_FOR_RENEWAL", "Hold", "recipients are held while a renewal thread is active"))
    elif st == "no_recipients": out.append(F("recipient", "recipients", "NO_ELIGIBLE_RECIPIENT", "Hold", "no verified recipient"))
    if refs_gap and refs_gap.get("all_recent"): out.append(F("recipient", "limits", "RECIPIENT_GAP", "Hold", "every planned To recipient received a proactive email less than 7 days ago"))
    return out

def evidence_assess(facts, now, mon=None, sent=0):
    """Evidence: freshness and progress. Late or incomplete data is Insufficient Evidence (Hold). Progress comes from the monitor reassessment."""
    out = []; ev = facts.get("evidence") or {}
    if ev.get("as_of") or ev.get("watermark"):
        for k in ("usage_evidence", "recommendation_evidence"):
            s, why, _ = G._src(k, ev if k == "usage_evidence" else dict(ev, watermark=ev.get("rec_watermark", ev.get("watermark"))), now, "readiness")
            if s == "stale": out.append(F("evidence", "freshness", "INSUFFICIENT_EVIDENCE", "Hold", "late data: " + why)); break
    if sent > 0 and mon and mon.get("progress") == "Insufficient Evidence" and mon.get("evidence") == "insufficient":
        out.append(F("evidence", "freshness", "INSUFFICIENT_EVIDENCE", "Hold", "no newer evidence than the last recommendation"))   # before the first email there is nothing to assess
    return out

LEGACY_CLASS = {"CLOSED": "lifecycle_suppression", "SUPPRESSED": "lifecycle_suppression", "UNCONFIRMED_SEND": "lifecycle_suppression", "DEADLINE_28D": "limits", "NO_RECOMMENDATION": "progress", "GAP_TYPE_CHANGED": "progress",
                "EXIT": "progress", "STOP_REROUTE": "lifecycle_suppression", "STOP_RECOMMENDATION": "progress", "PAUSE_OUTREACH": "reply", "WAIT_RESPECT_LATER": "limits", "HOLD": "case", "BLOCK_CROSS_JOURNEY_CAP": "limits",
                "CLOSE_MAX": "limits", "WAIT_MIN_GAP": "limits", "HOLD_INSUFFICIENT_EVIDENCE": "freshness", "REASSESS_NO_AUTO_FOLLOWUP": "progress", "T02": "lifecycle_suppression", "T03": "reply", "T04": "case", "T05": "limits", "T07": "limits",
                "T08": "limits", "T10": "limits", "HISTORY_NO_BASELINE": "progress"}
def legacy_finding(decision, rule, reason):
    if decision == "Send": return None
    return F("planner", LEGACY_CLASS.get(rule, "progress"), rule, decision, reason)

def aggregate(findings, legacy):
    """Precedence: lifecycle and suppression, case, reply, recipients, freshness, progress, limits. The first finding in that order is the outcome. Close from a state rule (closed, unconfirmed) is never delayed by a Hold.
    Returns None when nothing was found (the legacy decision stands, including Send)."""
    allf = list(findings) + ([legacy] if legacy else [])
    if not allf: return None
    allf.sort(key=lambda f: (RANK[f["class"]], OUT_RANK[f["outcome"]]))
    p = allf[0]
    return {"primary": p, "also": allf[1:], "precedence": PRECEDENCE, "outcome": p["outcome"], "agents": sorted({f["agent"] for f in allf}),
            "execution": "assessments are independent pure functions evaluated one after the other; precedence is applied after all of them returned"}

def resolve(st, facts, cur, now, mon, legacy_decision, legacy_rule, legacy_reason, refs_gap=None, arbitration=None):
    """Returns (decision, rule, reason, trace). The legacy decision is overridden only when an assessment found a condition ranked before it in the precedence order. Everything found is kept in the trace."""
    fs = guard_assess(st, facts, cur) + recipient_assess(facts, refs_gap) + evidence_assess(facts, now, mon, (st.get("counters") or {}).get("sent", 0)) + ([arbitration] if arbitration else [])
    lg = legacy_finding(legacy_decision, legacy_rule, legacy_reason)
    if legacy_rule in ("CLOSED", "UNCONFIRMED_SEND", "SUPPRESSED"):      # state rules stay first: they describe the journey, not the situation
        fs_ = [f for f in fs]; tr = aggregate([], lg); tr["also"] = fs_; return legacy_decision, legacy_rule, legacy_reason, tr
    tr = aggregate(fs, lg)
    if tr is None: return legacy_decision, legacy_rule, legacy_reason, None
    p = tr["primary"]
    if p is lg or (lg and (p["code"] == lg["code"] or (p["class"] == lg["class"] and p["outcome"] == lg["outcome"]))): return legacy_decision, legacy_rule, legacy_reason, tr   # same rank and outcome: the accepted legacy rule code stays
    if legacy_decision == "Close" and p["outcome"] == "Hold" and RANK[p["class"]] >= RANK["case"] and legacy_rule in ("EXIT",):   # Operating reached: closing is always right
        return legacy_decision, legacy_rule, legacy_reason, tr
    return p["outcome"], p["code"], p["why"], tr

def independence(st, facts, cur, now, mon):
    """The three assessments give the same findings in every order (they do not read each other)."""
    fns = {"guard": lambda: guard_assess(st, facts, cur), "recipient": lambda: recipient_assess(facts), "evidence": lambda: evidence_assess(facts, now, mon, (st.get("counters") or {}).get("sent", 0))}
    seen = set()
    for perm in itertools.permutations(fns):
        res = {k: fns[k]() for k in perm}
        agg = aggregate(sum((res[k] for k in ("guard", "recipient", "evidence")), []), None)
        seen.add(json.dumps(agg, sort_keys=True))
    return len(seen) == 1

# ---- recipient-level 7-day gap -------------------------------------------------------------
def refs_of(plan):
    """Hashed references of the planned recipients (the same hash the history import uses). Addresses never leave the plan."""
    if not plan: return {"to": [], "cc": []}
    return {"to": sorted({H.ref(a) for a in plan.get("to") or []}), "cc": sorted({H.ref(a) for a in plan.get("cc") or []})}
def recipient_last_sent(L):
    """Last proactive send per recipient reference over the whole ledger and every account (a person can sit in two accounts)."""
    last = {}
    for e in L.events:
        if e["type"] in ("HISTORICAL_SEND", "SEND_CONFIRMED"):
            # a send with an uncertain ACCOUNT still reached that person: the recipient gap counts it (only a bulk survey is not proactive mail)
            if e["type"] == "HISTORICAL_SEND" and e["data"].get("objective") == "academy_survey_bulk": continue
            for r in e["data"].get("recipient_refs") or []:
                if r not in last or e["ts"][:19] > last[r]: last[r] = e["ts"][:19]
    return last
def recipient_gap(L, plan, now, min_days=7):
    refs = refs_of(plan); last = recipient_last_sent(L); recent = {}
    for r in refs["to"] + refs["cc"]:
        if r in last and (G.T(now) - G.T(last[r])).total_seconds() < min_days * 86400: recent[r] = last[r][:10]
    to_recent = [r for r in refs["to"] if r in recent]
    return {"to": len(refs["to"]), "cc": len(refs["cc"]), "recent": len(recent), "all_recent": bool(refs["to"]) and len(to_recent) == len(refs["to"]), "partly_recent": bool(to_recent) and len(to_recent) < len(refs["to"]),
            "mailbox_window": H.window_gap(now), "rule": "a recipient who received a proactive email less than %d days ago is not written to again; if every To recipient is recent the journey holds" % min_days}

# ---- arbitration between journeys of one account -------------------------------------------
def arbitrate(L, aid, jid, stage=None):
    """One leading journey per account. Account-level journeys beat individual ones: a New Account journey leads when the account is Not Started or Onboarding; an Adopting MEMBER_GAP (account-level gap)
    leads over an ACTIVITY_GAP (feature-level) one. A non-leading journey does not send; it holds with ARBITRATION_NOT_LEAD and is reconsidered when the lead closes. Returns a finding or None."""
    opened = []
    for j in L.journeys():
        o = L.ev(j, "JOURNEY_OPENED")
        if not o or o[0]["account_id"] != aid or o[0]["family"] == "historical": continue
        if L.ev(j, "JOURNEY_CLOSED"): continue
        opened.append((j, o[0]["family"], o[0]["data"].get("gap_type"), o[0]["ts"]))
    if len(opened) < 2: return None
    def key(x):
        j, fam, gap, ts = x
        stage_match = 0 if ((stage in ("NOT_STARTED", "ONBOARDING") and fam == "onboarding") or (stage == "ADOPTING" and fam == "adopting") or stage is None) else 1
        level = 0 if (fam == "onboarding" or gap in ("MEMBER_GAP", "BOTH_MISSING")) else 1
        return (stage_match, level, ts, j)
    lead = sorted(opened, key=key)[0][0]
    if lead == jid: return None
    return F("planner", "limits", "ARBITRATION_NOT_LEAD", "Hold", "another journey of this account leads (%s); this one waits until it closes" % lead)
