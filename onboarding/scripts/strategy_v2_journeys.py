#!/usr/bin/env python3
"""Phase D: strategy decision records and conditional progressive journey previews for the ten representative accounts of the v2 specification plus one Operating Deepen case (or an insufficient-evidence report).
SHADOW ONLY. No customer-facing email is rendered. Communication paths are produced by the existing progression() contract (strategy_flow), so strategy steps stay separate from email numbers.
Writes out/latest/strategy_v2_journeys.json. Every account fact is read from strategy_v2_portfolio.json (real evidence); the sequence of features follows spec section 8 and the v2 library."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strategy_v2 as D, strategy_flow as F
ROOT = D.ROOT; LAT = os.path.join(ROOT, "out", "latest"); VARS = D.VARS
PF = json.load(open(os.path.join(LAT, "strategy_v2_portfolio.json"))); ROWS = {r["account_id"]: r for r in PF["rows"]}


def d20(s):
    assert len(s.split()) <= 20, ("over 20 words", len(s.split()), s)
    return s


REL_WHY = {"PRO": "Logical progression: the earlier step builds the habit this step needs. Not a technical prerequisite.", "COM": "Complementary: it supports the previous step and is not required by it.",
           "CON": "Conditional: used only when its stated condition is evidenced.", "ALT": "Alternative: one of two ways to reach the same step objective.", "PRE": "Verified technical prerequisite from the catalog."}


def vstep(vid, sid, cond_note=None):
    v = VARS[vid]; s = next(x for x in v["steps"] if x["id"] == sid); reg = D.STEP_REG[(vid, sid)]; rel = s["relation_to_previous"]
    vpre = reg["verified_technical_prerequisites"]
    why = (REL_WHY[rel] if rel else "First step of this variant.") + ((" Verified prerequisite: " + vpre[0].split(" (")[0]) if vpre else "")
    return {"kind": "feature", "variant": vid, "step": sid, "objective": d20(s["objective"][:140]), "primary": s["primary"], "primary_catalog_ids": reg["primary_catalog_ids"], "supporting": s["supporting"], "role": s["role"], "condition": s["condition"] or cond_note,
            "relation": rel, "why_follows": why, "customer_value": v["intended_customer_outcome"], "expected_behavior": v["expected_behavior"], "completion_evidence": s["completion"], "skip_if": s["skip_if"] or v["skip_conditions"][0],
            "continue_if": "partial meaningful progress on this step", "hold_if": "; ".join(v["hold_conditions"]), "change_if": "; ".join(v["reassessment_conditions"][:2]), "catalog_status": reg["status"]}


def verify(obj, evid, source, blocks):
    return {"kind": "verification", "objective": d20(obj), "evidence_needed": evid, "authorized_source": source, "blocks": blocks, "customer_facing": False}


def pstep(code, why):
    name = D.LIB["model"]["participation_codes"][code]
    return {"kind": "participation", "code": code, "objective": d20("%s: %s" % (name, why)), "role": "core", "customer_value": "Everyone who needs the workflow can reach it and use it.", "expected_behavior": "target participants take a first or renewed useful action",
            "completion_evidence": "counted action by the target participant in a later week", "skip_if": "the participant already has established task usage", "hold_if": "access unknown; owner decision pending", "change_if": "different workflow discovered; entitlement change"}


# spec section 8 decisions and sequences. Sequence items are built from the v2 library; nothing here states a fact about an account.
PLANS = {
 "41024": ("LimoLink", "Verify / Develop", [verify("Reconcile uploaded results with execution counts and confirm roles and access", "uploads versus executions by the same grain; project roles; effective access", "existing gold tables via authorized read-only Genie", "AS04 steps"), vstep("AS04-SRR", "V2"), vstep("AS04-QTA", "V1")]),
 "116473": ("FOCUS Broadband", "Investigate / Recover", [verify("Verify external execution, the earlier workflow and whether results exist in True Platform", "execution source, earlier usage by user, results in projects", "existing gold tables via authorized read-only Genie", "P04 and every capability step"), pstep("P04", "restore the earlier workflow only if it is verified relevant"), vstep("AS04-SRR", "V2", "only if a review need is verified")]),
 "167701": ("Safe-Guard", "Conditional Develop / Recover", [pstep("P04", "restore the review participation that lapsed"), vstep("AS04-SRR", "V4"), verify("Investigate repeated failures as a separate candidate; it is not the next step", "AS05 descriptive pattern: persistence, trend, interruptions, resolution", "ev07 weekly and repeat-failure retrieval", "AS05 only")]),
 "208764": ("ACMA", "Conditional Develop / Establish", [vstep("AS01-TM", "V1"), vstep("AS02-TM", "V1"), vstep("AS02-TM", "V2"), vstep("AS04-SRR", "V2"), vstep("AS02-TM", "V3")]),
 "115847": ("Farm Bureau", "Investigate", [verify("Reconcile uploaded results with external reporting and confirm a review need", "uploaded results versus executions; who reviews; stated or verified need", "existing gold tables via authorized read-only Genie", "AS04 steps"), vstep("AS04-SRR", "V2", "only if a relevant review need is verified")]),
 "629950": ("Asia Commercial Bank", "Conditional Develop / Develop + Recover", [vstep("AS01-TM", "V1"), vstep("AS02-TM", "V2", "reuse the manual execution already observed"), vstep("AS04-SRR", "V2"), vstep("AS02-TM", "V3")]),
 "148669": ("American Board of Pediatrics", "Investigate / Optimize", [verify("Verify CI/CD use, run cadence and the real manual effort", "release cadence, who starts runs, effort per cycle; none is observable today", "customer reply or an authorized feed (not wired)", "AS02-TA step 2"), vstep("AS02-TA", "V2", "only if scheduling improves a verified manual workflow")]),
 "196289": ("Nicus Software", "Investigate / Expand", [verify("Verify that the manual assets matter, the intent to run them in True Platform, and entitlement", "intent; Studio and manual entitlement; user roles", "admin page and customer reply", "AS02-TM steps"), vstep("AS02-TM", "V2"), vstep("AS04-SRR", "V2")]),
 "1618341": ("AAOS", "Monitor / Sustain", []),
 "1037109": ("Aurora Parts", "Investigate / Recover", [verify("Investigate the participation decline against the comparable baseline before any capability step", "cases, replies, user-level participation, project end or role change", "existing support and ledger sources; user-level Operating retrieval needs approval", "every proactive step")]),
}

MEAS = [{"level": "L1", "name": "Communication", "measure": "provider id, delivery and reply of each confirmed send", "source": "ledger SEND_CONFIRMED and reconciled delivery"},
        {"level": "L2", "name": "Target behavior", "measure": "counted action by the named target participants after the send date", "source": "fct_user_usage and action tables, same grain as the baseline"},
        {"level": "L3", "name": "Workflow progress", "measure": "completion evidence of the current step for the target participants", "source": "step completion predicates in the v2 library"},
        {"level": "L4", "name": "Customer outcome", "measure": "effort, quality or continuity change; confirmed value only from the customer or a measured baseline", "source": "authorized feed or customer reply (not wired)"},
        {"level": "L5", "name": "Lifecycle impact", "measure": "stage and health change; observed after the intervention is not confirmed impact", "source": "existing lifecycle tables"}]
LIMITS = {"Adopting": "28 days from the confirmed first send; max four proactive messages; rolling seven days per recipient; max three consecutive follow-ups; no automatic reopen.",
          "Operating": "Proposed only, not approved: 42 days; max four proactive; max two consecutive follow-ups; rolling seven days; 30-day cooldown."}


def comm_paths(rec, steps):
    """Run the existing progression() on each transition. The variant of the first feature step is the journey's strategy; later steps are positions V1..V4 (strategy steps, never email numbers)."""
    feat = [s for s in steps if s["kind"] == "feature"]
    stage = rec["lifecycle_stage"]
    if not feat: return {"note": "no proactive journey: Monitor, no message", "happy": [], "unhappy": [], "mixed": []}
    vid = feat[0]["variant"]; ids = [s["id"] for s in VARS[vid]["steps"] if s["role"] == "core" or any(x["step"] == s["id"] for x in feat)]; ids = list(dict.fromkeys(ids))
    V = D.J("out", "latest", "strategy_validation.json")["_meta"]["versions"]
    def cur(entry, done):
        st = {i: ("completed" if i in done else "not_started") for i in [s["id"] for s in VARS[vid]["steps"]]}
        return {"stage": stage, "gap_type": "MEMBER_GAP", "mode": None, "outcome": "Recommend", "outcome_reason": "preview", "selected": {"strategy": vid, "entry_step": entry}, "versions": V, "reached_operating": False, "candidates": [{"strategy": vid, "status": "eligible", "step_states": st}]}
    fam = stage.lower(); cap = F._limits(fam)["max"]
    def walk(kind):
        out = []; prior = None; sent = 0; fu = 0; done = []
        order = ids[:cap + 1]
        for n in range(cap + 1):
            entry = order[min(len(done), len(order) - 1)] if kind == "happy" else (order[0] if kind == "unhappy" else order[min(1 if n >= 2 else 0, len(order) - 1)])
            if kind == "mixed" and n == 1: done = [order[0]]; entry = order[min(1, len(order) - 1)]
            if kind == "mixed" and n == 2: entry = order[min(1, len(order) - 1)]                                # partial progress only
            c = cur(entry, done)
            if kind == "mixed" and n == 2: c["candidates"][0]["step_states"][entry] = "partial"
            h = {"family": fam, "sent": sent, "consecutive_followups": fu, "closed": False}
            r = F.progression(prior, c, h)
            out.append({"decision_point": n + 1, "strategy_position": entry, "action": r["action"], "communication": r["comm_type"], "rule": r["rule"], "email_number_if_sent": sent + 1 if r["comm_type"] else None})
            if r["comm_type"]:
                sent += 1; fu = fu + 1 if r["comm_type"].startswith("FU") else (0 if kind != "unhappy" else fu)
                prior = {"strategy": vid, "entry_step": entry, "outcome": "Recommend", "gap_type": "MEMBER_GAP", "versions": V}
            if kind == "happy": done.append(entry)
            if r["action"] in ("Close", "Hold"): break
        return out
    return {"strategy": vid, "happy": walk("happy"), "unhappy": walk("unhappy"), "mixed": walk("mixed"),
            "note": "Each path is conditional on fresh evidence and release controls. Silence is Unknown, not rejection. Mixed progress can use the cap before every step is reached."}


