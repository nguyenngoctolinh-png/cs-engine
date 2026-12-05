#!/usr/bin/env python3
"""Product knowledge validation for the Adoption & Operating Playbook (Linh, 4 Dec 2026), Phase 2. Shadow, read-only: reads the catalog, knowledge, operating actions, model videos and the four libraries; writes
out/latest/strategy_validation.json (findings, feature matrix, relationship checks, bundle and step validation) and docs/strategy_validation.md.
Nothing is changed in the catalog. A finding is reported with the exact issue and the smallest correction; the business objective of a bundle is never changed silently.
Run: python3 scripts/strategy_validate.py   (exit 0 always; the checks in check_strategy.py assert the contract)"""
import hashlib, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
J = lambda *a: json.load(open(P(*a), encoding="utf-8"))
T = lambda *a: open(P(*a), encoding="utf-8").read()
OA_NAMES = ["interact_katalon_ai", "create_test_case", "edit_test_case", "create_test_suite", "execute_test_case", "view_report", "view_dashboard"]
OA_PHRASE = [("Katalon AI", "interact_katalon_ai"), ("Run with AI", "interact_katalon_ai"), ("Creating a test case", "create_test_case"), ("create_test_case", "create_test_case"), ("edit_test_case", "edit_test_case"), ("editing counts", "edit_test_case"),
             ("create_test_suite", "create_test_suite"), ("Creating a suite", "create_test_suite"), ("execute_test_case", "execute_test_case"), ("run with a job", "execute_test_case"), ("Runs on TestCloud count", "execute_test_case"),
             ("view_report", "view_report"), ("Reports page", "view_report"), ("view_dashboard", "view_dashboard"), ("Opening Dashboards", "view_dashboard"), ("Release health", "view_dashboard"), ("Opening Release health", "view_dashboard")]
# product rule from the onboarding-video-library skill (Linh's source of truth): ownership/permission conditions of approved videos
VIDEO_REQUIRES = {"ua9Ra89_EDI": "Live Testing licence", "ijUVo-d7izI": "AI on for the organization", "uQbU_AX8muA": "AI on for the organization", "gEz8ZYIYX9Q": "matching TestCloud type", "q9bQeosCms0": "matching TestCloud type",
                  "Ole0rNrYomY": "TestCloud Tunnel", "dgRmZAOPz8E": "AI on for the organization", "e8SBsXDgILw": "Jira connected", "oHBxiB5hAhQ": "Jira connected and AI on", "mdKqQCabq-s": "Jira connected", "8neAUZMYwBQ": "AI on for the organization", "wCgGz5TtK-A": "AI on for the organization"}
STOP = set("the a an and or of to in on for with by from at is are as your our into per one all new"
           .split())
def toks(s): return {w for w in re.findall(r"[a-z]+", (s or "").lower()) if w not in STOP and len(w) > 2}

def load():
    cat, kn = J("adopting", "feature_catalog.json"), J("adopting", "feature_knowledge.json")["features"]
    oa = J("programs", "operating_actions.json"); model = J("programs", "model.json")
    caps, bl, sl = J("programs", "capability_map.json")["capabilities"], J("programs", "bundle_library.json"), J("programs", "strategy_library.json")["strategies"]
    return cat, kn, oa, model, caps, bl, sl

def appendix(playbook):
    """Entries of Appendix A: id -> {title, counted, video-less fields}. Used to prove the catalog is the source the Playbook copied."""
    out = {}
    for m in re.finditer(r"\*\*((?:TA|TM|TC)-\d\d) — (.+?)\*\* \(appendix reference", playbook): out[m.group(1)] = {"title": m.group(2)}
    blocks = re.split(r"\n\*\*(?=(?:TA|TM|TC)-\d\d — )", playbook)
    for b in blocks[1:]:
        i = b[:5]; c = re.search(r"- Source counted: (Yes|No|Unknown)", b)
        if i in out: out[i]["counted"] = c.group(1) if c else None; out[i]["links"] = re.findall(r"\]\((https?://[^)]+)\)", b)
    return out

