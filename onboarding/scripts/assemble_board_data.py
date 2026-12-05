#!/usr/bin/env python3
"""Merge the scanner outputs into data/board_data.json and data/board_blocks/*.json.

Usage: python3 onboarding/scripts/assemble_board_data.py [--root onboarding] [--date YYYY-MM-DD]

Inputs (under onboarding/):
  data/accounts.json              identity, team, SKU, stage, status, owned products (account-list-updater)
  out/latest/scan_start.json      signals for Not Started / Onboarding accounts (scanner-start)
  out/latest/scan_weeks.json      12-week series per account (scanner-weeks)
  out/latest/scan_operating.json  first Operating week per account (scanner-operating)
  out/latest/scan_adopting.json   Adopting detail per account (scanner-adopting), optional
  out/latest/scan_studio_kre.json Studio + KRE milestones (m1..m4); data/seat_events.json new seats (seat-scanner)
  out/latest/step_check.json      suggested actions (step-checker)
  out/latest/changes.json         daily change stars (diff_snapshots.py)
  adopting/feature_catalog.json, lifecycle_map.json, situation_map.json   reference tabs
A missing input keeps the previous value from data/board_data.json and is listed as stale in
out/latest/board_assembly_report.json. Nothing is invented. Writes only data/board_data.json,
data/board_blocks/ and the report; the previous board_data.json is copied to out/archive/<date>/ first.
"""
import argparse, collections, datetime, json, pathlib, re, shutil, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import model_route as MR   # route per account, generated only from programs/model.json (Linh, 3 Dec 2026)
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

ap = argparse.ArgumentParser()
ap.add_argument("--root", default=str(pathlib.Path(__file__).resolve().parents[1]))
ap.add_argument("--date", default=datetime.date.today().isoformat())
a = ap.parse_args()
ROOT = pathlib.Path(a.root)
L = ROOT / "out" / "latest"
BL = ROOT / "data" / "board_blocks"


def load(p, default=None):
    p = pathlib.Path(p)
    return json.load(open(p)) if p.exists() else default


prev = load(ROOT / "data" / "board_data.json", {"cohort": [], "operating": []})
accts = load(ROOT / "data" / "accounts.json")
SUPPORT = (load(ROOT / "out" / "latest" / "support_issues.json", {}) or {}).get("accounts", {})
SCHED = (load(ROOT / "out" / "latest" / "schedule_issues.json", {}) or {}).get("accounts", {})   # source 2 interim signal: account id, cause, label, project count, last ping only
HOLDS = (load(ROOT / "data" / "email_holds.json", {}) or {}).get("holds", {})   # accounts whose email is held (Linh, 2 Dec 2026)
if not accts:
    sys.exit("data/accounts.json missing: run the account-list-updater first")
accts = {k: v for k, v in accts.items() if k != "_meta"}
S = load(L / "scan_start.json", {}); S = S.get("accounts", {}) if S else {}
W = load(L / "scan_weeks.json", {}) or {}
WA = W.get("accounts", {}); weeks = W.get("weeks")
OP = (load(L / "scan_operating.json", {}) or {}).get("first_operating_week", {})
AD = load(L / "scan_adopting.json")
SK = (load(L / "scan_studio_kre.json", {}) or {}).get("accounts", {})  # Studio + KRE m1..m4 (Linh, 1 Dec 2026)
SE = (load(ROOT / "data" / "seat_events.json", {}) or {}).get("events", {})  # new-seat events (seat-scanner)
SC = load(L / "step_check.json")
SEATS = load(L / "scan_seats.json", None)
CH = load(L / "changes.json")
FC = load(ROOT / "adopting" / "feature_catalog.json")
LM = load(ROOT / "adopting" / "lifecycle_map.json")
SM = load(ROOT / "adopting" / "situation_map.json")
stale = collections.defaultdict(list)
for name, v in [("scan_start", S), ("scan_weeks", WA), ("scan_operating", OP), ("scan_adopting", AD), ("scan_studio_kre", SK), ("seat_events", SE), ("step_check", SC), ("changes", CH)]:
    if not v:
        stale[name].append("file missing or empty; previous values kept")

pc = {c["id"]: c for c in prev.get("cohort", [])}
pop = {str(r[0]): r for r in prev.get("operating", [])}
TODAY = datetime.date.fromisoformat(a.date)
asof = None
if weeks:
    asof = max(weeks)
else:
    asof = prev.get("asof_week", "")
for v in WA.values():
    if v:
        asof = max(asof or "", max(r[0] for r in v))
act_to = (load(L / "scan_start.json", {}) or {}).get("_meta", {}).get("activity_to") or prev.get("activity_to") or TODAY.strftime("%Y%m%d")


def sgf(c):
    if c["lic"] == 0: return "No licence assigned"
    if c["ev"] == 0: return "Licensed, never logged in"
    if c.get("cd") and c.get("cn") is not None and c["cn"] <= 90: return "Open support case (90 days or less)"
    # Linh, 2 Dec 2026: a counted action (14 days) or a True Platform run (28 days in the scan) means the signal is never "No recent activity"
    tp_active = c["a14"] > 0 or c["tx"] > 0
    if c["l14"] == 0 and c["su"] == 0 and c["sx"] == 0 and not tp_active: return "No recent activity (28 days)"
    if c["l14"] == 0 and tp_active: return "Active, below the Operating bar"
    if c["l14"] == 0: return "Uses Studio, not in True Platform"
    if c["a14"] == 0: return "Logged in, no counted action"
    return "Active, below the Operating bar"