def record(aid):
    r = ROWS[aid]; name, spec, steps = PLANS[aid]
    sel = r["selected"]; part = r.get("participation_selected")
    return r, name, spec, steps, sel, part


def deepen():
    """Operating Deepen needs: established capability, a complementary need that is observed, confirmed or supported, and every selection gate passed. Report the nearest accounts and the missing evidence."""
    rows = [r for r in ROWS.values() if r["lifecycle_stage"] == "Operating"]
    chosen = [r for r in rows if r["objective"] == "deepen" and r["selected"]]
    near = []
    for r in rows:
        e = r["evidence_summary"]; rv = e["review"]
        if r["health"]["state"] == "stable" and (rv["reviewers_4w"] or 0) > 0 and (rv["reviewers_12w"] or 0) > 0:
            near.append({"account_id": r["account_id"], "account": r["name"], "decision": r["decision"], "review_users_4w": rv["reviewers_4w"], "trend_users_12w": rv["trends_viewers_12w"], "started_in_true_platform_12w": e["execution"]["tp_started_12w"], "scheduled_runs_12w": e["execution"]["sched_runs"]})
    near.sort(key=lambda x: (-(x["review_users_4w"] or 0), -(x["trend_users_12w"] or 0)))
    return {"selected": [r["account_id"] for r in chosen], "established_and_stable": len(near), "nearest": near[:5], "status": "Insufficient evidence" if not chosen else "Selected",
            "reason": "Eighteen stable accounts show an established review workflow, but none shows a complementary need (a trend question, tags in use, a release scope or a requirement workflow). Usage of one view family does not show a need for the next." if not chosen else "",
            "evidence_needed": ["feature-level use for Operating accounts (fields, tags, trend filters) at user grain", "a stated or verified quality question from the customer", "verified target-user access", "release scope or requirement workflow where the variant needs it"], "owner": "Data team and Linh (user-level Operating retrieval needs approval)"}


