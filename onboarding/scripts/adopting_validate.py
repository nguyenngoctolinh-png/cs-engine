#!/usr/bin/env python3
"""Semantic validation of rendered Adopting customer emails (Linh, 4 Dec 2026, corrective round). Compares what the RENDERED email claims against the recommendation record and the source evidence
(scan_adopting usage, step_check, the feature catalog and knowledge). It extracts claims from the text (usage statements, test-type context, named features, resource promises, entitlement-dependent
wording, capacity wording) and checks each one; it is not a keyword blocklist. Used by adopting_acceptance.py and check_adopting_acceptance.py. Reads existing outputs only; nothing is sent."""
import re, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adopting_advisor as A

MODEL = A.J("programs", "model.json"); AD = MODEL["email"]["adopting"]; FC = A.J("adopting", "feature_catalog.json"); KN = A.J("adopting", "feature_knowledge.json")["features"]
CAT = {p + "|" + r["name"]: r for p in ("ta", "tm", "st", "tc") for r in FC[p]}
S = A.J("out", "latest", "scan_adopting.json")["accounts"]; SC = A.J("out", "latest", "step_check.json")
FORBID = [t.lower() for t in A.J("programs", "adopting_routes.json")["forbidden_terms"]] + ["watu", "weekly active", "15 counted", "15 actions", "operating"]
RECOG = {v: k for k, v in AD["recognition"].items()}
FEATURE_NAMES = {k: v["name"] for k, v in AD["features"].items()}
ALL_NAMES = sorted({v["name"] for v in AD["features"].values()} | {r["name"] for r in CAT.values()}, key=len, reverse=True)
DEFERRED = ("license_assignment", "access")
SEV = {"high": 3, "medium": 2, "low": 1}

def sentences(t): return [x.strip() for x in re.split(r"(?<=[.?!])\s+", t) if x.strip()]
def body(e):   # text between greeting and closing
    t = e["text"]; t = re.sub(r"^Hi .*?, ", "", t); t = t.split(" Best regards")[0]
    return t.replace(" If anything is unclear, reply to this email and I will gladly help.", "")

def record_feature_ok(rec):
    """Independent of the renderer: may this record's feature appear in a customer email?"""
    s = rec.get("selected")
    if not s: return None
    if rec["gap_type"] == "MEMBER_GAP":
        pp = rec.get("participation") or {}
        if pp.get("primary") in DEFERRED or rec.get("feature_held") or rec.get("feature_outcome", rec["outcome"]) != "Ready to recommend": return None
        if rec.get("feature_authorized") is False: return None
        return s
    return s if rec["outcome"] == "Ready to recommend" else None