DEFAULT = dict(g="Onboarding", dl="20260601", h=[], lic=0, ev=0, l14=0, a14=0, su=0, sx=0, tx=0, tup=0, un=0, cd=None, cn=None,
               tr="n", t4=[0, 0], rw=0, pr=0, u8=[0] * 8, rd=None, tg=[0, 0, 0, 0])
DEFAULT["as"] = 0
cohort, operating, new_ids, nomatch = [], [], [], []
def _studio_kre(ac):
    return str(ac.get("program") or "").lower() == "studio_kre"

# Fields the template does arithmetic or truthiness on. "unknown" is written as text only where the template
# treats a string as not-done; otherwise a neutral 0 is written and the field name goes into the account's `unk` list.
TEXT_UNKNOWN_OK = ("rw", "pr", "as")
def users_needed(stage, v):
    """Users needed (definitions/signals.md): need for the next stage minus users at 15+ counted actions this week, never below 0.
    Next stage: NOT_STARTED/ONBOARDING -> need_adopting; ADOPTING -> need_operating; OPERATING -> n/a.
    Values come from step_check.json (need_adopting, need_operating, users.at_15). "unknown" only when purchased or at_15 is missing."""
    if stage == "OPERATING":
        return "n/a"
    if not isinstance(v, dict):
        return "unknown"
    isint = lambda x: isinstance(x, int) and not isinstance(x, bool)
    at15 = (v.get("users") or {}).get("at_15")
    need = v.get("need_adopting") if stage in ("NOT_STARTED", "ONBOARDING") else v.get("need_operating")
    if not isint(v.get("purchased")) or not isint(at15) or not isint(need):
        return "unknown"
    return max(0, need - at15)