def build():
    out = []
    for aid, (name, spec, _) in PLANS.items():
        r, name, spec, steps, sel, part = record(aid)
        engine = {"decision": r["decision"], "objective": r["objective"], "reason": r["decision_reason"]}
        agree = (spec.split(" / ")[0].replace("Conditional ", "").split(" ")[0] == r["decision"])
        feat = [s for s in steps if s["kind"] == "feature"]
        alts = [{"variant": b["variant"], "status": b["status"], "why": b["why"]} for b in r["backlog"]]
        out.append({"account_id": aid, "account": r["name"], "program": r["program"], "stage": r["lifecycle_stage"], "spec_proposal": spec, "engine": engine, "agrees_with_spec_decision": agree,
                    "customer_objective": d20({"establish_develop": "Establish useful, repeated work in the purchased capability.", "recover": "Restore a workflow the team already valued.", "sustain": "Keep the working workflow steady without extra messages.", "optimize": "Reduce effort in a workflow that already runs.", "expand": "Develop an adjacent workflow the team may want.", "deepen": "Deepen an established capability.", "advance": "Move past the Adopting threshold."}[r["objective"]]),
                    "observed_workflow": {"health": r["health"], "assets": r["evidence_summary"]["assets"], "execution": r["evidence_summary"]["execution"], "review": r["evidence_summary"]["review"], "people": r["evidence_summary"]["access"], "failure": r["evidence_summary"]["failure"], "watermark": r["evidence_summary"]["watermark"]},
                    "recovery_signal": r["recovery_signal"], "participation": r["participation"], "selected_strategy": sel, "participation_selected": part, "alternatives": alts, "guards_applied": r["guards_applied"], "gates": (r["candidates"][0]["gates"] if r["candidates"] else {}),
                    "target_participants": {"who": "participants named by user-level evidence; roles are never inferred from activity", "counts": {k: v for k, v in r["evidence_summary"]["access"].items() if v is not None}},
                    "intervention_owner": {"sender": "Linh sends every message", "action_owner": "the target participant or the account admin for admin-only steps", "internal": "AM is informed internally only; never in customer text"},
                    "sequence": steps, "strategy_steps": len(steps), "communication": comm_paths(r, steps), "communication_precondition": ("none: decision is Develop; release gates still apply" if r["decision"]=="Develop" else "Preview applies only after the verification step passes; until then no customer message is sent"), "communication_limits": LIMITS[r["lifecycle_stage"]], "counters_note": "Counters, history and the deadline are kept when progress occurs or the strategy changes; a new release or completion never restarts them.",
                    "measurement": MEAS, "release_eligibility": r["release_eligibility"], "email_rendered": False})
    dp = deepen()
    json.dump({"_meta": {"title": "Strategy v2 decision records and conditional journey previews (SHADOW, no email rendered)", "date": "2026-12-05", "library": D.LIB["_meta"]["version"]}, "journeys": out, "deepen": dp}, open(os.path.join(LAT, "strategy_v2_journeys.json"), "w"), indent=1, default=str)
    print("journeys %d; decisions agreeing with the spec proposal: %d; deepen: %s" % (len(out), sum(1 for j in out if j["agrees_with_spec_decision"]), dp["status"]))
    for j in out: print(" ", j["account"][:22], "| spec:", j["spec_proposal"], "| engine:", j["engine"]["decision"], j["engine"]["objective"], "| steps", j["strategy_steps"])


if __name__ == "__main__":
    build()
