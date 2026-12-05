#!/usr/bin/env python3
"""Build the Onboarding & Adoption board from onboarding/data/board_data.json.

Usage: python3 onboarding/scripts/build_board.py [--data PATH] [--out DIR]
Writes out/latest/board.html (page fragment, for the Artifact tool) and
out/latest/board_standalone.html (open in any browser).
Read-only: reads data/ and board/, writes only to out/latest/.
"""
import argparse, collections, datetime, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
TEAMS = [("Global LT", "Global LT"), ("AMER-EU MT", "Mid touch"), ("APMEA HMT", "Mid-High touch"), ("AMER-EU HT", "High touch")]
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def d8(x):
    return datetime.date(int(x[:4]), int(x[4:6]), int(x[6:]))


def style_no_at(block, label):
    """A style block without '@': each `@media (cond){rules}` becomes its own `<style media="cond">rules</style>` at the same
    position (same cascade order, same effect). Any other at-rule stops the build."""
    import re
    if "@" not in block:
        return block
    m = re.match(r"(<style\b[^>]*)>(.*)</style>\s*$", block, flags=re.S | re.I)
    if not m:
        sys.exit("publish-safe stopped: cannot read style block of %s" % label)
    attrs, css = m.group(1), m.group(2)
    out = []; pos = 0
    while True:
        i = css.find("@", pos)
        if i < 0:
            out.append(css[pos:]); break
        if not css.startswith("@media", i):
            sys.exit("publish-safe stopped: at-rule %r in a style block of %s" % (css[i:i + 12], label))
        b = css.index("{", i); cond = css[i + 6:b].strip()
        depth = 0; j = b
        while True:
            if css[j] == "{": depth += 1
            elif css[j] == "}":
                depth -= 1
                if depth == 0: break
            j += 1
        out.append(css[pos:i] + "</style><style media=\"" + cond.replace('"', "'") + "\">" + css[b + 1:j] + "</style><style>")
        pos = j + 1
    return attrs + ">" + "".join(out) + "</style>"


def safe_text(html, label):
    """Publish-safe text (Linh, 2 Dec 2026): no profile data and no '@' character in the output.
    Script content: '@' becomes the JSON/JS escape \\u0040. Other HTML (text and attribute values): '@' becomes &#64;.
    A style block holding '@' (CSS at-rule) stops the build, so a rule is never broken silently."""
    import re
    parts = re.split(r"(<script\b[^>]*>.*?</script>|<style\b[^>]*>.*?</style>)", html, flags=re.S | re.I)
    res = []
    for p in parts:
        low = p[:7].lower()
        if low.startswith("<script"):
            res.append(p.replace("@", "\\u0040"))
        elif low.startswith("<style"):
            res.append(style_no_at(p, label))
        else:
            res.append(p.replace("@", "&#64;"))
    out = "".join(res)
    assert "@" not in out, "publish-safe: '@' left in " + label
    return out


def safe_no_renewal(html):
    """Publish-safe board without the Renewal pages (they hold real ARR). The Renewal tab stays as a note (Linh, 2 Dec 2026)."""
    import re
    n_before = html.count("renewal-q")
    sec = re.compile(r'<section id="v-renewal" hidden>.*?</section>', re.S)
    assert len(sec.findall(html)) == 1, "renewal section not found"
    html = sec.sub('<section id="v-renewal" hidden><div class="card head"><h2>Renewal</h2><p>Renewal: c\u00f3 trong board local</p></div></section>', html, count=1)
    old = "qf.hidden=(state.v!=='renewal');"
    assert html.count(old) == 1; html = html.replace(old, "qf.hidden=true;")
    old = "if(state.v==='renewal'){var src='renewal-'+state.q+'.html';if(rf.getAttribute('src')!==src)rf.setAttribute('src',src)}"
    assert html.count(old) == 1; html = html.replace(old, "")
    old = 'Renewal <small>Q2 \u00b7 Q3</small>'
    old = 'Renewal <small>Q2 · Q3</small>'
    assert html.count(old) == 1; html = html.replace(old, "Renewal <small>local</small>")
    assert "<iframe" not in html and ".html'" not in html.split("</main>")[0], "renewal iframe left"
    return html


