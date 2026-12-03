#!/usr/bin/env python3
"""Build the local Journey Preview Board (Phase 4, Linh, 3 Dec 2026).
One standalone HTML file: scenario selector, the complete chronological journey, per communication event the internal decision record (outside the email)
and the complete customer-facing email, rendered by the approved email layout (board_template.html emHTML) from the shadow engine's decisions.
Nothing is sent, nothing is published, no data access is added. Real baseline versus simulated behaviour is labelled on every event.
Needs Chrome (Playwright); set CHROME if the browser is not at a standard path. The board embeds no cohort, no member address and no ARR.
  python3 onboarding/scripts/build_journey_board.py      -> out/latest/journey_board.html, out/latest/journey_board_data.json, then check_journey_board.py"""
import copy, html, json, os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import journey_sim as js
R = js.R; OUT = os.path.join(R, "out", "latest")
CHROME = os.environ.get("CHROME")

def whitelist(rt): return {k: rt[k] for k in js.RT_KEYS if k in rt}

def collect(sims):
    jobs = []; recs = []
    for sc in sims:
        for ix, ev in enumerate(sc.events):
            if ev["kind"] != "email": continue
            key = "J-%s-%d" % (sc.sid, ix)
            if ev.get("real_baseline"):
                jobs.append({"key": key, "id": sc.base["id"], "J": None}); continue
            rec = copy.deepcopy(js.BD[sc.base["id"]]); rec["id"] = key; rec["n"] = sc.base["name"]; rec["rt"] = whitelist(ev["rt"]); rec.pop("fx", None); rec.pop("hd", None)
            recs.append(rec); jobs.append({"key": key, "id": key, "J": ev["render"]})
    return jobs, recs

