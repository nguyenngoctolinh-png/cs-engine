#!/usr/bin/env python3
"""Outcome monitor (Linh, 4 Dec 2026): reassessment before every subsequent communication. Pure function of a baseline snapshot (stored when the recommendation was made) and a current snapshot.
No causality is claimed: an observation after a recommendation is a temporal association, never proof that the email caused it.
Snapshot (aggregate counts only; no individual usage or identity enters the ledger):
  as_of, watermark, licensed, need (users needed for Operating), watu, member_cohort {qualified, near, zero} (cohorts fixed at the baseline), qualified_actions (counted actions by baseline-qualified members),
  participants_from_gap (baseline near-active or zero-action members with at least one counted action since the baseline), newly_qualified (baseline non-qualified members now at the mark),
  feature_used (Activity Gap: the recommended feature's observable signal), operating (both conditions met), gap_type, feature_prereq_ok, lifecycle_ok, reply_open, case_waiting, hold_listed"""
def reassess(base, cur, rec):
    """rec: {kind, gap_type, action}. Returns the six checks plus a class and the facts used. Missing evidence is never read as inactivity."""
    r = {"facts": [], "causality": "not claimed: an observation after a recommendation is not shown to be caused by it"}
    if not cur or not base:
        return dict(r, evidence="insufficient", progress="Insufficient Evidence", performed_action="unknown", behavior_changed="unknown", gap_open="unknown", relevant="unknown", reached_operating="unknown", intervention=None,
                    klass="not_assessable", summary="No later snapshot exists, so nothing can be assessed. The baseline is recorded and nothing is assumed.")
    adv = cur.get("watermark") is not None and base.get("watermark") is not None and cur["watermark"] > base["watermark"]
    if not adv: return dict(r, evidence="insufficient", progress="Insufficient Evidence", performed_action="unknown", behavior_changed="unknown", gap_open="unknown", relevant="unknown", reached_operating="unknown",
                            intervention=None, klass="stale_evidence", summary="The evidence watermark did not advance since the recommendation: missing evidence is not inactivity.")
    interv = [k for k, lab in (("reply_open", "an unresolved reply"), ("case_waiting", "a case waiting for Katalon"), ("hold_listed", "a communication hold")) if cur.get(k)]
    out = dict(r, evidence="sufficient", intervention=interv or None)
    out["reached_operating"] = bool(cur.get("operating"))
    out["gap_open"] = not cur.get("operating")
    if rec["gap_type"] == "MEMBER_GAP":
        new_p = cur.get("participants_from_gap") or 0; nq = cur.get("newly_qualified") or 0
        qa = (cur.get("qualified_actions") or 0) - (base.get("qualified_actions") or 0)
        out["facts"] = ["members from the gap cohort with new counted actions: %d" % new_p, "members newly at the mark: %d" % nq, "added counted actions by already-qualified members: %d" % max(qa, 0)]
        if new_p > 0 or nq > 0: out["performed_action"] = True; out["behavior_changed"] = True; out["klass"] = "meaningful_participation"; out["progress"] = "Progressing"; out["summary"] = "Members who could help close the gap took part (%d), %d reached the mark." % (new_p, nq)
        elif qa > 0: out["performed_action"] = False; out["behavior_changed"] = False; out["klass"] = "qualified_activity_only"; out["progress"] = "Stalled"; out["summary"] = "Only members who already met the mark were more active. That is not participation from the members the gap needs, so it is not counted as adoption."
        else: out["performed_action"] = False; out["behavior_changed"] = False; out["klass"] = "no_change"; out["progress"] = "Stalled"; out["summary"] = "No change among the members the gap needs."
    else:
        used = cur.get("feature_used"); out["facts"] = ["recommended feature signal: %s" % used]
        if used is True: out["performed_action"] = True; out["behavior_changed"] = True; out["klass"] = "recommendation_adopted"; out["progress"] = "Progressing"; out["summary"] = "The recommended feature shows in use. Operating achievement is judged separately."
        elif used is None: out["performed_action"] = "unknown"; out["behavior_changed"] = "unknown"; out["klass"] = "not_observable"; out["progress"] = "Insufficient Evidence"; out["summary"] = "The feature signal cannot be observed."
        else: out["performed_action"] = False; out["behavior_changed"] = False; out["klass"] = "no_change"; out["progress"] = "Stalled"; out["summary"] = "The recommended feature does not show in use."
    if out["reached_operating"]:
        out["klass"] = out["klass"] + "+operating" if out["performed_action"] is True else "operating_other_action"
        out["summary"] += " Operating is reached" + ("" if out["performed_action"] is True else " without the recommended action; the recommendation is not credited.")
    out["relevant"] = bool(cur.get("lifecycle_ok", True)) and cur.get("gap_type", rec["gap_type"]) == rec["gap_type"] and cur.get("feature_prereq_ok", True) and out["performed_action"] is not True and not out["reached_operating"]
    return out