def validate(rec, seq):
    """seq: the rendered emails (initial, FU1, FU2, FU3) of one record. Returns findings: dicts with id, severity, email type, claim, evidence."""
    out = []; aid = rec["account_id"]; e = S.get(aid) or {}; f = rec.get("workflow_flags") or {}; rm = e.get("rm") or {}; a = e.get("a") or [0] * 7
    pp = rec.get("participation") or {}; kind = pp.get("primary"); okf = record_feature_ok(rec); okname = FEATURE_NAMES.get((okf or {}).get("key"))
    def F(i, sev, em, claim, evid): out.append({"id": i, "severity": sev, "email": em["type"] if em else None, "claim": claim, "evidence": evid})
    seen_links = []
    for em in seq:
        t = em["text"]; b = body(em); low = b.lower(); typ = em["type"]
        # V1 usage claims: each recognition sentence is a claim about observed use; check it against the warehouse-backed flags
        for sent, key in RECOG.items():
            if sent in t:
                ok = {"runs_auto": rm.get("a", 0) > 0, "uploads": rm.get("up", 0) > 0 and rm.get("a", 0) == 0 and rm.get("m", 0) == 0, "runs_manual": rm.get("m", 0) > 0, "authoring": sum(a[1:4]) > 0,
                      "reviews": sum(a[5:7]) > 0, "ai_used": a[0] > 0, "generic": True}[key]
                if not ok: F("V1", "high", em, sent, "no supporting evidence: runs %s, counted users %s" % (rm, a))
        # V2 prior use of a named feature: a sentence that says the team already uses/does a feature needs that feature's own usage evidence
        for sent in sentences(b):
            for nm in ALL_NAMES:
                if nm.lower() in sent.lower() and re.search(r"\balready\b|\bhave started\b|\bhas started\b|\bis using\b|\bare using\b", sent, re.I) and not any(sent == s_ for s_ in RECOG):
                    kk = next((k for k, v in FEATURE_NAMES.items() if v == nm), None)
                    used = kk and (e.get("feat_sig") or {}).get(kk) == "used"   # only a usage signal supports "already uses"; a few page views on a step check (for example 3 views in 4 weeks) do not
                    if not used: F("V2", "high", em, sent, "the record has no usage evidence for %s" % nm)
        # V3 test-type context: manual and automated statements must match how the team really runs tests
        for sent in sentences(b):
            if re.search(r"\bmanual\b", sent, re.I) and not (rm.get("m", 0) > 0 or (rec.get("program") == "tm" and rm.get("a", 0) + rm.get("up", 0) == 0)):
                F("V3", "high", em, sent, "manual testing context, but runs are manual %s, automated %s, uploaded %s" % (rm.get("m"), rm.get("a"), rm.get("up")))
            if re.search(r"\bautomat", sent, re.I) and not (rm.get("a", 0) > 0 or rm.get("up", 0) > 0 or rec.get("program") == "ta"):
                F("V3", "high", em, sent, "automated testing context without automated runs or uploads")
        # V4 feature authorization: only the feature the record authorizes may be named
        for nm in ALL_NAMES:
            if re.search(r"(?<![\w])" + re.escape(nm) + r"(?![\w])", b, re.I) and nm != okname:
                F("V4", "high", em, "names %s" % nm, "the record authorizes %s" % (okname or "no feature (held, deferred or not selected)"))
                break
        # V5 resource promises: a promised video or guide needs a link; every link must belong to the record's intervention or authorized feature
        promise = re.sub(r"(Short video|Step-by-step guide):[^.]*", "", b)
        if re.search(r"\b(video|guide|shorter way)\b", promise, re.I) and not em["links"]: F("V5", "medium", em, "promises a video, guide or shorter way", "no link in the email")
        allowed = set()
        if kind and AD["participation"].get(kind, {}).get("video"): allowed.add(AD["participation"][kind]["video"])
        for v in ((AD.get("mgk") or {}).get(kind or "", {}).get("fu1") or {}).get("videos") or []: allowed.add(v)
        ftk = ((pp or {}).get("first_task") or {}).get("key")
        if (AD.get("tasks") or {}).get(ftk, {}).get("video"): allowed.add(AD["tasks"][ftk]["video"])
        if okf:
            fk = AD["features"].get(okf["key"]) or {}
            if fk.get("video"): allowed.add(fk["video"])
            for d in (CAT[okf["key"]].get("docs") or []): allowed.add(d[1] if isinstance(d, (list, tuple)) else d)
        for l in em["links"]:
            if not any(x in l for x in allowed): F("V5", "medium", em, "link %s" % l, "not an approved resource of this intervention or authorized feature")
            if l in seen_links: F("V6", "medium", em, "repeats link %s sent earlier in the journey" % l, "FU resources must add something new")
        seen_links += em["links"]
        # V7 entitlement-dependent wording: no AI-dependent feature unless the record verified eligibility; AI is named only in the observed-usage sentence
        if okf and KN.get(okf["key"], {}).get("entitlement"): F("V7", "high", em, "feature %s" % okname, "needs verified entitlement: %s" % "; ".join(KN[okf["key"]]["entitlement"]))
        if re.search(r"\bAI\b", re.sub(re.escape(AD["recognition"]["ai_used"]), "", t)): F("V7", "high", em, "mentions AI in a recommendation sentence", "AI eligibility is not verified")
        # V8 capacity: no purchase or licence wording unless the intervention is about unassigned seats
        if kind != "license_assignment" and re.search(r"\blicen[cs]es?\b|\bseats?\b|\badditional\b|\bpurchase|\bbuy\b|\bupgrade\b", b, re.I): F("V8", "high", em, "licence or purchase wording", "existing capacity is sufficient or the intervention is not about seats")
        # V9 internal terms and Operating thresholds
        for w in FORBID:
            if re.search(r"(?<![\w])" + re.escape(w) + r"(?![\w])", low): F("V9", "high", em, "internal term '%s'" % w, "internal wording must not reach the customer"); break
        # V10 observation about teammates stated as fact rather than offered (Linh's care rule)
        if re.search(r"\b(have not|haven't|has not|hasn't|did not)\s+(been back|started|logged|used|opened)", b, re.I): F("V10", "low", em, "states teammates' inactivity", "offer, do not observe")
        # V11 volume nudge
        if re.search(r"\bmore (of the same|actions|runs|activity)\b|\bmore work each\b", b, re.I): F("V11", "low", em, "asks for more of the same work", "no volume ask")
        # V16 evidence tiles (Initial Email): each tile is a verified metric that supports the recommendation, with its observation window; uploaded results stay apart from runs started in True Platform; no counted actions, no thresholds
        if typ == "initial":
            tl = re.findall(r'<div class="emtl" data-metric="(\w+)"><span>(.*?)</span><b>(.*?)</b><i>(.*?)</i></div>', em["html"])
            pc = (A.J("data", "account_projects.json").get(aid) or {}).get("project_count") or 0
            truth = {"up": rm.get("up", 0), "a": rm.get("a", 0), "m": rm.get("m", 0), "projects": pc}
            if not tl and any(truth.values()): F("V16", "high", em, "no recent-activity section although verified metrics exist", "the Initial Email shows the metrics that support the recommendation")
            for k_, lab, num, cap in tl:
                n = int(re.sub(r"\D", "", num) or -1)
                if n != truth.get(k_): F("V16", "high", em, "tile %s shows %s" % (k_, num), "verified value is %s" % truth.get(k_))
                if k_ != "projects" and "12" not in cap: F("V16", "high", em, "tile %s has no observation window" % k_, "caption: " + cap)
            if len({x[0] for x in tl}) != len(tl) or len(tl) > 3: F("V16", "medium", em, "duplicate or too many tiles", "show only the metrics that support the recommendation")
        # V18 mechanical wording is not customer language
        for w in ("first task", "what you will see", "could you pass this", "could you share this"):
            if w in low: F("V18", "medium", em, "mechanical wording '%s'" % w, "use natural advisory wording"); break
        # V19 participation guidance: no invented roles. The portal and warehouse roles are not verified for these accounts, so a role word (tester, lead, QA, manager, developer) may not appear; admin roles only in an admin intervention
        if re.search(r"\b(testers?|qa|test leads?|leads?|managers?|developers?|engineers?|stakeholders?)\b", b.replace("follow your lead", ""), re.I): F("V19", "high", em, "role word in the email", "roles are not verified: address teammates by what they already have (access, earlier work in True Platform)")
        if kind not in DEFERRED and re.search(r"\b(account admin|project admin|administrator)\b", b, re.I): F("V19", "high", em, "asks an administrator when the recipient can act alone", "the intervention is not an admin step")
        # V12 completeness
        if typ != "initial" and "emq" not in em["html"]: F("V12", "high", em, "no question", "a follow-up must ask one open question")
        if re.search(r"<p class=\"emr\"></p>", em["html"]): F("V12", "high", em, "empty paragraph", "never render an incomplete email")
    # V15 initial email is actionable (closure Q5): the first email names one concrete action that comes from the validated record, its value, a verified resource and a clear CTA; FU1 is never the first to explain what to do
    if seq and seq[0]["type"] == "initial":
        t0 = seq[0]["text"]; ft = (pp or {}).get("first_task"); tk = (ft or {}).get("key")
        if rec["gap_type"] == "MEMBER_GAP":
            if not ft: F("V15", "high", seq[0], "no concrete first action in the record", "hold the email")
            else:
                act = (AD["features"].get((okf or {}).get("key")) or {}).get("action") if tk == "feature" else ((AD.get("tasks") or {}).get(tk) or {}).get("action") or AD["participation"].get(kind, {}).get("text")
                if tk == "feature" and not okf: F("V15", "high", seq[0], "first task is a feature the record does not authorize", "feature_authorized is false")
                if not act or act not in t0: F("V15", "high", seq[0], "initial email does not state the recorded first action", "expected: " + str(act))
                if not (AD["cta"].get("feature" if tk == "feature" else kind) or "x") in t0: F("V15", "high", seq[0], "initial email has no CTA", "a clear question that asks for the action")
                if not seq[0]["links"]: F("V15", "medium", seq[0], "initial email has no verified resource", "link the approved video or guide for the first task")
        elif okf:
            act = (AD["features"].get(okf["key"]) or {}).get("action")
            if not act or act not in t0: F("V15", "high", seq[0], "initial email does not state a concrete action for the validated feature", "expected: " + str(act))
            if not seq[0]["links"]: F("V15", "medium", seq[0], "initial email has no verified resource", "link the approved video or guide")
    # V13 feature versus record: a feature that appears must be authorized and the members must be ready for it
    if rec["gap_type"] == "MEMBER_GAP" and okf and kind in ("activation", "dormant_usage"):
        good, why = A.member_ready(KN[okf["key"]], (CAT[okf["key"]] or {}).get("level"), kind, e)
        if not good: F("V13", "medium", seq[0], "%s as a first task for %s members" % (okname, kind.replace("_", " ")), why)
    # V14 continuity: follow-ups stay tied to the recommended action (task or feature) and the participation intervention, and have distinct objectives
    if len(seq) == 4:
        tk_ = ((pp or {}).get("first_task") or {}).get("key") if rec["gap_type"] == "MEMBER_GAP" else None
        R = ((AD["features"].get((okf or {}).get("key")) or {}).get("fu") if (tk_ == "feature" or rec["gap_type"] == "ACTIVITY_GAP") else (AD.get("tasks") or {}).get(tk_, {}).get("fu")) if (okf or tk_ not in (None, "feature")) else None
        if R:
            for i, k_, f_ in ((1, "fu1", "question"), (2, "fu2", "example"), (3, "fu3", "question")):
                if R[k_][f_] not in seq[i]["text"] or R[k_].get("lead", "") not in seq[i]["text"]: F("V14", "high", seq[i], "%s is not tied to the recommended action" % seq[i]["type"], "expected the follow-up wording of the recommendation")
            if R["fu2"]["outcome"] not in seq[2]["text"]: F("V14", "high", seq[2], "FU2 states no customer outcome", "FU2 explains why the workflow matters, with a practical example, not only how it works")
            if kind and rec["gap_type"] == "MEMBER_GAP" and (AD["mgk"].get(kind, {}).get("fu2") or {}).get("context") and AD["mgk"][kind]["fu2"]["context"] not in seq[2]["text"]: F("V14", "medium", seq[2], "FU2 lacks the %s context" % kind, "the participation intervention stays visible")
        elif rec["gap_type"] == "MEMBER_GAP" and kind in DEFERRED:
            K = AD["mgk"][kind]
            if K["fu2"].get("outcome", "") not in seq[2]["text"] or K["fu3"]["question"] not in seq[3]["text"]: F("V14", "high", seq[2], "FU2/FU3 not tied to the %s intervention" % kind, "expected the intervention-specific outcome and question")
        # V17 the Initial value statement is not repeated as the FU2 value statement
        val = ((AD["features"].get((okf or {}).get("key")) or {}).get("outcome") if (tk_ == "feature" or rec["gap_type"] == "ACTIVITY_GAP") else (AD.get("tasks") or {}).get(tk_, {}).get("value")) if (okf or tk_ not in (None, "feature")) else None
        if val and any(val in seq[i]["text"] for i in (1, 2, 3)): F("V17", "medium", seq[2], "a follow-up repeats the Initial value statement", "FU2 must add context or an example, not restate the value")
    if len(seq) == 4:
        bs = [set(re.findall(r"[a-z']+", body(x).lower())) for x in seq]
        for i in range(1, 4):
            for j in range(i + 1, 4):
                jac = len(bs[i] & bs[j]) / max(1, len(bs[i] | bs[j]))
                if jac > 0.8: F("V14", "medium", seq[j], "%s is nearly identical to %s" % (seq[j]["type"], seq[i]["type"]), "similarity %.2f" % jac)
        if len({x["objective"] for x in seq}) < 4: F("V14", "medium", seq[0], "objectives are not distinct", "four different objectives are required")
    return out

def merge(findings):
    d = {}
    for x in findings: d.setdefault((x["id"], x["claim"]), x)
    return list(d.values())
