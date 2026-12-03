#!/usr/bin/env python3
"""Golden cases for the email route (Linh, 3 Dec 2026): tests/golden/<account>.json, expectations written by hand.
Exit 0 all pass; 1 on any failure. --render also checks the customer text in the rendered preview (headless Chrome, needs the built board).
Run from the repo root: python3 onboarding/scripts/check_golden.py [--render]"""
import glob, json, os, re, subprocess, sys, tempfile, html as H
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_route as mr
R = mr.R
J = lambda *p: json.load(open(os.path.join(R, *p)))
m = mr.load_model(); ss = J("out", "latest", "stage_scan.json"); sc = J("out", "latest", "step_check.json"); acc = J("data", "accounts.json")
bd = {c["id"]: c for c in J("data", "board_data.json")["cohort"]}
fails = []; cases = sorted(glob.glob(os.path.join(R, "tests", "golden", "*.json")))
texts = {}
if "--render" in sys.argv:
    ids = [json.load(open(f))["id"] for f in cases]
    P = "window.addEventListener('load',function(){setTimeout(function(){var o={};%s.forEach(function(id){window.EMOPEN(id,null);o[id]=document.getElementById('emb').innerText});var p=document.createElement('pre');p.id='__R';p.textContent=JSON.stringify(o);document.body.appendChild(p)},1500)});" % json.dumps(ids)
    src = open(os.path.join(R, "out", "latest", "board_standalone.html")).read()
    t = tempfile.mkdtemp(); f = os.path.join(t, "p.html"); open(f, "w").write(src.replace("</body>", "<script>" + P + "</script></body>"))
    CH = os.environ.get("CHROME") or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    r = subprocess.run([CH, "--headless", "--disable-gpu", "--virtual-time-budget=30000", "--dump-dom", "file://" + f], capture_output=True, text=True, timeout=200)
    texts = json.loads(H.unescape(re.search(r'<pre id="__R">(.*?)</pre>', r.stdout, re.S).group(1)))
for f in cases:
    g = json.load(open(f)); i = g["id"]; e = g["expect"]; b = bd.get(i, {})
    rt = mr.route(m, g["program"], ss.get(i), sc.get(i), {"ks": b.get("ks"), "tup": b.get("tup"), "rw": b.get("rw"), "id": i})
    w = []
    if rt is None: fails.append((i, ["no route"])); continue
    if bool(rt["fx"]) != e["fail_closed"]: w.append("fail_closed %s != %s %s" % (bool(rt["fx"]), e["fail_closed"], rt["fx"]))
    if rt["t"] != e["this_week"]: w.append("this_week %s != %s" % (rt["t"], e["this_week"]))
    if rt["c"] != e["done"]: w.append("done %s != %s" % (rt["c"], e["done"]))
    if [[x["s"], x["done"]] for x in rt["setup"]] != e["setup"]: w.append("setup %s != %s" % ([[x["s"], x["done"]] for x in rt["setup"]], e["setup"]))
    if [[x["s"], x["done"]] for x in rt["cur"]] != e["checklist"]: w.append("checklist %s != %s" % ([[x["s"], x["done"]] for x in rt["cur"]], e["checklist"]))
    if "habit" in e and rt.get("habit") != e["habit"]: w.append("habit %s != %s" % (rt.get("habit"), e["habit"]))
    if rt["sentence"] != e["sentence"]: w.append("sentence %r != %r" % (rt["sentence"], e["sentence"]))
    for s, ids_ in e["with_ai"].items():
        x = next((y for y in rt["setup"] + rt["cur"] if y["s"] == s), None)
        if sorted(a["v"] for a in (x or {}).get("ai", [])) != sorted(ids_): w.append("with-AI of %s differs" % s)
    if texts:
        tx = texts.get(i, "")
        for s in e.get("text_has", []):
            if s not in tx: w.append("rendered text lacks %r" % s)
        for s in e.get("text_not", []):
            if s.lower() in tx.lower().split("evidence and checks")[0]: w.append("rendered text contains %r" % s)
    if w: fails.append((i, w))
print("golden: %d cases, %d failed" % (len(cases), len(fails)))
for i, w in fails: print(" ", i, w, file=sys.stderr)
sys.exit(1 if fails else 0)