# ---- wake conditions (Technical Design p.4) -------------------------------------------------
def wake_reasons(st, last_dec, facts, cur, now, recipient_last=None, gap_days=7):
    """Four conditions that wake an existing journey. Pure function; no scheduler exists (nothing calls this by itself) and nothing is written here.
    1 seven days since the last proactive email to a recipient; 2 new evidence for the current milestone (the watermark advanced since the last decision); 3 a reply, case or hold changed since the last decision; 4 the deadline is reached."""
    import datetime
    D = lambda x: datetime.datetime.fromisoformat(x if "T" in x else x[:10] + "T00:00:00")
    out = []; recipient_last = recipient_last or {}; ld = last_dec or {}
    refs = ((facts.get("recipient") or {}).get("refs")) or []
    due = [(r, recipient_last[r]) for r in refs if r in recipient_last and (D(now) - D(recipient_last[r])).total_seconds() >= gap_days * 86400]
    if due: out.append({"reason": "gap_7_days", "basis": max(t for _, t in due)[:10], "why": "seven days have passed since the last proactive email to %d recipient(s)" % len(due)})
    wm = (cur or {}).get("watermark") or ((facts.get("evidence") or {}).get("watermark"))
    if wm and ld.get("evidence_wm") and str(wm) > str(ld["evidence_wm"]): out.append({"reason": "new_evidence", "basis": str(wm)[:10], "why": "the evidence watermark advanced from %s to %s" % (str(ld["evidence_wm"])[:10], str(wm)[:10])})
    now_sig = {"reply": bool(st.get("paused") or (facts.get("reply") or {}).get("unresolved")), "case": bool((facts.get("case") or {}).get("needs_katalon")), "hold": bool((facts.get("hold") or {}).get("listed"))}
    if ld.get("signals") is not None and now_sig != ld["signals"]: out.append({"reason": "reply_case_or_hold_changed", "basis": ",".join(k for k in now_sig if now_sig[k] != ld["signals"].get(k)), "why": "changed since the last decision: " + ", ".join(k for k in now_sig if now_sig[k] != ld["signals"].get(k))})
    if st.get("deadline") and now[:10] >= st["deadline"] and not st.get("closed"): out.append({"reason": "deadline", "basis": st["deadline"], "why": "the customer deadline %s is reached" % st["deadline"]})
    return out
def record_wakes(L, jid, reasons, now, synthetic=False):
    """Records each wake once (the key holds the reason and its basis). The wake only asks the next decision to run; it never sends."""
    st = L.state(jid); n = 0
    for r in reasons:
        e, dup = L.append("MONITOR_WAKE", jid, st["account_id"], st["family"], dict(r, synthetic=synthetic, effect="decision requested; nothing is sent by a wake"), "wake:%s:%s:%s" % (jid, r["reason"], r["basis"]), now); n += 0 if dup else 1
    return n
