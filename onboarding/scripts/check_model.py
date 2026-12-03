#!/usr/bin/env python3
"""Schema, referential integrity and hard-coding lint for programs/model.json (Linh, 3 Dec 2026).
Exit 0 = ok; exit 1 = failures listed (stderr). Run from the repo root: python3 onboarding/scripts/check_model.py
1. Schema: every step has a milestone (1 to 4), an evidence source, a product, a clause and a done text; videos or an explicit single option;
   every video id (step video, with-AI, labels, titles) exists in the video library (model.videos); requires points to real steps of the same program;
   every milestone has name, product and reached_text; generated views (step_actions.json, ai_pairs.json) equal the export of the model.
2. Lint: a milestone name, reached_text, step text (do, first, clause, done_text) or 'reach when' sentence typed in board_template.html,
   assemble_board_data.py, check scripts, build_board.py or the stage_scan _meta is a failure: edit the model instead."""
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model_export import views
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(R, *a)
errs = []
m = json.load(open(P("programs", "model.json")))
V = m.get("videos") or {}
PROGS = ("true_automation", "true_manual")
def need(ok, msg):
    if not ok: errs.append(msg)
for pg in PROGS:
    steps = m.get(pg) or {}
    need(bool(steps), "%s has no steps" % pg)
    for k, s in steps.items():
        w = "%s.%s" % (pg, k)
        need(isinstance(s.get("milestone"), int) and 1 <= s["milestone"] <= 4, w + ": milestone 1 to 4 missing")
        for f in ("evidence_source", "product", "clause", "done_text", "do", "first", "who"):
            need(bool(s.get(f)), "%s: %s missing" % (w, f))
        need(bool(s.get("video")) or bool(s.get("with_ai")) or bool(s.get("single_option")), w + ": no video, no with-AI video and no explicit single_option")
        need("with_ai" in s, w + ": with_ai list missing (empty list plus single_option for a deliberate single option)")
        if not s.get("with_ai"): need(bool(s.get("single_option")), w + ": no with-AI video and no single_option reason")
        for vid in [s.get("video")] + list(s.get("with_ai") or []) + [x for x in (s.get("variant_stopped") or {}).values() if isinstance(x, str) and re.fullmatch(r"[\w-]{11}", x)]:
            if vid: need(vid in V, "%s: video id %s is not in the video library" % (w, vid))
        for r in s.get("requires") or []:
            need(r in steps and r != k, "%s: requires %s is not a step of %s" % (w, r, pg))
        for f in ("do", "first", "clause", "done_text"):
            need(len(str(s.get(f, "")).split()) <= 20, "%s: %s is over 20 words" % (w, f))
        bs = (m["ai_pairs"].get("by_step") or {}).get({"true_automation": "True Automation", "true_manual": "True Manual"}[pg], {})
        key = "M%d:%s" % (s["milestone"], k)   # the AI pair is keyed by program, milestone and step, never by video id (Linh, 3 Dec 2026)
        need(list(bs.get(key, [])) == list(s.get("with_ai") or []), "%s: with_ai differs from ai_pairs by_step %s" % (w, key))
        need("watu" in s and s["watu"] in ("yes", "no"), w + ": watu (Counts toward Operating) must be yes or no (Linh, 3 Dec 2026: never unknown)")
        if s.get("requires_ownership"): need(bool(s.get("plan_only")) and bool(s.get("table_label")), w + ": a step with requires_ownership is guide only and needs a table_label")
# No video id in two steps of the same program unless model.video_reuse marks the reuse as intentional (Linh, 3 Dec 2026)
_ok = {(r["program"], r["video"], tuple(sorted(r["steps"]))) for r in (m.get("video_reuse") or [])}
for pg in PROGS + ("studio_kre",):
    seen = {}
    for k, s_ in (m.get(pg) or {}).items():
        for vid in [s_.get("video")] + list(s_.get("alt_videos") or []) + list(s_.get("with_ai") or []) + [x for v_ in s_.values() if isinstance(v_, dict) and str(next(iter(v_), "")) for x in [v_.get("alt_video")] if x]:
            if vid: seen.setdefault(vid, set()).add(k)
    for vid, ks in seen.items():
        if len(ks) > 1: need((pg, vid, tuple(sorted(ks))) in _ok, "%s: video %s is in steps %s and the reuse is not marked intentional in model.video_reuse" % (pg, vid, sorted(ks)))