sk_ids = [i for i, ac in accts.items() if _studio_kre(ac)]
unknown_counts = collections.Counter()
not_in_scan_start = []  # Adopting accounts: not covered by scan_start by design, their unfed fields are unknown
was_operating = []  # accounts that were Operating and are not any more (internal flag wo)
skipped_nc = []  # accounts that do not count in stage totals and are not Studio + KRE (program unknown): not on the board, listed in the report
for i, ac in accts.items():
    sk = _studio_kre(ac)
    if not sk and ac.get("counted_in_stage_totals") is False:
        skipped_nc.append(i); continue
    stage = ac.get("stage")
    series = WA.get(i)
    if series:
        series = sorted(series, key=lambda r: r[0])
        last = series[-1]
        stage, status, purchased = last[5], last[6], last[7]
    else:
        status, purchased = ac.get("status"), (pc.get(i, {}) or {}).get("s")
        if i in WA or W:
            stale["scan_weeks"].append(i)
    if sk:
        stage = "ONBOARDING"  # Studio + KRE accounts are never counted in Adopting or Operating
    if stage == "OPERATING":
        r = pop.get(i)
        first = OP.get(i) or (r[3] if r else None)
        if first is None:
            stale["scan_operating"].append(i); first = int(asof or 0)
        lic = int(float(purchased)) if purchased else (r[4] if r else 0)
        operating.append([int(i), ac["name"], ac["team"], int(first), lic, status or (r[5] if r else "red")])
        continue
    c = dict(DEFAULT); c.update(pc.get(i, {}))
    if i not in pc: new_ids.append(i)
    unk = []
    o = ac.get("owns", {})
    c.update(id=i, n=ac["name"], tm=ac["team"], sku=ac["sku"], st=ac["subscription_start"][:10],
             ks=o.get("studio", {}).get("owned") is True, kr=bool(o.get("runtime_engine", {}).get("owned")),
             tc=bool(o.get("testcloud", {}).get("owned")))
    c["t5"] = not c["tc"]
    c.pop("hd", None); c.pop("pkg", None)   # never carry hold/package over from the previous board_data
    if "e" in (ac.get("program_rules") or []) and ac.get("program") == "true_automation":   # rule (e), Linh 2 Dec 2026: Studio Enterprise in the SKU -> True Automation package; email held for the Onboarding group
        c["pkg"] = "True Automation"
        if (HOLDS or {}).get(i): c["hd"] = HOLDS[i].get("reason") or "licence mismatch"
    c.pop("sp", None); c.pop("si", None)
    sp = SUPPORT.get(i)
    if sp and any((sp.get("groups") or {}).get(g) for g in ("pending", "open", "eng", "review")):   # email topic, never a hold (Linh, 3 Dec 2026); status group, age, IsEscalated, KSR keys only; never case text
        g = sp["groups"]
        c["sp"] = dict(p=g.get("pending", 0), o=g.get("open", 0), e=g.get("eng", 0), r=g.get("review", 0), age=sp["oldest_age_days"], esc=bool(sp["any_escalated"]), mb=bool(sp.get("may_block_issue")), sr=sum(1 for x in sp["cases"] if x.get("stale_review")), sa=max([x["age_days"] for x in sp["cases"] if x.get("stale_review")] or [0]),
                       ksr=sorted({k for x in sp["cases"] if x["group"] in ("pending", "open", "eng", "review") for k in x["ksr"]}, key=lambda k: int(k.split("-")[1])),
                       cn=[x["num"] for x in sp["cases"] if x["group"] in ("pending", "open", "eng", "review") and x.get("num")])
    if SCHED.get(i):
        c["si"] = [dict(c=x.get("cause"), l=x.get("label"), n=x.get("project_count"), lp=x.get("last_ping_date"), np=x.get("non_scheduled_runs_proxy")) for x in SCHED[i]]
    if series:
        c["h"] = [[str(r[0]), int(r[1] or 0), r[2], r[3], r[4] or "red", r[5]] for r in series][-12:]  # week ids as text
        c["stg"], c["c"], c["w"] = stage, status, int(series[-1][1] or 0)
        c["s"] = float(purchased or c.get("s") or 0)
    else:
        c.setdefault("s", 0); c.setdefault("w", 0); c["stg"] = c.get("stg") or stage; c["c"] = c.get("c") or status
    # Linh, 2 Dec 2026: the board keeps the warehouse stage; an account that was Operating and fell back gets the internal flag `wo` (last Operating week)
    # and it does not count toward the Operating target
    c["wo"] = None
    if series and not sk:
        op_weeks = [r[0] for r in series if r[5] == "OPERATING"]
        if op_weeks and series[-1][5] != "OPERATING":
            c["wo"] = str(max(op_weeks)); was_operating.append(i)
    if sk:
        c["stg"] = "ONBOARDING"; c["prog"] = "studio_kre"
        # no scan_start signals exist for Studio + KRE: licences, logins and True Platform activity are unknown, not zero
        for f in ("lic", "ev", "l14", "a14", "su", "tx", "tup", "un", "cd", "cn", "u8", "t4", "tr", "rw", "pr", "as", "tg"):
            c[f] = DEFAULT[f]; unk.append(f)
        m = SK.get(i)
        if m:
            c["m"] = [m.get("m1"), m.get("m2"), m.get("m3"), m.get("m4")]
            c["sx"] = int(m.get("runs_28d") or 0); c["last_run"] = m.get("last_run"); c["trial"] = m.get("tp_trial")
        else:
            c["m"] = ["unknown"] * 4; stale["scan_studio_kre"].append(i)
        c["sg"] = "Uses Studio, not in True Platform" if c.get("sx") else "No recent activity (28 days)"
    elif i in S:
        for k, v in S[i].items():
            if k in ("need", "first_action", "new_seats"):
                c[k] = v
            elif k in DEFAULT:
                if v == "unknown" or (isinstance(v, list) and "unknown" in v):
                    if k in TEXT_UNKNOWN_OK:
                        c[k] = "unknown"
                    else:  # template would treat the string as a real value: keep a neutral number and flag it
                        c[k] = [0 if x == "unknown" else x for x in v] if isinstance(v, list) else DEFAULT[k]
                    unk.append(k)
                else:
                    c[k] = v
        for k in ("rw", "pr", "as"):  # not in the scan at all: unknown, never a stale value
            if k not in S[i]:
                c[k] = "unknown"; unk.append(k)
    else:
        if c["stg"] in ("NOT_STARTED", "ONBOARDING"):
            stale["scan_start"].append(i)  # should be in scan_start: a real gap
        else:
            not_in_scan_start.append(i)  # Adopting accounts are covered by scan_adopting, not scan_start
            for f in ("ev", "l14", "a14", "su", "sx", "tx", "tup", "un", "cd", "cn", "u8", "t4", "tr", "tg", "rw", "pr", "as"):
                c[f] = "unknown" if f in TEXT_UNKNOWN_OK else DEFAULT[f]; unk.append(f)
            ent = ((AD or {}).get("accounts") or {}).get(i)
            if ent and isinstance(ent.get("us"), list) and isinstance(ent["us"][0], int):
                c["lic"] = ent["us"][0]  # licensed users now, from adopting-scan-next-feature
            else:
                c["lic"] = DEFAULT["lic"]; unk.append("lic")
    # reassignment has no working signal; new seats come from the seat-scanner events
    # Recent Migration (Gen 3), Linh 2 Dec 2026: dim_account.migrated_at via start-scan-signals (scan_start: migration_recent, window 28 days).
    _ms = S.get(i) if isinstance(S, dict) else None
    if isinstance(_ms, dict) and isinstance(_ms.get("migration_recent"), bool):
        _tg = list(c.get("tg") or [0, 0, 0, 0]); _tg[3] = 1 if _ms["migration_recent"] else 0; c["tg"] = _tg
        if _ms.get("migrated_at"): c["migrated_at"] = str(_ms["migrated_at"])[:10]
    elif sk or c.get("stg") == "ADOPTING":
        c["mg"] = "n/a"  # Linh 2 Dec 2026: Studio + KRE and Adopting accounts are not counted for Recent Migration
    else:
        unk.append("mg")
    # License Reassignment (Linh, 2 Dec 2026): the label comes from start-scan-new-seats (scan_seats.json).
    # Scan missing -> unknown. Scan ran with a list -> count (0 when none). The scan itself says "unknown" -> unknown, because
    # the removal signal does not work and a 0 would claim "none found" without a working signal.
    _lr = (SEATS or {}).get("license_reassignment") if isinstance(SEATS, dict) else None
    if isinstance(_lr, list):
        _ids = {str(e.get("account_id")) for e in _lr if isinstance(e, dict)}
        c["ra"] = 1 if i in _ids else 0
    else:
        c["ra"] = 0; unk.append("ra")
    ev = [e for e in SE.values() if str(e.get("account_id")) == i and e.get("item") == "New License Assignment" and e.get("status") != "dropped"]
    if ev and not sk:
        c["new_seats"] = [len(ev), min(str(e.get("seat_created_at") or "")[:10] for e in ev)]
        tg = list(c.get("tg") or [0, 0, 0, 0]); tg[0] = 1; c["tg"] = tg
    if not sk:
        c["uneed"] = users_needed(c["stg"], (SC or {}).get(i))
        if c["uneed"] == "unknown":
            unk.append("uneed")
    c["unk"] = sorted(set(unk))
    for f in c["unk"]:
        unknown_counts[f] += 1
    c["rq"] = int(c["s"]) // 2 + 1
    c["gp"] = max(0, c["rq"] - c["w"])
    d = (TODAY - datetime.date.fromisoformat(c["st"])).days
    c["d"], c["wk"] = d, d // 7 + 1
    if not sk:
        c["sg"] = sgf(c)
    cohort.append(c)

