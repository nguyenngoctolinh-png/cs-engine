#!/usr/bin/env python3
"""The needs-fix card never says "no open case" when an open case exists (Linh, 3 Dec 2026). Exit 1 on a violation.
Data level: every needs-fix account on the board that has an open case record in out/latest/support_issues.json carries spf with the same groups and oldest age;
an account without a record carries none. Render level (headless Chrome, needs the built board): the card of each such account in the preview list
shows the case line, and shows the 'no open case' line only when no record exists. Run from the repo root: python3 onboarding/scripts/check_needs_fix_card.py"""
import json, os, re, subprocess, sys, tempfile, html as H
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda *p: json.load(open(os.path.join(R, *p)))
model = J("programs", "model.json"); none_txt = model["email"]["fix_labels"]["support_none"]
sup = J("out", "latest", "support_issues.json")["accounts"]; coh = J("data", "board_data.json")["cohort"]
bad = []; fx = [c for c in coh if c.get("fx")]
for c in fx:
    s = sup.get(c["id"]); spf = c.get("spf")
    if s and not spf: bad.append("%s has an open case record but no spf" % c["id"])
    elif s and (spf["g"] != s["groups"] or spf["age"] != s["oldest_age_days"]): bad.append("%s spf differs from support_issues.json" % c["id"])
    elif spf and not s: bad.append("%s has spf without a case record" % c["id"])
ids = [c["id"] for c in fx if c["stg"] != "ADOPTING" and c.get("sps")]
P = "window.addEventListener('load',function(){setTimeout(function(){var o={};%s.forEach(function(id){window.EMOPEN(id,null);o[id]=document.getElementById('emb').innerText});var p=document.createElement('pre');p.id='__R';p.textContent=JSON.stringify(o);document.body.appendChild(p)},1500)});" % json.dumps(ids)
page = os.path.join(R, "out", "latest", "board_standalone.html"); rendered = 0
if os.path.exists(page) and ids:
    src = open(page).read(); f = os.path.join(tempfile.mkdtemp(), "p.html"); open(f, "w").write(src.replace("</body>", "<script>" + P + "</script></body>"))
    CH = os.environ.get("CHROME") or "/Applications/Google Chrome.app/Contents/MacOS/Chrome" if False else (os.environ.get("CHROME") or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    r = subprocess.run([CH, "--headless", "--disable-gpu", "--virtual-time-budget=40000", "--dump-dom", "file://" + f], capture_output=True, text=True, timeout=240)
    m = re.search(r'<pre id="__R">(.*?)</pre>', r.stdout, re.S)
    if m:
        T = json.loads(H.unescape(m.group(1)))
        for i, t in T.items():
            rendered += 1; has_none = none_txt in t
            if i in sup and has_none: bad.append("%s: the card says '%s' but an open case exists" % (i, none_txt))
            if i not in sup and not has_none: bad.append("%s: no open case record but the card does not say so" % i)
            if i in sup and "oldest" not in t: bad.append("%s: the card does not show the case line" % i)
    else: bad.append("render produced no output")
print("needs-fix card: %s (%d needs-fix accounts checked in data, %d cards rendered)" % ("violations: " + "; ".join(bad[:4]) if bad else "ok", len(fx), rendered))
sys.exit(1 if bad else 0)