_bs = m["ai_pairs"].get("by_step") or {}
for k, s_ in (m.get("studio_kre") or {}).items():
    w_ = "studio_kre.%s" % k
    need(list((_bs.get("Studio + KRE") or {}).get("M%d:%s" % (s_["milestone"], k), [])) == list(s_.get("with_ai") or []), w_ + ": with_ai differs from ai_pairs by_step")
    need(s_.get("watu") in ("yes", "no"), w_ + ": watu (Counts toward Operating) must be yes or no (Linh, 3 Dec 2026: never unknown)")
need(all(("M%s" % x.split(":")[0][1:], x.split(":")[1]) and (x.split(":")[1] in (m.get({"True Automation": "true_automation", "True Manual": "true_manual", "Studio + KRE": "studio_kre"}[pg]) or {})) for pg, d_ in _bs.items() for x in d_), "ai_pairs.by_step names a step that is not in the model")
# Every Studio step comes after Download and activate Katalon Studio, in both programs (week, then model order)
_dl = (m.get("special_videos") or {}).get("studio_download")
for pg in PROGS + ("studio_kre",):
    st = m.get(pg) or {}
    dk = [k for k, s_ in st.items() if s_.get("video") == _dl]
    if not dk: continue
    pos = {k: (s_["milestone"], i) for i, (k, s_) in enumerate(st.items())}
    for k, s_ in st.items():
        if k not in dk and "Studio" in str(s_.get("product", "")) and "True Platform" not in str(s_.get("product", "")) and pos[k] < pos[dk[0]]:
            errs.append("%s: Studio step %s comes before Download and activate Katalon Studio (%s)" % (pg, k, dk[0]))
for pg in PROGS + ("studio_kre",):
    for n in "1234":
        x = ((m.get("milestones") or {}).get(pg) or {}).get(n) or {}
        for f in ("name", "product", "reached_text"):
            need(bool(x.get(f)), "milestones.%s.%s: %s missing" % (pg, n, f))
        need("goal" not in x, "milestones.%s.%s: goal must not be typed (the sentence is generated from the steps)" % (pg, n))
        if x.get("habit_next_step"):   # a habit milestone in progress names this step as the next action (Linh, 3 Dec 2026)
            hs = (m.get(pg) or {}).get(x["habit_next_step"]) or {}
            need(bool(x.get("habit")) and hs.get("milestone") == int(n) and not hs.get("plan_only"), "milestones.%s.%s: habit_next_step must be a real step of this habit milestone" % (pg, n))
for k, s_ in (m.get("studio_kre") or {}).items():
    w_ = "studio_kre.%s" % k
    need(isinstance(s_.get("milestone"), int) and 1 <= s_["milestone"] <= 4 and bool(s_.get("do")), w_ + ": milestone and do needed")
    need(bool(s_.get("video")) or bool(s_.get("doc")) or bool(s_.get("single_option")), w_ + ": no video, no doc and no explicit single_option")
    for vid in [s_.get("video")] + list(s_.get("alt_videos") or []): need(not vid or vid in V, "%s: video id %s is not in the video library" % (w_, vid))
for pg in PROGS:
    for k, s_ in m[pg].items():
        for vid in s_.get("alt_videos") or []: need(vid in V, "%s.%s: alt video id %s is not in the video library" % (pg, k, vid))
for vid, t in V.items(): need(bool(t), "videos.%s: title missing" % vid)
for vid in (m["ai_pairs"].get("labels") or {}):
    if vid != "_note": need(vid in V, "ai_pairs.labels: video id %s is not in the video library" % vid)
for vid in ((m.get("step_actions_meta") or {}).get("ai_titles") or {}):
    need(vid in V, "ai_titles: video id %s is not in the video library" % vid)