stale = {k: (v if len(v) < 6 else v[:5] + ["... %d more" % (len(v) - 5)]) for k, v in stale.items()}
def _d(x):
    try: return datetime.date.fromisoformat(str(x)[:10])
    except Exception: return None
_sm = (load(L / "scan_start.json", {}) or {}).get("_meta", {}) or {}
_sit = load(ROOT / "adopting" / "situation_map.json", {}) or {}
_ftm = (FC or {}).get("_meta", {}) or {}
_ftd = [_d(v) for v in (_ftm.get("covered_releases") or {}).values() if _d(v)]
_sitf = ROOT / "adopting" / "situation_map.json"
SOURCES = {"cases_to": (_d(_sm.get("date")) or _d(_sm.get("generated_at")) or TODAY).isoformat(),
           "situations_n": sum(x.get("accounts", 0) for x in (load(L / "scan_situations.json", {}) or {}).get("situations", [])) or sum(x.get("c", 0) for x in _sit.get("situations", [])),
           "situations_date": (_d(((load(L / "scan_situations.json", {}) or {}).get("_meta") or {}).get("generated_at")) or (datetime.date.fromtimestamp(_sitf.stat().st_mtime) if _sitf.exists() else None) or TODAY).isoformat(),
           "features_to": max(_ftd).isoformat() if _ftd else None, "accounts_in_cohort": len(cohort)}
# True Manual M1 note (Linh, 2 Dec 2026): counts from stage_scan.json (M1 = step check q), never typed
_ssx = load(L / "stage_scan.json", {}) or {}
_tm = [v for k, v in _ssx.items() if k != "_meta" and isinstance(v, dict) and v.get("program") == "true_manual"]
SOURCES["tm_m1_met"] = sum(1 for v in _tm if ((v.get("signals") or {}).get("milestones") or {}).get("m1") is True)
SOURCES["tm_total"] = len(_tm)
# True Manual M1 and M2 on the board milestones (Linh, 2 Dec 2026): from stage_scan.json (M1 = step check q, M2 = step r); M3 and M4 stay usage-derived
MODEL = MR.load_model()
_ACC = load(ROOT / "data" / "accounts.json", {}) or {}
for _c in cohort:
    for _k in ("rt", "fx", "fxd", "sps", "spf"): _c.pop(_k, None)   # never carry the route or conflicts over from the previous board_data
    _v = _ssx.get(str(_c["id"]))
    if isinstance(_v, dict) and _v.get("program") == "true_manual":
        _mm = (_v.get("signals") or {}).get("milestones") or {}
        _c["mt"] = [_mm.get("m1") if isinstance(_mm.get("m1"), bool) else "unknown", _mm.get("m2") if isinstance(_mm.get("m2"), bool) else "unknown"]
    if isinstance(_v, dict) and _v.get("program") in ("true_automation", "true_manual"):
        _mm = (_v.get("signals") or {}).get("milestones") or {}
        _c["m"] = [_mm.get("m%d" % k) if isinstance(_mm.get("m%d" % k), bool) else "unknown" for k in (1, 2, 3, 4)]   # Done-when proof (stage_scan m1..m4): the board milestone flags
        _r = MR.route(MODEL, _v["program"], _v, (SC or {}).get(str(_c["id"])), {"ks": _c.get("ks"), "tup": _c.get("tup"), "rw": _c.get("rw"), "id": _c["id"]})
        if _r:
            _c["rt"] = {k: _r[k] for k in ("c", "t", "pk", "habit", "reopened", "setup", "cur", "omit", "empty", "later", "reached", "sentence", "evcls", "insufficient") if k in _r}
            if _r.get("insufficient"): _c["hd"] = "insufficient evidence: step %s can be done by hand and leaves no signal" % "/".join(_r["insufficient"])   # Hold, validate (Linh 3 Dec 2026)
            if _r["fx"]: _c["fx"] = _r["fx"]   # fail closed: needs fix (internal), never the email
            if _r["fx"]:
                _st = ((SC or {}).get(str(_c["id"])) or {}).get("steps") or {}; _stp = MODEL[MR.PROG[_v["program"]]]
                _c["fxd"] = [{"s": x, "t": _stp[x]["do"], "ev": ((_st.get(x) or {}).get("evidence") or "")[:220], "inv": _stp[x].get("investigate", "")} for x in _r["fx_steps"]]
                _ac = _ACC.get(str(_c["id"])) or {}
                _sx = SUPPORT.get(str(_c["id"]))
                if _sx: _c["spf"] = {"g": _sx.get("groups") or {}, "age": _sx.get("oldest_age_days"), "ksr": sorted({k for x in _sx["cases"] for k in x["ksr"]}, key=lambda k: int(k.split("-")[1])), "cn": [x["num"] for x in _sx["cases"] if x.get("num")]}   # all open case groups (also 'other'), status group and age only
                _c["sps"] = bool(_ac.get("counted_in_stage_totals") and _ac.get("stage") in ("NOT_STARTED", "ONBOARDING"))   # support cases were pulled for this account