def safe_no_profile_code(html):
    """Publish-safe board without any profile code or data (Linh, 2 Dec 2026): the profile data block, the drawer profile renderer and the
    word ARR are removed; the drawer says the details are in the local board."""
    a = html.index("window.PROF=(function(){")
    b = html.index("window.THEN=function(a){")
    html = html[:a] + "window.PROFHTML=function(){return '<div style=\"grid-column:1/-1\"><h3 style=\"font-size:14px;margin-bottom:6px\">Account profile</h3><p class=\"note\">Details available in the local board.</p></div>'};\n" + html[b:]
    tag = '<script type="application/json" id="profile">{}</script>'
    assert html.count(tag) == 1, "profile data block not found"
    html = html.replace(tag, "")
    old = "ARR, expiry, members, roles"
    if old in html: html = html.replace(old, "Expiry, members, roles")
    import re
    assert not re.search(r"\barr\b", html, re.I), "word ARR left in the safe board"
    assert "PROF_SAFE" not in html and "window.PROF." not in html and "window.PROF[" not in html
    return html


def write_safe(html, out, tot, n_op, ad, onb, asof, act):
    i_ = html.index("  function needFix(a){"); j_ = html.index("  function emHTML(a")
    html = html[:i_] + "  function needFix(a){return {title:a.n,html:'<p class=\"note\">Details available in the local board.</p>'}}\n" + html[j_:]
    html = html.replace("No route for this program yet (internal).", "Details available in the local board.")
    safe = safe_text(safe_no_profile_code(safe_no_renewal(html)), "board")
    safe = safe.replace("<head>", "<head>", 1)
    page = '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head><body>' + safe + "</body></html>"
    page = safe_text(page, "board_standalone_safe")
    (out / "board_standalone_safe.html").write_text(page)
    site = out / "site_safe"; site.mkdir(exist_ok=True)
    (site / "index.html").write_text(page)
    print("SAFE board built (no profile data, no '@'): %d accounts (%d Operating, %d Adopting, %d onboarding), week %s, activity to %s -> %s" % (tot, n_op, ad, onb, asof, act, out / "board_standalone_safe.html"))