sa, ap = views(m)
need(json.load(open(P("programs", "step_actions.json"))) == sa, "programs/step_actions.json is not the export of model.json: run python3 onboarding/scripts/model_export.py")
need(json.load(open(P("programs", "ai_pairs.json"))) == ap, "programs/ai_pairs.json is not the export of model.json: run python3 onboarding/scripts/model_export.py")
# windows and links (Linh, 3 Dec 2026)
w = m.get("windows") or {}
for k in ("m1", "m2", "m3", "m4"): need(k in w, "windows.%s missing" % k)
need(isinstance(((w.get("m3") or {}).get("weeks")), int) and isinstance(((w.get("m3") or {}).get("min_weeks")), int) and isinstance(((w.get("m4") or {}).get("days")), int), "windows m3 weeks, min_weeks and m4 days must be integers")
try: _pu = json.dumps(json.load(open(P("out", "latest", "step_check.json")))["_meta"].get("page_url_patterns", {}))
except Exception: _pu = ""
for pg in PROGS:
    for k, s_ in m[pg].items():
        need(s_.get("window") in w, "%s.%s: every step needs a window field naming one of %s" % (pg, k, sorted(x for x in w if not x.startswith("_"))))
        if s_.get("link"):
            need("{katone_domain}" in s_["link"] and "{project_id}" in s_["link"], "%s.%s: link needs {katone_domain} and {project_id}" % (pg, k))
            need(s_["link"].startswith("https://{katone_domain}") and ("/project/{project_id}/" in s_["link"]), "%s.%s: link must be https://{katone_domain}<suffix>/project/{project_id}/<page path>" % (pg, k))
            path = s_["link"].split("/project/{project_id}", 1)[-1]
            need(bool(_pu) and path in _pu, "%s.%s: link path %s is not a verified pattern in step_check _meta.page_url_patterns" % (pg, k, path))
need(((m.get("link_host") or {}).get("suffix")) == ".katalon.io", "link_host.suffix must be .katalon.io (confirmed by Linh)")
need(all(("{katone_domain}" + m["link_host"]["suffix"]) in s_["link"] for pg in PROGS for s_ in m[pg].values() if s_.get("link")), "every link must use the host suffix from link_host")
for r_ in m.get("roles") or []:
    need(all(k in r_ for k in ("r", "use", "sug", "why")), "roles: every role needs r, use, sug and why")
    for t_, vid in r_.get("sug") or []: need((not vid) or vid in V, "roles.%s: video id %s is not in the video library" % (r_.get("r"), vid))
need(bool(m.get("roles")), "roles missing")
need(bool(m.get("video_url_default")) and "{id}" in m["video_url_default"], "video_url_default must hold {id}")
# lint
texts = set()
for pg in PROGS:
    for s in m[pg].values():
        for f in ("do", "first", "clause", "done_text"):
            texts.add(str(s.get(f, "")))
        for f in (s.get("variant_stopped") or {}).values():
            if isinstance(f, str): texts.add(f)
for pg, d in (m.get("milestones") or {}).items():
    if isinstance(d, dict):
        for x in d.values():
            if isinstance(x, dict): texts.update([x.get("name", ""), x.get("reached_text", "")])
texts = {t for t in texts if len(t) >= 15 and "{" not in t}
video_ids = set(V)   # no video id may be typed outside the model (Situations tab and emails are generated)
files = [P("board", "board_template.html"), P("scripts", "assemble_board_data.py"), P("scripts", "build_board.py")] + \
        [f for f in glob.glob(P("scripts", "check_*.py")) if not f.endswith("check_model.py")]
for f in files:
    s = open(f).read()
    for t in sorted(texts):
        if t in s: errs.append("lint: model text typed in %s: %r (edit programs/model.json)" % (os.path.relpath(f, R), t))
    for vid in sorted(video_ids):
        if vid in s: errs.append("lint: video id typed in %s: %s (video ids live in programs/model.json only)" % (os.path.relpath(f, R), vid))
ss = json.load(open(P("out", "latest", "stage_scan.json"))).get("_meta") or {}
sm = json.dumps(ss, ensure_ascii=False)
for t in sorted(texts):
    if t in sm: errs.append("lint: model text typed in stage_scan _meta: %r" % t)
tpl = open(P("board", "board_template.html")).read()
need("You reach milestone" not in tpl or tpl.count("You reach milestone") == 1, "lint: 'You reach milestone' sentence typed more than once in board_template.html (generate it once from the step list)")
if errs:
    print("check_model: %d failure(s)" % len(errs), file=sys.stderr)
    for e in errs[:80]: print(" -", e, file=sys.stderr)
    sys.exit(1)
print("check_model: ok (%d steps, %d videos, %d model texts linted)" % (sum(len(m[p]) for p in PROGS), len(V), len(texts)))