board = {"sources": SOURCES, "asof_week": str(asof), "activity_to": str(act_to), "cohort": cohort, "operating": sorted(operating, key=lambda r: (r[3], r[0]))}

# archive the previous file, then write
if (ROOT / "data" / "board_data.json").exists():
    arc = ROOT / "out" / "archive" / a.date; arc.mkdir(parents=True, exist_ok=True)
    dst = arc / "board_data.json"
    n = 1
    while dst.exists():  # never overwrite an archive file: keep every earlier copy under a numbered name
        dst = arc / ("board_data_%d.json" % n); n += 1
    shutil.copy(ROOT / "data" / "board_data.json", dst)
json.dump(board, open(ROOT / "data" / "board_data.json", "w"), separators=(",", ":"), ensure_ascii=False)

# blocks for the other tabs
BL.mkdir(parents=True, exist_ok=True)
def wblk(n, v): json.dump(v, open(BL / (n + ".json"), "w"), separators=(",", ":"), ensure_ascii=False)
ids = {c["id"] for c in cohort}
SA = load(ROOT / "programs" / "step_actions.json", {}) or {}
PROGKEY = {"True Automation": "true_automation", "True Manual": "true_manual"}
AIP = load(ROOT / "programs" / "ai_pairs.json", {}) or {}
AIT = ((SA.get("_meta") or {}).get("ai_titles")) or {}
def _ai(prog, video, step, jira):
    """With-AI videos for one step, from programs/ai_pairs.json by_step[program]['M<milestone>:<step>'] (one pair list per step, never by video id; Linh, 3 Dec 2026),
    each with its 'when to use' label. A video that needs Jira is kept only when Jira is connected for the account (True Manual step s done). None = no pair."""
    pk = PROGKEY.get(prog) or ""
    ms = ((MODEL.get(pk) or {}).get(step) or {}).get("milestone")
    ids = ((AIP.get("by_step") or {}).get(prog) or {}).get("M%s:%s" % (ms, step)) if ms else None
    out = []
    for i in (ids or []):
        lb = (AIP.get("labels") or {}).get(i) or {}
        if lb.get("needs") == "jira" and not jira: continue
        out.append({"v": i, "t": AIT.get(i, ""), "w": lb.get("when", "")})
    return out or None
def _sc_entry(v):
    """step_check.json (2026-12-01 shape: do and first nested under `next`, `first` items are {step, text, video})
    -> the shape the board template reads: do (text), first (list of texts), flags, unknown, gap, u15."""
    nx = v.get("next") or {}
    do = nx.get("do") or v.get("do")
    first = nx.get("first") if "first" in nx else v.get("first")
    texts = []
    for f in (first or []):
        t = f.get("text") if isinstance(f, dict) else str(f)
        if t and v.get("program") == "True Manual" and isinstance(f, dict) and f.get("step") in ("q", "r", "s", "t", "u"):
            t += " (based on 1 Dec statuses)"  # Linh, 2 Dec 2026: q-u definitions not pasted yet
        texts.append(t)
    do = MR.fix_singular(MODEL, do); texts = [MR.fix_singular(MODEL, t) for t in texts]
    out = {"do": do or "", "first": [t for t in texts if t], "flags": v.get("flags") or [],
           "unknown": (v.get("program") == "unknown") or not do, "gap": v.get("gap") or ""}
    if isinstance(nx.get("options"), dict):
        out["opt"] = json.loads(json.dumps(nx["options"]))  # without AI / with AI, Linh 2 Dec 2026
        wa = out["opt"].get("without_ai")
        if isinstance(wa, dict) and wa.get("text"): wa["text"] = MR.fix_singular(MODEL, wa["text"])
        ai_ = out["opt"].get("with_ai")
        if isinstance(ai_, dict) and ((AIP.get("labels") or {}).get(ai_.get("alt_video")) or {}).get("needs") == "jira": ai_.pop("alt_video", None)   # Jira video only with confirmed Jira
        fs = (first or [{}])[0] if first and isinstance(first[0], dict) else {}
        ai0 = _ai(v.get("program"), (out["opt"].get("without_ai") or {}).get("video"), fs.get("step"), ((v.get("steps") or {}).get("s") or {}).get("status") == "done")
        if ai0: out["opt"]["with_ai"] = ai0   # list of {v, t, w}; the Jira video only when Jira is connected
        if nx.get("who"): out["who"] = nx["who"]
        if nx.get("milestone") is not None: out["ms"] = nx["milestone"]  # milestone that owns next.first (1 to 4): the email bar reads only this (Linh, 2 Dec 2026)  # recipient role of the first missing step (Account Admin for admin-only steps)
    u = v.get("u15")
    if isinstance(u, (int, float)) and not isinstance(u, bool):
        out["u15"] = u
    # the step-checker's own target (suggestion target) and the users needed by that target, shown next to the stage-based figure
    t = v.get("target"); at15 = (v.get("users") or {}).get("at_15")
    nd = v.get("need_adopting") if t == "adopting" else v.get("need_operating") if t == "operating" else None
    if t in ("adopting", "operating"):
        out["tgt"] = t
        if isinstance(nd, int) and isinstance(at15, int) and not isinstance(at15, bool):
            out["tn"] = max(0, nd - at15)
    return out