def render(jobs, recs):
    from playwright.sync_api import sync_playwright
    src = open(os.path.join(OUT, "board_standalone.html")).read()
    m = re.search(r'(<script[^>]*id="cohort"[^>]*>)(.*?)(</script>)', src, re.S)
    page = src[:m.start(2)] + json.dumps(json.loads(m.group(2)) + recs, ensure_ascii=False).replace("</", "<\\/") + src[m.end(2):]
    css = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", src, re.S))
    tmp = tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, dir=tempfile.gettempdir()); tmp.write(page); tmp.close()   # never written into the repo: it embeds the cohort
    out = {}
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME) if CHROME else p.chromium.launch()
        pg = b.new_page(viewport={"width": 1100, "height": 900}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto("file://" + tmp.name); pg.wait_for_function("typeof window.EMJ==='function'&&typeof window.EMOPEN==='function'", timeout=60000)
        for j in jobs:
            r = pg.evaluate("""([id,J])=>{document.getElementById('emo').hidden=false;var r=J?window.EMJ(id,J):null;if(!r){window.EMOPEN(id,null)}else{document.getElementById('emb').innerHTML=r.html}
                var e=document.querySelector('#emb .eml');if(!e)return null;
                var q=function(s){return Array.prototype.map.call(e.querySelectorAll(s),function(x){return x.innerText.replace(/\\s+/g,' ').trim()})};
                return {html:e.outerHTML,text:e.innerText,open:q('li.rtm'),done:q('li.rtd'),paras:q('.emp > p'),links:Array.prototype.map.call(e.querySelectorAll('a'),function(a){return a.href})}}""", [j["id"], j["J"]])
            if not r: raise SystemExit("no email rendered for %s" % j["key"])
            out[j["key"]] = r
        b.close()
    os.unlink(tmp.name)
    if errs: raise SystemExit("page errors while rendering: %s" % errs[:3])
    return out, css

def words_of(text):
    t = text.split("Subject", 1)[-1]; return len(re.findall(r"\S+", t))

def build():
    sims = js.run_all(); jobs, recs = collect(sims); rendered, css = render(jobs, recs)
    data = {"generated": "shadow, nothing sent", "scenarios": []}
    for sc in sims:
        rec = sc.record()
        for ix, ev in enumerate(rec["events"]):
            ev.pop("rt", None); ev.pop("render", None)
            if ev["kind"] == "email":
                r = rendered["J-%s-%d" % (sc.sid, ix)]; ev["email"] = {"html": r["html"], "text": r["text"].split("Evidence and checks")[0], "words": words_of(r["text"]), "open": r["open"], "done": r["done"], "paras": r["paras"], "links": r["links"]}
        data["scenarios"].append(rec)
    json.dump(data, open(os.path.join(OUT, "journey_board_data.json"), "w"), indent=1, ensure_ascii=False)
    return data, css

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Journey Preview Board</title>
<style>%(css)s
.jb{max-width:1280px;margin:0 auto;padding:16px 0 48px}.jb h1{font-size:24px}.jb .sub{color:var(--fg3);margin-top:4px}
.jb .ban{background:var(--yellow-tint);color:var(--yellow-ink);border-radius:10px;padding:8px 12px;margin:12px 0;font-weight:600}
.jb .sel{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}.jb .sel button{border:1px solid var(--border);background:var(--surface);color:var(--fg);border-radius:999px;padding:7px 14px;font:600 13px var(--text);cursor:pointer}
.jb .sel button[aria-pressed=true]{background:var(--primary);color:#fff;border-color:var(--primary)}.jb .sel button:focus-visible{outline:2px solid var(--indigo-ink);outline-offset:2px}
.jb .card{background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:16px;margin:14px 0}
.jb .strip{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}.jb .chip{border-radius:999px;padding:4px 10px;font:600 12px var(--text);background:var(--muted);color:var(--fg2)}
.jb .chip.real{background:var(--primary-tint);color:var(--primary-ink)}.jb .chip.sim{background:var(--yellow-tint);color:var(--yellow-ink)}.jb .chip.pass{background:var(--primary-tint);color:var(--primary-ink)}.jb .chip.fail{background:var(--red-tint);color:var(--red-ink)}.jb .chip.nv{background:var(--indigo-tint);color:var(--indigo-ink)}.jb .chip.na{background:var(--muted);color:var(--fg3)}
.jb .ev{display:grid;grid-template-columns:minmax(300px,2fr) minmax(0,3fr);gap:16px;align-items:start}@media(max-width:900px){.jb .ev{grid-template-columns:1fr}}
.jb .ev h3{font-size:16px;margin-bottom:8px}.jb dl{display:grid;grid-template-columns:150px minmax(0,1fr);gap:6px 10px;margin:0;font-size:13px}.jb dt{color:var(--fg3);font-weight:600}.jb dd{margin:0}
.jb table{border-collapse:collapse;width:100%%;font-size:12.5px}.jb th,.jb td{border-bottom:1px solid var(--border);padding:5px 6px;text-align:left;vertical-align:top}.jb th{color:var(--fg3)}
.jb .noem{border:1px dashed var(--border);border-radius:10px;padding:18px;color:var(--fg2);text-align:center}.jb .lbl{font:700 11px var(--text);letter-spacing:.05em;text-transform:uppercase;color:var(--fg3);margin-bottom:6px}
.jb .ctr{display:flex;gap:16px;font:600 13px var(--text)}.jb .ctr b{font-size:18px}.jb .val th{width:30%%}
</style></head><body><div class="jb"><h1>Journey Preview Board</h1>
<p class="sub">Complete onboarding email journeys for review. Internal decisions sit left; the customer-facing email sits right.</p>
<div class="ban">Local preview. Shadow mode: nothing is sent, published or stored as sending history. Baseline CVCB email is real; every later event is simulated.</div>
<div class="card"><h2 style="font-size:16px">Validation summary</h2><p class="sub">Pass, Fail, Not Applicable (no email to assess) or Not Validated (applicable, untested) per scenario and check group.</p><div id="val"></div></div>
<div class="sel" id="sel" role="group" aria-label="Scenario"></div><div id="main"></div></div>
<script id="jdata" type="application/json">%(data)s</script>
<script>(function(){var D=JSON.parse(document.getElementById('jdata').textContent),S=D.scenarios,V=D.validation||{},cur=0;
function e(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')}
var TN={initial:'Initial email',individual_initial:'Initial email (individual)',milestone:'Next milestone email',milestone_guidance:'Guidance after progress',FU1:'Follow-up 1 (barrier and enablement)',FU2:'Follow-up 2 (product value and expectation)',FU3:'Follow-up 3 (adoption intent)'};
var CAT=[['decision','Decision continuity'],['content','Rendered content continuity'],['quality','Email content quality'],['control','Communication control']];
function val(){var h='<table class="val"><thead><tr><th>Scenario</th>'+CAT.map(function(c){return '<th>'+c[1]+'</th>'}).join('')+'</tr></thead><tbody>';
 S.forEach(function(s){var v=(V[s.id]||{});h+='<tr><th>'+e(s.id+' '+s.title)+'</th>'+CAT.map(function(c){var r=v[c[0]]||{r:'Not Validated',n:''};var k=r.r==='Pass'?'pass':r.r==='Fail'?'fail':r.r==='Not Applicable'?'na':'nv';return '<td><span class="chip '+k+'">'+e(r.r)+'</span> <span class="note">'+e(r.n)+'</span></td>'}).join('')+'</tr>'});
 document.getElementById('val').innerHTML=h+'</tbody></table>'}
function list(a){return a&&a.length?'<ul style="margin:0;padding-left:16px">'+a.map(function(x){return '<li>'+e(x)+'</li>'}).join('')+'</ul>':'None'}
function obs(a){if(!a||!a.length)return 'No recommended step to observe';return '<table><thead><tr><th>Step</th><th>Was</th><th>Now</th><th>Result</th></tr></thead><tbody>'+a.map(function(o){var L={d:'Done',m:'Missing',u:'Unknown'};return '<tr><td>'+e(o.text)+'</td><td>'+L[o.baseline]+'</td><td>'+L[o.now]+'</td><td>'+e(o.why)+(o.progress?' (counts as progress)':'')+'</td></tr>'}).join('')+'</tbody></table>'}
function evHTML(s,ev,i){var real=ev.real_baseline,tag='<span class="chip '+(real?'real':'sim')+'">'+(real?'REAL baseline':'SIMULATED')+'</span>';
 var title=(ev.group?e(ev.label)+' · ':'')+(ev.kind==='email'?'Email '+(ev.n||'')+' · '+(TN[ev.email_type]||ev.email_type):(ev.decision+' · no email')) ;
 var d='<dl><dt>Week and type</dt><dd>Week '+ev.week+' (day '+ev.day+') · '+e(ev.kind==='email'?(TN[ev.email_type]||ev.email_type):ev.decision+', no email')+'</dd>'
  +'<dt>Target milestone</dt><dd>'+(ev.target==null?'None':'Milestone '+ev.target)+'</dd><dt>Trigger condition</dt><dd>'+e(ev.trigger)+(ev.label?'. '+e(ev.label):'')+'</dd>'
  +'<dt>Previously recommended</dt><dd>'+list(ev.previous)+'</dd><dt>Expected vs observed</dt><dd>'+(ev.expected&&ev.expected.length?list(ev.expected.map(function(x){return x.text+' · expected: '+x.criterion+' · source: '+x.source})):'Not applicable')+(ev.observed?obs(ev.observed):'')+(ev.note?'<div class="note">'+e(ev.note)+'</div>':'')+'</dd>'
  +'<dt>Progress assessment</dt><dd>'+e(ev.assessment)+'</dd><dt>Remaining actions</dt><dd>'+list(ev.remaining)+'</dd><dt>Reason for this decision</dt><dd>'+e(ev.reason)+(ev.hold_until?' Held until '+e(ev.hold_until)+'.':'')+'</dd>'
  +'<dt>Expected outcome</dt><dd>'+(ev.expected_outcome&&ev.expected_outcome.length?list(ev.expected_outcome):'None')+'</dd><dt>Next decision</dt><dd>'+(ev.forecast?'No change: '+e(ev.forecast.if_no_change)+'<br>Progress: '+e(ev.forecast.if_progress):'Journey ends or waits for a person')+'</dd>'
  +'<dt>Counters</dt><dd><div class="ctr"><span>Consecutive follow-ups <b>'+ev.counters.consecutive_followups+'</b></span><span>Total proactive <b>'+ev.counters.total_proactive+'</b></span></div></dd></dl>';
 var m=ev.email?'<div class="lbl">Customer-facing email · '+ev.email.words+' words</div>'+ev.email.html:'<div class="noem"><b>'+e(ev.decision)+': no email is generated.</b><br>'+e(ev.reason)+'</div>';
 return '<div class="card"><h3>'+title+' '+tag+'</h3><div class="ev"><div><div class="lbl">Internal decision (not in the email)</div>'+d+'</div><div>'+m+'</div></div></div>'}
function show(i){cur=i;var s=S[i];document.getElementById('sel').querySelectorAll('button').forEach(function(b,k){b.setAttribute('aria-pressed',k===i)});
 var h='<div class="card"><h2 style="font-size:18px">'+e(s.id+' · '+s.title)+'</h2><p class="sub">'+e(s.purpose)+'</p><div class="strip"><span class="chip '+(s.real_baseline?'real':'sim')+'">'+e(s.base)+'</span><span class="chip">'+e(s.family==='individual'?'Individual journey: at most 3 emails':'Account journey, '+s.licences+' licences, deadline '+(s.deadline||'').slice(0,10))+'</span><span class="chip">'+s.emails+' emails</span><span class="chip">Total proactive '+s.final_counters.total_proactive+'</span></div></div>';
 s.events.forEach(function(ev,k){h+=evHTML(s,ev,k)});document.getElementById('main').innerHTML=h;history.replaceState(null,'','#'+s.id)}
document.getElementById('sel').innerHTML=S.map(function(s,i){return '<button type="button" aria-pressed="false" data-i="'+i+'">'+e(s.id+' '+s.title)+'</button>'}).join('');
document.getElementById('sel').addEventListener('click',function(ev){var b=ev.target.closest('button');if(b)show(+b.getAttribute('data-i'))});
val();var h=(location.hash||'').slice(1),k=S.findIndex(function(s){return s.id===h});show(k<0?0:k)})();</script></body></html>"""

def write_board(data, css):
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    open(os.path.join(OUT, "journey_board.html"), "w").write(PAGE % {"css": css, "data": payload})

if __name__ == "__main__":
    data, css = build()
    rc = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_journey_board.py")], cwd=os.path.dirname(R)).returncode
    data = json.load(open(os.path.join(OUT, "journey_board_data.json")))   # now holds the validation block
    write_board(data, css)
    print("journey board: %s" % os.path.join(OUT, "journey_board.html")); sys.exit(rc)