def email_templates():
    """The four email templates of the Account journey (initial, FU1, FU2, FU3) for the Onboarding Materials tab (Linh, 4 Dec 2026).
    Built by the shadow journey engine from one synthetic account with sample numbers: no customer name, address or page link. Rendered in the browser by emHTML.
    If the engine cannot run, the section stays empty and the build continues."""
    try:
        import copy, journey_sim as js
        s = js.Sim("TPL", "Email templates", "Sample account for the template section", js.SYN_TA)
        for d in (7, 14, 21): s.tick(d, "No progress")
        em = [e for e in s.events if e["kind"] == "email"]
        when = {"initial": "Sent once when the account is new. Shows what the team owns and the first milestone.",
                "FU1": "Sent about a week later if nothing has moved. Finds what is in the way and helps the team start the action.",
                "FU2": "Sent if there is still no progress. Shows the practical value and asks what the team hopes to get.",
                "FU3": "Last follow-up. One question: whether and when the team plans to adopt. Support stays available."}
        title = {"initial": "Initial email", "FU1": "Follow-up 1", "FU2": "Follow-up 2", "FU3": "Follow-up 3"}
        keep = ("id", "n", "ks", "l14", "lic", "m", "sku", "su", "tup", "t5", "tc", "pk")
        out = []
        for e in em:
            typ = e.get("email_type") or "initial"
            rec = {k: copy.deepcopy(js.BD[js.SYN_TA["id"]][k]) for k in keep if k in js.BD[js.SYN_TA["id"]]}
            rec.update(id="SAMPLE", n="Sample Company", lic=9, l14=2)
            for k, v in (("su", 40), ("tc", 12), ("t5", 5), ("tup", 0)):
                if k in rec: rec[k] = v
            rt = copy.deepcopy(js.whitelist(e["rt"] if e.get("rt") else s.rt0)) if hasattr(js, "whitelist") else {k: e["rt"][k] for k in js.RT_KEYS if k in e["rt"]}
            for blk in ("setup", "cur"): rt[blk] = [{k: v for k, v in x.items() if k != "l"} for x in rt.get(blk, [])]
            rec["rt"] = rt
            out.append({"key": typ, "title": title[typ], "when": when[typ], "a": rec, "J": ({**e["render"], "subject": e["render"].get("subject", "").replace(js.SYN_TA["name"], "Sample Company")} if e.get("render") else None)})
        assert [o["key"] for o in out] == ["initial", "FU1", "FU2", "FU3"], [o["key"] for o in out]
        return out
    except Exception as ex:   # the section is optional; say so in the log, never stop the board
        print("email templates: not built (%s)" % ex); return []

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data" / "board_data.json"))
    ap.add_argument("--template", default=str(ROOT / "board" / "board_template.html"))
    ap.add_argument("--out", default=str(ROOT / "out" / "latest"))
    ap.add_argument("--publish-safe", action="store_true", help="remove the whole account profile (member emails, ARR, roles) and every '@'; writes board_standalone_safe.html and site_safe/, never the full board files")
    a = ap.parse_args()
    # guarantee layer (Linh, 3 Dec 2026): model check and invariants run before any build; a failure stops the run with a non-zero exit
    import subprocess
    for cmd in ("check_model.py", "check_invariants.py"):
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / cmd)], capture_output=True, text=True)
        print((r.stdout.strip() or r.stderr.strip()).splitlines()[0] if (r.stdout.strip() or r.stderr.strip()) else cmd)
        if r.returncode != 0:
            print(r.stderr[-2500:], file=sys.stderr); sys.exit("BUILD STOPPED: %s failed (exit %d)" % (cmd, r.returncode))
    data = json.load(open(a.data))
    tpl = open(a.template).read()
    cohort, op = data["cohort"], data["operating"]
    asof = d8(data["asof_week"]); act = d8(data["activity_to"]); src = data.get("sources") or {}

    # sanity checks: stop rather than publish a wrong board
    ids = [c["id"] for c in cohort]
    if len(ids) != len(set(ids)):
        sys.exit("duplicate account ids in cohort")
    if set(map(str, (r[0] for r in op))) & set(ids):
        sys.exit("an account is in both cohort and operating list")
    for c in cohort:
        if c["stg"] == "OPERATING":
            sys.exit("cohort holds an Operating account: " + c["id"])

    tp = [c for c in cohort if c.get("prog") != "studio_kre"]  # True Platform Enterprise accounts only (Linh, 2 Dec 2026)
    n_op = len(op); tot = n_op + len(tp)
    ad = sum(1 for c in tp if c["stg"] == "ADOPTING"); onb = len(cohort) - ad; onb_tp = len(tp) - ad
    green = sum(1 for r in op if r[5] == "green")
    team = collections.defaultdict(lambda: [0, 0])
    for r in op:
        team[r[2]][0] += 1; team[r[2]][1] += 1
    for c in tp:
        team[c["tm"]][1] += 1
    tp_teams = {k: v[1] for k, v in team.items()}
    seg = "".join(
        '<div class="sgr"><div class="sgl">%s</div><div class="sgt" role="img" aria-label="%s: %d of %d Operating"><i style="width:%.1f%%"></i></div><div class="sgv mono"><b>%d</b> of %d <span>%d%%</span></div></div>'
        % (lab, lab, team[k][0], team[k][1], team[k][0] / max(1, team[k][1]) * 100, team[k][0], team[k][1], round(team[k][0] / max(1, team[k][1]) * 100))
        for k, lab in TEAMS)
    weeks = sorted({h[0] for c in cohort for h in c["h"]})[-12:]
    lab = lambda w: "%s %d" % (MON[d8(w).month - 1], d8(w).day)
    long = lambda d: "%d %s %d" % (d.day, MON[d.month - 1], d.year)
    cohort_out = cohort
    if a.publish_safe:   # support issue status is internal: never in the publish-safe board (Linh, 3 Dec 2026)
        cohort_out = []
        for c in cohort:
            c = {k: v for k, v in c.items() if k not in ("sp", "si", "spf", "fxd", "sps")}
            if c.get("fx"):   # a needs-fix account shows no email and no internal reason in the safe board
                c.pop("fx", None); c.pop("rt", None)
            if c.get("rt"):   # the customer's True Platform domain is customer data: no page links in the publish-safe board
                c["rt"] = dict(c["rt"]); c["rt"]["setup"] = [{k: v for k, v in x.items() if k != "l"} for x in c["rt"]["setup"]]; c["rt"]["cur"] = [{k: v for k, v in x.items() if k != "l"} for x in c["rt"]["cur"]]
            cohort_out.append(c)
    rep = {
        "__EMAIL_TPL__": "[]" if a.publish_safe else json.dumps(email_templates(), separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/"),
        "__COHORT__": json.dumps(cohort_out, separators=(",", ":"), ensure_ascii=False),
        "__OPERATING__": json.dumps(sorted(op, key=lambda r: (r[3], r[0])), separators=(",", ":"), ensure_ascii=False),
        "__OP_N__": str(n_op), "__TOT_N__": str(tot), "__OP_W__": "%.1f" % (n_op / tot * 100),
        "__OP_PCT__": str(round(n_op / tot * 100)), "__ONB_N__": str(onb), "__AD_N__": str(ad),
        "__GREEN_N__": str(green), "__SEG_ROWS__": seg,
        "__ASOF__": long(asof), "__ACT_TO__": long(act), "__ACT_TO_SHORT__": "%d %s" % (act.day, MON[act.month - 1]),
        "__WK_LABELS__": json.dumps([lab(w) for w in weeks]), "__WK_IDS__": json.dumps(weeks),
        "__TODAY__": "%d,%d,%d" % (act.year, act.month - 1, act.day),
        # dates and counts shown in the board text come from the data, never typed in the template
        "__CASES_TO__": long(datetime.date.fromisoformat(src["cases_to"])) if src.get("cases_to") else "no source yet",
        "__COH_N__": str(len(cohort)), "__TP_N__": str(tot), "__ONB_TP_N__": str(onb_tp), "__TM_M1__": str(src.get("tm_m1_met", "unknown")), "__TM_N__": str(src.get("tm_total", "unknown")), "__TP_TEAMS__": json.dumps(tp_teams),
        "__SIT_N__": str(src.get("situations_n") or "unknown"),
        "__SIT_DATE__": long(datetime.date.fromisoformat(src["situations_date"])) if src.get("situations_date") else "unknown date",
        "__FT_TO__": long(datetime.date.fromisoformat(src["features_to"])) if src.get("features_to") else "unknown date",
        "__ASOF_SHORT__": "%d %s" % (asof.day, MON[asof.month - 1]),
        "__U8_RANGE__": "%d %s to %d %s" % ((asof - datetime.timedelta(days=49)).day, MON[(asof - datetime.timedelta(days=49)).month - 1], (asof + datetime.timedelta(days=6)).day, MON[(asof + datetime.timedelta(days=6)).month - 1]),
        "__W12_RANGE__": "%d %s to %d %s" % ((asof - datetime.timedelta(days=77)).day, MON[(asof - datetime.timedelta(days=77)).month - 1], (asof + datetime.timedelta(days=6)).day, MON[(asof + datetime.timedelta(days=6)).month - 1]),
    }
    blocks = ROOT / "data" / "board_blocks"
    need = ["fd", "docs", "vl", "sd", "ld", "adopt12", "chg", "fa", "acts", "ns", "gp2", "scdata", "fresh", "profile", "msinfo", "adv"]
    for n in need:
        f = blocks / (n + ".json")
        if not f.exists():
            sys.exit("missing board block: %s" % f)
        _blk = json.load(open(f))
        if n == "msinfo" and a.publish_safe:   # internal needs-fix wording never goes into the publish-safe board
            _e = dict(_blk.get("email") or {})
            for _k in ("fix_labels", "needs_fix", "needs_fix_note", "ready_summary"): _e.pop(_k, None)
            _blk = dict(_blk, email=_e)
        rep["__BLK_%s__" % n.upper()] = json.dumps(_blk, separators=(",", ":"), ensure_ascii=False) if not (n == "profile" and a.publish_safe) else "{}"
    html = tpl
    if not a.publish_safe:   # the full local board holds ARR and member emails: its title says so (Linh, 2 Dec 2026)
        html = html.replace("<title>Onboarding &amp; Adoption Hub</title>", "<title>Onboarding Hub Full</title>", 1)
    for k, v in rep.items():
        html = html.replace(k, v)
    left = [t for t in ("__COHORT__", "__OPERATING__", "__SEG_ROWS__", "__ASOF__", "__BLK_", "__CASES_TO__", "__COH_N__", "__TP_N__", "__ONB_TP_N__", "__TM_M1__", "__TM_N__", "__TP_TEAMS__", "__SIT_", "__FT_TO__", "__U8_RANGE__", "__W12_RANGE__", "__ASOF_SHORT__") if t in html]
    if left:
        sys.exit("unfilled placeholders: %s" % left)
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if a.publish_safe:
        write_safe(html, out, tot, n_op, ad, onb, asof, act)
        return
    (out / "board.html").write_text(html)
    (out / "board_standalone.html").write_text(
        '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head><body>' + html + "</body></html>")
    site = out / "site"; site.mkdir(exist_ok=True)
    (site / "index.html").write_text((out / "board_standalone.html").read_text())
    for q in ("renewal-q2.html", "renewal-q3.html"):
        src = ROOT / "board" / "renewal" / q
        if src.exists():
            (site / q).write_text(src.read_text())
    print("board built: %d accounts (%d Operating, %d Adopting, %d onboarding), week %s, activity to %s -> %s" % (tot, n_op, ad, onb, asof, act, out))
    # pre-preview check (Linh, 2 Dec 2026): bar milestone == milestone of next.first for every email preview; fail the build if not
    import subprocess
    chk = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_email_previews.py"), str(out / "board_standalone.html")], capture_output=True, text=True)
    print(chk.stdout.strip())
    if chk.returncode != 0:
        sys.exit("BUILD FAILED: email preview check (exit %d). See out/latest/email_preview_check.json. %s" % (chk.returncode, chk.stderr.strip()[-300:]))


if __name__ == "__main__":
    main()