_ACC = load(ROOT / "data" / "accounts.json", {}) or {}
def _plan(model):
    """Programs tab, generated only from programs/model.json: week n = milestone n; every item is a model step (plan_only steps are guide-only)."""
    T = model["videos"]; PP = model["plan"]; LB = model["ai_pairs"].get("labels") or {}; LK = model["ai_pairs"].get("by_step") or {}
    out = {}
    for key, pk, lk in (("True Automation", "true_automation", "True Automation"), ("Studio + Runtime Engine", "studio_kre", "Studio + KRE"), ("True Manual", "true_manual", "True Manual")):
        steps = model[pk]; weeks = []
        for n in range(1, 5):
            ms = model["milestones"][pk][str(n)]; items = []
            for sid, d in steps.items():
                if d["milestone"] != n: continue
                ai = list(d.get("with_ai") or [])
                v = []
                if d.get("video"): v.append({"id": d["video"], "t": T[d["video"]], "x": "", "a": 0 if ai else None})
                for i in ai:
                    lb = LB.get(i) or {}
                    v.append({"id": i, "t": T[i], "x": "(" + lb.get("when", "") + (", " if lb.get("when") and lb.get("needs") else "") + (PP["jira_note"] if lb.get("needs") == "jira" else "") + ")" if (lb.get("when") or lb.get("needs")) else "", "a": 1})
                for i in d.get("alt_videos") or []:
                    if i not in ai: v.append({"id": i, "t": T[i], "x": "", "a": None})
                if not v: v = [{"m": 1, "t": PP["missing_video"], "x": "", "d": ([{"t": PP["docs_label"], "u": d["doc"]}] if d.get("doc") else [])}]
                items.append({"t": d["do"], "v": v, "n": d.get("table_label", ""), "c": [], "w": d["watu"]})
            weeks.append({"w": "Week %d" % n, "m": ms["name"], "i": items, "note": (PP.get("week_note", {}).get(key, {}) or {}).get(str(n), "")})
        cnt = sum(1 for c in cohort if ((_ACC.get(str(c["id"])) or {}).get("program") == pk))
        out[key] = {"wl": PP["watu_label"], "note": PP["notes"][key].format(n=cnt), "n": cnt, "nc": 1 if pk == "studio_kre" else 0, "weeks": [w for w in weeks if w["i"]]}
    return out
wblk("msinfo", {"m": {PL: MODEL["milestones"][k] for PL, k in (("True Automation", "true_automation"), ("True Manual", "true_manual"), ("Studio + Runtime Engine", "studio_kre"))}, "email": MODEL["email"], "videos": MODEL["videos"], "plan": _plan(MODEL), "roles": MODEL["roles"], "video_urls": MODEL["video_urls"], "video_url_default": MODEL["video_url_default"]})
if SC: wblk("scdata", {k: _sc_entry(v) for k, v in SC.items() if k != "_meta" and k in ids and isinstance(v, dict)})
scope = [c for c in cohort if c.get("prog") != "studio_kre"]
# The template labels gp2[0] "counted actions still missing" (users needed x 15 actions each, as in the previous block).
# gp2[1] (best week of the last 4) has no source yet: "unknown". An account with unknown users needed gets no entry, which the template shows as unknown.
gp2 = {c["id"]: [c["uneed"] * 15, "unknown"] for c in scope if isinstance(c.get("uneed"), int)}
no_need = [c["id"] for c in scope if not isinstance(c.get("uneed"), int)]
wblk("gp2", gp2)
fa = {c["id"]: c["first_action"] for c in scope if c.get("first_action")}
wblk("fa", fa)
# Email send log for the Milestone tracker (Linh, 3 Dec 2026): data/actions.json = {account_id: [{date, kind}]}, dates and kinds only, never email text or addresses.
# kind: M1..M4 (milestone email), FU1..FU3 (follow-up), seat_plan (new person plan). Reply and support entries are not emails we sent and are left out of this block.
# Without the file the board says "not connected" and shows no status (never "none sent"). Bad entries are dropped and counted in the assembly report.
_AK = {"M1", "M2", "M3", "M4", "FU1", "FU2", "FU3", "seat_plan", "SENT"}   # SENT = verified send whose type is not determined
_ap = ROOT / "data" / "actions.json"
_acts, _bad_acts = {}, 0
if _ap.exists():
    _raw = load(_ap, {}) or {}
    for _id, _L in _raw.items():
        if _id.startswith("_") or _id not in ids or not isinstance(_L, list): continue
        for _e in _L:
            if isinstance(_e, dict) and _e.get("kind") in _AK and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(_e.get("date", ""))):
                _acts.setdefault(_id, []).append([_e["date"], _e["kind"]])
            elif isinstance(_e, dict) and _e.get("kind") in ("reply", "support"): pass
            else: _bad_acts += 1
    for _L in _acts.values(): _L.sort()
# Coverage comes from data/history_coverage.json (derived from the operational ledger by ops_reconcile_sent.py). 'complete' lists accounts whose relevant history is verified complete;
# an account outside it with no send shows "History incomplete", never "Not emailed yet".
_cp = ROOT / "data" / "history_coverage.json"; _cv = (load(_cp, {}) or {}) if _cp.exists() else {}
wblk("acts", {"connected": _ap.exists(), "by": _acts, "complete": [i for i in (_cv.get("verified_absence_accounts") or []) if i in ids], "mailbox_last": ((_cv.get("_meta") or {}).get("mailbox_window") or {}).get("last"),
              "channels_confirmed": bool((_cv.get("_meta") or {}).get("counted_channels_confirmed"))})