def main():
    cat, kn, oa, model, caps, bl, sl = load(); playbook = T("spec", "adoption_operating_playbook_v1.md")
    idx, byid = {}, {}
    for p in ("ta", "tm", "tc"):
        for i, r in enumerate(cat[p], 1):
            k = "%s|%s" % (p, r["name"]); rid = "%s-%02d" % (p.upper(), i); idx[rid] = k; byid[k] = (rid, r, p)
    findings = []; F = lambda sev, area, ref, issue, fix: findings.append({"id": "F%03d" % (len(findings) + 1), "severity": sev, "area": area, "ref": ref, "issue": issue, "smallest_correction": fix})
    # ---- V1 appendix vs catalog
    ap = appendix(playbook)
    names_ok = sum(1 for rid, k in idx.items() if rid in ap and ap[rid]["title"].strip() == byid[k][1]["name"].strip())
    if len(ap) != 61 or names_ok != 61: F("high", "catalog intake", "Appendix A", "Appendix has %d entries and %d names equal the catalog (expected 61/61)" % (len(ap), names_ok), "Re-copy the catalog; keep canonical keys product|name")
    cnt_diff = [rid for rid, k in idx.items() if rid in ap and ap[rid].get("counted") and ap[rid]["counted"] != byid[k][1]["counted_for_operating"]]
    for rid in cnt_diff: F("medium", "catalog intake", rid, "Counted flag in the Playbook appendix differs from the catalog", "Use the catalog as the source and report the difference")
    # ---- V2 capabilities
    resolved = {}; unmapped = []
    for cid, c in caps.items():
        refs = {pl: c.get(pl, []) for pl in ("ta", "tm", "tc")}
        for pl, lst in refs.items():
            for r in lst:
                if r not in idx or not r.lower().startswith(pl): F("high", "capability map", cid, "reference %s does not resolve to a %s catalog entry" % (r, pl.upper()), "Fix the reference")
        resolved[cid] = {pl: [idx[r] for r in lst if r in idx] for pl, lst in refs.items()}
        if not any(refs.values()): unmapped.append(cid)
    # ---- V3 knowledge, links, claims per feature (the 61-entry matrix)
    outs = []; video_ok = set(model.get("videos", {}))
    ent_by_class = {}; used_ids = {rid for c in caps.values() for pl in ("ta", "tm", "tc") for rid in c.get(pl, [])}
    for rid in sorted(idx):
        k = idx[rid]; _, r, p = byid[k]; kk = kn.get(k) or {}
        oas = sorted({a for ph, a in OA_PHRASE if ph.lower() in (r.get("counted_note") or "").lower()} | {a for a in OA_NAMES if a in (r.get("counted_note") or "")})
        v = (r.get("video") or "").strip(); vid_state = "none"
        if v:
            if v.startswith("http"): vid_state = "invalid: not a customer-facing YouTube id (Drive or other link)"
            elif v in video_ok: vid_state = "approved id"
            else: vid_state = "unknown id (not in programs/model.json videos)"
        vtitle = model.get("videos", {}).get(v) if v in video_ok else None
        rel = None
        if vtitle: rel = "ok" if (toks(vtitle) & toks(r["name"] + " " + r["what_it_does"])) else "review: video title shares no word with the feature"
        if vid_state.startswith("invalid"): F("high", "video links", rid, "catalog video is a Drive link: customers cannot open it (repo rule: never link Drive recordings)", "Move the recording to YouTube, then store its id; until then the step has no video")
        elif vid_state.startswith("unknown"): F("high", "video links", rid, "video id %s is not in the approved video list" % v, "Remove or approve the id")
        if rel and rel.startswith("review"): F("low", "video links", rid, "video '%s' (%s) may not match the feature '%s'" % (vtitle, v, r["name"][:50]), "Linh to confirm the video or replace it; until then link the docs only")
        if v in VIDEO_REQUIRES: ent_by_class.setdefault(VIDEO_REQUIRES[v], []).append(rid)
        docs = r.get("docs") or []
        if not docs: F("medium", "documentation", rid, "no verified documentation link in the catalog", "Add the Katalon Docs section when it exists; do not recommend a step that cannot be explained")
        cn = r.get("counted_for_operating")
        if cn == "Yes" and not oas: F("medium", "operating action", rid, "catalog says counted 'Yes' but its note names no action from the Operating Action Catalog 1.0.0", "Treat as unverified claim; do not use as Operating evidence")
        if cn == "No" and oas and not re.search(r"not counted|does not count|not in the counted|not a counted|no counted|none", r["counted_note"], re.I): F("low", "operating action", rid, "counted 'No' but note names an action: %s" % oas, "Review wording")
        if cn == "Unknown": F("low", "operating action", rid, "counted status is Unknown in the source", "Keep unknown; no counted-action claim")
        kc = kk.get("class")
        status = ("blocked: " + kc) if kc in ("Needs additional product knowledge", "Not applicable to the current Adopting program") else ("eligible after entitlement check" if kc == "Needs entitlement verification" else ("recommendable" if kc else "no knowledge record"))
        outs.append({"id": rid, "key": k, "name": r["name"], "product": p.upper(), "package": {"ta": "True Automation (Studio Enterprise + True Platform)", "tm": "True Manual (True Platform only)", "tc": "TestCloud add-on (type must be owned)"}[p],
                     "level": r.get("level"), "workflow": kk.get("workflows") or [], "value": r["what_it_does"], "problem": kk.get("problem"), "when_to_use": r["when_to_use"],
                     "account_entitlement": kk.get("entitlement") or ["core True Platform package"] if kk else ["unknown: no knowledge record"],
                     "user_entitlement": "any licensed user with the role below" if not (kk.get("roles") and "Account Admin" in kk["roles"]) else "Account Admin",
                     "availability": {"released": r.get("released"), "restriction": "early access" if "early access" in r["name"].lower() else (kk.get("class_reason") if kc and "Not applicable" in kc else None)},
                     "roles": kk.get("roles"), "prerequisites": {"steps": kk.get("requires"), "text": r.get("signal") if re.search(r"Needs|depend", r.get("signal", "")) else None},
                     "recommended_action": r["next_step"], "how_to_use": r["how_to_use"],
                     "adoption_signal": r["signal"], "completion_evidence": {"step_check_step": kk.get("use_step"), "catalog_signal_state": "per account via scan_adopting feat_sig (used / not used / unknown)", "unsupported": [] if kk.get("use_step") else ["no step_check step: completion can only come from the catalog signal, which is unknown for most accounts"]},
                     "documentation": [d[1] for d in docs], "customer_video": {"value": v or None, "state": vid_state, "title": vtitle, "relevance": rel, "requires": VIDEO_REQUIRES.get(v)},
                     "operating_action": {"catalog_claim": cn, "mapped_actions": oas, "status": "claim only: the official business Operating Action List is not located (programs/operating_actions.json _meta)"},
                     "knowledge_class": kc, "recommendation_status": status, "mapped_by_capability": rid in used_ids,
                     "limitations": [x for x in [("Catalog counted claim is a source assertion" if cn == "Yes" else None), ("no docs link" if not docs else None), ("early access" if "early access" in r["name"].lower() else None), (kk.get("class_reason") or None)] if x]})
    # knowledge class conflicts with Playbook use
    for rid in sorted(used_ids):
        row = next(o for o in outs if o["id"] == rid)
        if row["knowledge_class"] in ("Needs additional product knowledge", "Not applicable to the current Adopting program"):
            F("high", "knowledge", rid, "the Playbook uses '%s' but the repo knowledge class is '%s'" % (row["name"][:55], row["knowledge_class"]), "Complete the knowledge record (Linh confirms) before any strategy step that depends on it can be eligible; until then the step is Verify, never recommended")
    for cid in unmapped: F("high", "capability map", cid, "Playbook capability '%s' has no catalog entry: %s" % (caps[cid]["label"], caps[cid].get("note", "")), "Add a catalog entry (canonical ID) or remove the capability from the step; the engine treats the step as Blocked")
    for cid, c in caps.items():
        if c.get("split_of"): F("info", "compound entry", cid, "capability '%s' is a part of a compound catalog entry (%s)" % (c["label"], c["split_of"]), "Reference at capability level; the catalog ID is unchanged; completion evidence cannot separate the parts")
        if c.get("note") and cid not in unmapped: F("medium", "capability map", cid, c["note"], "Keep the capability reference and mark the evidence limitation in the step")
    # ---- V4 relationships
    rel_out = []
    for rl in bl["relationships"]:
        file_txt = T(*rl["file"].split("/")); ok = rl["quote"] in file_txt
        a_ok = rl["from"] in idx and rl["to"] in idx
        rel_out.append(dict(rl, from_key=idx.get(rl["from"]), to_key=idx.get(rl["to"]), verified=bool(ok and a_ok), status=("verified in %s" % rl["file"]) if ok and a_ok else "proposed: quote not found"))
        if not ok: F("medium", "relationships", "%s->%s" % (rl["from"], rl["to"]), "relation %s has no supporting text in %s" % (rl["type"], rl["file"]), "Keep as proposed, never as PRE")
    pre = [r for r in rel_out if r["type"] == "PRE"]
    # PRO/PRE hygiene: a PRO relation must never be used as a gate by the engine
    # ---- V5 bundles
    bout = []
    for bid, b in bl["bundles"].items():
        caps_in = [b["primary"]] + b["supporting"] + b["conditional"]; iss = []
        if len(b["supporting"]) > 2: iss.append("more than two supporting capabilities")
        refs = {}
        for pl in b["products"]:
            lst = []
            for c in caps_in:
                mapped = caps[c].get(pl)
                if mapped: lst += mapped
            refs[pl] = lst
            if not caps[b["primary"]].get(pl): iss.append("primary capability '%s' has no %s catalog entry" % (caps[b["primary"]]["label"], pl.upper()))
            dup = {x for x in lst if lst.count(x) > 1}
            if dup: iss.append("the same catalog entry %s counted twice in the %s bundle" % (sorted(dup), pl.upper()))
        gates = sorted({g for c in caps_in for g, key in (("AI on for the organization", "ai_gate"), ("integration connected (Jira, ADO)", "integration_gate"), ("Account Admin", "admin_only")) if caps[c].get(key)} | {caps[c]["entitlement"] for c in caps_in if caps[c].get("entitlement")})
        blocked = [c for c in caps_in for pl in b["products"] for rid in caps[c].get(pl, []) if next(o for o in outs if o["id"] == rid)["knowledge_class"] in ("Needs additional product knowledge", "Not applicable to the current Adopting program")]
        if blocked: iss.append("knowledge not complete for: %s" % sorted({caps[c]["label"] for c in blocked}))
        for c in caps_in:
            if caps[c].get("note") and not any(caps[c].get(pl) for pl in b["products"]): iss.append(caps[c]["note"])
        verdict = "valid" if not iss else ("valid with limits" if not any(("has no" in i or "twice" in i or "more than two" in i) for i in iss) else "needs correction")
        fix = None
        if any("twice" in i for i in iss): fix = "Merge the two capabilities into one reference (both are catalog entry TM-03); keep the objective and move live Jira context to the conditional list"
        elif any("has no" in i for i in iss): fix = {"B23": "Apply B23 to True Automation and True Manual accounts with Deep Reports as primary; make Live Testing (TC-01, TC-05) a conditional extension that needs its own ownership evidence"}.get(bid, "Remove the product from the bundle or add a catalog entry")
        if any("twice" in i for i in iss) and bid == "B22": fix = "Run with AI on a TestCloud browser is one catalog entry (TC-02): keep it once as the primary and drop 'browser selection' as a separate TC capability"
        bout.append({"id": bid, "name": b["name"], "objective": b["customer_objective"], "primary": caps[b["primary"]]["label"], "supporting": [caps[c]["label"] for c in b["supporting"]], "conditional": [caps[c]["label"] for c in b["conditional"]],
                     "products": b["products"], "catalog_refs": refs, "gates": gates, "issues": iss, "verdict": verdict, "smallest_correction": fix,
                     "one_objective_one_primary": True, "supporting_max_two": len(b["supporting"]) <= 2})
        for i in iss:
            if "twice" in i or "has no" in i: F("medium", "bundle", bid, "%s: %s" % (b["name"], i), fix or "Review")
    # ---- V6 steps
    sout = []
    for sid, s in sl.items():
        for st, step in s["steps"].items():
            per = {}
            for pl in s["applies"]:
                cl = step["caps"].get(pl)
                if cl is None: per[pl] = {"state": "not defined by the Playbook for this product line", "caps": []}; continue
                un = [c for c in cl if not (caps[c].get("ta") or caps[c].get("tm") or caps[c].get("tc"))]
                miss = [c for c in cl if c not in un and not caps[c].get(pl)]
                kcl = [next(o for o in outs if o["id"] == rid)["knowledge_class"] for c in cl for rid in caps[c].get(pl, [])]
                bad = [x for x in kcl if x in ("Needs additional product knowledge", "Not applicable to the current Adopting program")]
                state = "blocked: capability not in the catalog (%s)" % ", ".join(caps[c]["label"] for c in un) if un else (
                        "valid with gaps: no %s catalog entry for %s" % (pl.upper(), ", ".join(caps[c]["label"] for c in miss)) if miss and step["op"] == "any" and len(miss) == len(cl) else (
                        "needs knowledge: %d referenced entries lack a complete knowledge record" % len(bad) if bad else "mapped"))
                per[pl] = {"state": state, "caps": [caps[c]["label"] for c in cl], "op": step["op"], "catalog_refs": [x for c in cl for x in caps[c].get(pl, [])]}
            sout.append({"strategy": sid, "step": st, "playbook_feature": step["playbook_feature"], "rationale": step["rationale"], "expected_behavior": step["expected_behavior"], "per_product": per, "conditional": step["conditional"]})
    # ---- summary
    bad_steps = [x for x in sout if any(v["state"].startswith(("blocked", "needs knowledge")) for v in x["per_product"].values())]
    ver = {"capability_map": J("programs", "capability_map.json")["_meta"]["version"], "bundle_library": bl["_meta"]["version"], "strategy_library": J("programs", "strategy_library.json")["_meta"]["version"],
           "feature_catalog": {"last_scan": cat["_meta"]["last_scan"], "sha256": hashlib.sha256(open(P("adopting", "feature_catalog.json"), "rb").read()).hexdigest()[:16], "entries_in_scope": 61},
           "operating_action_catalog": oa["version"], "strategy_config": J("programs", "strategy_config.json")["_meta"]["version"]}
    rep = {"_meta": {"title": "Adoption & Operating product knowledge validation", "generated": "deterministic (no clock)", "mode": "shadow", "playbook": "spec/adoption_operating_playbook_v1.md",
                     "versions": ver, "note": "Three independently versioned artifacts: Product Feature Catalog (adopting/feature_catalog.json), Official Operating Action Catalog (programs/operating_actions.json), Strategy Library (programs/strategy_library.json). A change in one never edits the others."},
           "summary": {"catalog_entries": len(outs), "appendix_entries": len(ap), "appendix_names_match": names_ok, "capabilities": len(caps), "unmapped_capabilities": unmapped, "bundles": len(bout), "bundle_verdicts": {v: sum(1 for b in bout if b["verdict"] == v) for v in ("valid", "valid with limits", "needs correction")},
                       "steps": len(sout), "steps_with_blocked_or_unverified_product": len(bad_steps), "relationships": len(rel_out), "relationships_verified": sum(1 for r in rel_out if r["verified"]), "pre_verified": sum(1 for r in pre if r["verified"]),
                       "findings": len(findings), "findings_by_severity": {s: sum(1 for f in findings if f["severity"] == s) for s in ("high", "medium", "low", "info")},
                       "recommendable_features": sum(1 for o in outs if o["recommendation_status"] == "recommendable"), "needs_entitlement": sum(1 for o in outs if o["recommendation_status"] == "eligible after entitlement check"),
                       "blocked_by_knowledge": sum(1 for o in outs if o["recommendation_status"].startswith("blocked")),
                       "videos": {"approved": sum(1 for o in outs if o["customer_video"]["state"] == "approved id"), "invalid": sum(1 for o in outs if o["customer_video"]["state"].startswith("invalid")), "none": sum(1 for o in outs if o["customer_video"]["state"] == "none")},
                       "docs_missing": [o["id"] for o in outs if not o["documentation"]]},
           "features": outs, "relationships": rel_out, "bundles": bout, "steps": sout, "findings": findings}
    os.makedirs(P("out", "latest"), exist_ok=True); json.dump(rep, open(P("out", "latest", "strategy_validation.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    # markdown report
    L = ["# Adoption & Operating: product knowledge validation (shadow, 4 Dec 2026)", "", "Generated by `scripts/strategy_validate.py` from the catalog, knowledge file and libraries. Nothing was changed in the catalog.", "",
         "## Versions", ""] + ["- %s: %s" % (k, json.dumps(v)) for k, v in ver.items()] + ["", "## Summary", ""] + ["- %s: %s" % (k, json.dumps(v)) for k, v in rep["summary"].items()] + ["", "## Findings (exact issue and smallest correction)", "", "| ID | Severity | Area | Ref | Issue | Smallest correction |", "|---|---|---|---|---|---|"]
    for f in findings: L.append("| %s | %s | %s | %s | %s | %s |" % (f["id"], f["severity"], f["area"], f["ref"], f["issue"].replace("|", "/"), f["smallest_correction"].replace("|", "/")))
    L += ["", "## Bundles (24)", "", "| ID | Bundle | Objective | Primary | Supporting | Verdict | Gates |", "|---|---|---|---|---|---|---|"]
    for b in bout: L.append("| %s | %s | %s | %s | %s | %s | %s |" % (b["id"], b["name"], b["objective"], b["primary"], ", ".join(b["supporting"]) or "-", b["verdict"], "; ".join(b["gates"]) or "core"))
    L += ["", "## Relationships", "", "| From | To | Type | Status |", "|---|---|---|---|"] + ["| %s | %s | %s | %s |" % (r["from"], r["to"], r["type"], r["status"]) for r in rel_out]
    L += ["", "## Strategy steps (40)", "", "| Strategy | Step | Playbook text | TA | TM | TC |", "|---|---|---|---|---|---|"]
    for x in sout: L.append("| %s | %s | %s | %s | %s | %s |" % (x["strategy"], x["step"], x["playbook_feature"], *[(x["per_product"].get(pl) or {}).get("state", "n/a") for pl in ("ta", "tm", "tc")]))
    os.makedirs(P("docs"), exist_ok=True); open(P("docs", "strategy_validation.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(json.dumps(rep["summary"], ensure_ascii=False))
if __name__ == "__main__": main()