ns = {c["id"]: c["new_seats"] for c in scope if isinstance(c.get("new_seats"), list)}
wblk("ns", ns)
if CH is not None: wblk("chg", CH)
# Account profile block for the local board drawer (Linh, 2 Dec 2026). Customer data: written to the gitignored data/board_blocks/profile.json only.
_pf = load(ROOT / "data" / "account_profile.json", None)
_pblk = {}
if isinstance(_pf, dict):
    for _k, _v in _pf.items():
        if _k == "_meta" or not isinstance(_v, dict): continue
        _a = _v.get("arr")
        _mb = []
        _mp = 0
        for _m in ((_v.get("members") if isinstance(_v.get("members"), list) else []) or []):
            if _m.get("status"): _mp += 1; continue  # warehouse-only members: pending data-team confirmation, never on the board (Linh, 2 Dec 2026)
            _pr = ["%s: %s" % (x.get("project"), x.get("role")) if isinstance(x, dict) else str(x) for x in (_m.get("project_roles") or [])]
            _mb.append([_m.get("name"), _m.get("email"), _m.get("account_role"), _pr, _m.get("licence_status"), _m.get("last_active"),
                        _m.get("flags") or [], _m.get("recipient_allowed"), _m.get("opted_out")])
        _e = _v.get("expiry")
        _pblk[_k] = {"arr": (_a.get("value") if isinstance(_a, dict) else _a), "ex": (_e.get("value") if isinstance(_e, dict) else _e),
                     "sku": _v.get("sku"), "mb": _mb, "mp": _mp, "un": _v.get("unknown") or {}, "tp": ([_v["true_platform_projects"].get("count") or 0, _v["true_platform_projects"].get("first_names") or []] if isinstance(_v.get("true_platform_projects"), dict) else None)}
_pm = ((_pf or {}).get("_meta") or {}).get("true_platform_projects") if isinstance(_pf, dict) else None
if _pblk and _pm: _pblk["_meta"] = {"projects_source": _pm.get("source")}
wblk("profile", _pblk)
if not _pblk: stale.setdefault("account_profile", []).append("data/account_profile.json missing or empty: drawer shows 'profile not built'")
if AD and AD.get("accounts"):
    old = load(BL / "adopt12.json", {"catalog": {}, "acc": {}})
    acc = json.loads(json.dumps(AD["accounts"]))
    prov = []
    for i, x in acc.items():  # the template prints nx; the provisional flag travels in the text
        nf = x.get("next_feature") or {}
        if nf.get("provisional") and not str(x.get("nx", "")).startswith("(provisional)"):
            x["nx"] = "(provisional) " + str(x.get("nx", "")); prov.append(i)
    def _nojira(o):   # the Jira with-AI video only with confirmed Jira (programs/ai_pairs.json labels needs: jira); the same rule everywhere
        if isinstance(o, dict):
            if ((AIP.get("labels") or {}).get(o.get("alt_video")) or {}).get("needs") == "jira": o.pop("alt_video", None)
            for v in o.values(): _nojira(v)
        elif isinstance(o, list):
            for v in o: _nojira(v)
        return o
    wblk("adopt12", _nojira({"catalog": AD.get("catalog") or old.get("catalog", {}), "acc": acc}))
_adv = load(L / "adopting_advice.json")   # Product Adoption Advisor (shadow), scripts/adopting_advisor.py
_know = load(ROOT / "adopting" / "feature_knowledge.json", {}) or {}
if _adv and _adv.get("records"):
    _keep = ("record_id", "gap_type", "outcome", "workflow", "situation", "facts", "confirmed_needs_note", "inferred_opportunities", "hypotheses", "unknowns", "member_factors", "roles_not_used", "weakest_activity",
             "people_lever", "existing_recommendation", "selected", "why_selected", "alternatives", "expected_behavior", "operating_note", "with_ai_option", "kb_gaps", "verify", "reason", "package_conflict", "prerequisite_first", "candidate_order_rule", "participation", "chain", "recommendation_kind", "feature_held", "feature_outcome", "operating_gap", "in_scope", "comparison", "feature_authorized", "feature_authorization_note", "feature_not_offered", "selection_evidence", "considered_not_retained")
    _acc_p = ROOT / "out" / "latest" / "adopting_acceptance.json"; _acc = (load(_acc_p, {}) or {}).get("accounts") or {}
    wblk("adv", {"portfolio": _adv["portfolio"], "meta": _adv["_meta"], "acc": {r["account_id"]: dict({k: r[k] for k in _keep if k in r}, acceptance=_acc.get(r["account_id"])) for r in _adv["records"]},
                 "know": {k: {x: v[x] for x in ("situations", "roles", "outcome", "entitlement", "requires", "complements", "adoption_evidence", "do_not_recommend_when", "use_step", "class", "class_reason", "problem", "workflows", "additional_needs") if x in v} for k, v in (_know.get("features") or {}).items()}})
else:
    wblk("adv", {"portfolio": None, "meta": {}, "acc": {}, "know": {}})
if FC:
    old = load(BL / "fd.json", {}); fd = {}
    for p in ("ta", "tm", "st", "tc"):
        rows = {f["name"]: [f["level"], f["name"], f["what_it_does"], f["when_to_use"], f["how_to_use"], f["signal"], f["next_step"], f["video"],
                            f["counted_for_operating"], f["counted_note"], f["released"]] for f in FC.get(p, [])}
        order = [r[1] for r in old.get(p, []) if r[1] in rows] + [n for n in rows if n not in {r[1] for r in old.get(p, [])}]
        fd[p] = [rows[n] for n in order]
    wblk("fd", fd)
    wblk("docs", {"%s|%s" % (p, f["name"]): f["docs"] for p in ("ta", "tm", "st", "tc") for f in FC.get(p, []) if f.get("docs")})
if LM:
    wblk("ld", [[r["product"], r["name"], r["phase"], r["order"], r["role"], r["benefit"], r["required"], r["reason"], r["appeal"], r["appeal_why"]] for r in LM["rows"]])
SS = load(L / "scan_situations.json")
sit_rows = SM["situations"] if SM else None
sit_note = "adopting/situation_map.json (23 Nov counts; scan_situations.json missing)"
if SM and SS and isinstance(SS.get("situations"), list):
    by_name = {str(x.get("name")): x for x in SS["situations"]}
    if all(str(s_.get("s")) in by_name for s_ in SM["situations"]):  # same situations as the map: use the scan counts
        sit_rows = [dict(s_, c=by_name[str(s_["s"])].get("accounts", s_.get("c"))) for s_ in SM["situations"]]
        sit_note = "out/latest/scan_situations.json"
    else:
        sit_note = "adopting/situation_map.json (scan_situations.json names do not match the map)"
if sit_rows: wblk("sd", sit_rows)

def _src_date(rel):
    p = ROOT / rel
    if not p.exists(): return None
    d = None
    if p.suffix == ".json":
        try:
            j = json.load(open(p)); m = j.get("_meta") if isinstance(j, dict) else None
            if isinstance(m, dict):
                for k in ("generated_at", "generated", "run_date", "date", "last_scan", "updated"):
                    d = _d(m.get(k)) if m.get(k) else None
                    if d: break
        except Exception: pass
    return d or datetime.date.fromtimestamp(p.stat().st_mtime)
def _fmt(d): return "%d %s %d" % (d.day, MON[d.month - 1], d.year)
secs, fresh, stale_plain = [], {}, []
tbl = ROOT / "docs" / "board_sections.md"
for line in (tbl.read_text().splitlines() if tbl.exists() else []):
    cells = [x.strip() for x in line.strip().strip("|").split("|")] if line.startswith("|") else []
    if len(cells) != 8 or not re.match(r"^[a-z]{2}-", cells[0]): continue
    key, tab, sec, _data, files, agents, maxage, kind = cells
    srcs = [f.strip() for f in files.split(";") if f.strip() and f.strip().lower() != "none"]
    dates = {f: _src_date(f) for f in srcs}
    known = [d for d in dates.values() if d]
    oldest = min(known) if known else None
    ma = int(maxage) if maxage.isdigit() else None
    age = (TODAY - oldest).days if oldest else None
    if kind == "static": status = "static"
    elif oldest is None or len(known) < len(srcs): status = "stale"
    else: status = "stale" if (ma is not None and age > ma) else "live"
    since = (oldest + datetime.timedelta(days=ma + 1)) if (status == "stale" and oldest and ma is not None) else None
    secs.append({"key": key, "tab": tab, "section": sec, "kind": kind, "max_age_days": ma, "status": status,
                 "updated": oldest.isoformat() if oldest else None, "age_days": age, "stale_since": since.isoformat() if since else None,
                 "feeder": agents, "sources": [{"file": f, "date": dates[f].isoformat() if dates[f] else None,
                                                  "age_days": (TODAY - dates[f]).days if dates[f] else None} for f in srcs]})
    fresh[key] = {"status": status, "updated": _fmt(oldest) if oldest else None, "stale_since": _fmt(since) if since else None}
    if status == "stale":
        miss = [f for f, d in dates.items() if not d]
        stale_plain.append("%s, %s: stale%s. %s Max age %s days. Feeder: %s." % (tab, sec,
            (" since " + _fmt(since)) if since else "",
            ("Source file missing: " + ", ".join(miss) + ".") if miss else ("Oldest source %s was last updated %s." % (min((f for f, d in dates.items() if d == oldest), default="?"), _fmt(oldest))),
            ma, agents))
wblk("fresh", fresh)
report = {"date": a.date, "asof_week": str(asof), "cohort": len(cohort), "operating": len(operating),
          "stages": dict(collections.Counter(c["stg"] for c in cohort)), "new_accounts": new_ids,
          "not_on_board_not_counted": skipped_nc, "was_operating_not_operating_now": was_operating, "studio_kre_on_board": len(sk_ids), "studio_kre_m1_true": sum(1 for c in cohort if c.get("prog") == "studio_kre" and c["m"][0] is True),
          "studio_kre_m2_true": sum(1 for c in cohort if c.get("prog") == "studio_kre" and c["m"][1] is True),
          "unknown_fields_by_account_count": dict(unknown_counts), "adopting_accounts_not_in_scan_start_fields_unknown": len(not_in_scan_start),
          "section_freshness": secs, "section_status_counts": dict(collections.Counter(x["status"] for x in secs)), "stale_sections_plain": stale_plain, "need_unknown_accounts": no_need,
          "provisional_adopting_picks": sorted(prov) if AD and AD.get("accounts") else [], "stale_inputs": stale, "send_log": {"connected": _ap.exists(), "accounts_with_emails": len(_acts), "dropped_entries": _bad_acts},
          "blocks_written": sorted(p.stem for p in BL.glob("*.json"))}
L.mkdir(parents=True, exist_ok=True)
json.dump(report, open(L / "board_assembly_report.json", "w"), indent=1)
print(json.dumps({k: report[k] for k in ("asof_week", "cohort", "operating", "stages", "studio_kre_on_board", "unknown_fields_by_account_count")}), "| stale:", {k: len(v) for k, v in stale.items()} or "none")
