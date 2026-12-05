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
import localization as lz
R = js.R; OUT = os.path.join(R, "out", "latest")
CHROME = os.environ.get("CHROME")

def whitelist(rt): return {k: rt[k] for k in js.RT_KEYS if k in rt}

def collect(sims, loc=None):
    """loc = (tag, translator, localized model) for a non-English preview; rows are then localized from the same route rows."""
    jobs = []; recs = []
    for sc in sims:
        for ix, ev in enumerate(sc.events):
            if ev["kind"] != "email": continue
            key = "J-%s-%d" % (sc.sid, ix)
            if ev.get("real_baseline") and not loc:
                jobs.append({"key": key, "id": sc.base["id"], "J": None}); continue
            rec = copy.deepcopy(js.BD[sc.base["id"]]); rec["id"] = key; rec["n"] = sc.base["name"]
            rt = ev["rt"] if not loc else lz.localize_rt(ev["rt"], loc[1], js.model, loc[2])
            rec["rt"] = whitelist(rt); rec.pop("fx", None); rec.pop("hd", None)
            recs.append(rec); jobs.append({"key": key, "id": key, "J": None if ev.get("real_baseline") else ev["render"]})
    return jobs, recs

def render(jobs, recs, msinfo=None):
    from playwright.sync_api import sync_playwright
    src = open(os.path.join(OUT, "board_standalone.html")).read()
    m = re.search(r'(<script[^>]*id="cohort"[^>]*>)(.*?)(</script>)', src, re.S)
    page = src[:m.start(2)] + json.dumps(json.loads(m.group(2)) + recs, ensure_ascii=False).replace("</", "<\\/") + src[m.end(2):]
    if msinfo is not None:
        mm = re.search(r'(<script[^>]*id="msinfo"[^>]*>)(.*?)(</script>)', page, re.S)
        page = page[:mm.start(2)] + json.dumps(msinfo, ensure_ascii=False).replace("</", "<\\/") + page[mm.end(2):]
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
        # responsive fit: no email may be wider than its column at a phone width or a desktop width
        FIT = """([id,J])=>{document.getElementById('emo').hidden=false;var r=J?window.EMJ(id,J):null;if(!r){window.EMOPEN(id,null)}else{document.getElementById('emb').innerHTML=r.html}
            var e=document.querySelector('#emb .eml');if(!e)return null;var rb=e.getBoundingClientRect().right+1,bad=0;
            e.querySelectorAll('*').forEach(function(x){if(x.getBoundingClientRect().right>rb)bad++});return {bad:bad,sw:e.scrollWidth,cw:e.clientWidth}}"""
        for vw in (375, 1100):
            pg.set_viewport_size({"width": vw, "height": 900})
            for j in jobs:
                f = pg.evaluate(FIT, [j["id"], j["J"]]); out[j["key"]].setdefault("fit", {})[str(vw)] = bool(f and f["bad"] == 0 and f["sw"] <= f["cw"] + 1)
        b.close()
    os.unlink(tmp.name)
    if errs: raise SystemExit("page errors while rendering: %s" % errs[:3])
    return out, css

def words_of(text):
    t = text.split("Subject", 1)[-1]; return len(re.findall(r"\S+", t))

def PREVIEW(tag):
    """Evidence for a preview: a synthetic customer who has stated this language preference. It exists only for review."""
    return {"explicit": [{"locale": tag, "verified": True, "source": "preview_selection", "at": "2026-12-04"}]}

def strip_core(ev):
    return {k: v for k, v in ev.items() if k not in ("rt", "render", "email", "email_l", "locale")}

def adopting_section():
    """Adopting-to-Operating routes: advisor evidence, cross-tab by gap type and status (out-of-scope kept apart), feature coverage and the rendered email journeys (adopting_email.py)."""
    ap = os.path.join(OUT, "adopting_advice.json")
    if not os.path.exists(ap): return None
    import adopting_email as AE
    adv = json.load(open(ap)); R = json.load(open(os.path.join(os.path.dirname(OUT), "..", "programs", "adopting_routes.json")))
    jr = AE.build_all(); cov = json.load(open(os.path.join(OUT, "feature_coverage.json")))
    keep = ("record_id", "account_id", "gap_type", "outcome", "workflow", "facts", "hypotheses", "unknowns", "selected", "why_selected", "alternatives", "expected_behavior", "existing_recommendation", "reason", "member_factors", "people_lever", "participation", "recommendation_kind", "feature_held", "chain", "continuity", "in_scope")
    recs = [{k: r[k] for k in keep if k in r} for r in adv["records"]]
    inn = [r for r in recs if r["in_scope"]]; xt = {}
    for g in ("MEMBER_GAP", "ACTIVITY_GAP"):
        for o in ("Ready to recommend", "Needs additional verification", "No suitable recommendation", "Not suitable"): xt.setdefault(g, {})[o] = sum(1 for r in inn if r["gap_type"] == g and r["outcome"] == o)
    return {"routes": R["routes"], "progress": R["progress"], "limits_source": R["limits_source"], "forbidden_terms": R["forbidden_terms"], "portfolio": adv["portfolio"], "crosstab": xt, "out_of_scope": sum(1 for r in recs if not r["in_scope"]),
            "coverage": {"by_product_and_class": cov["by_product_and_class"], "candidate_reach": cov["candidate_reach"]}, "journeys": jr["journeys"], "not_emailable": jr["not_emailable_activity_gap"], "journey_meta": jr["_meta"],
            "email_text": "Implemented in shadow: Initial and FU1-3 for both routes are rendered below in seven languages. Post-email behaviour is SYNTHETIC and labelled; qualified linguistic review is pending.",
            "records": recs, "acceptance": _acceptance()}

def _acceptance():
    ap = os.path.join(OUT, "adopting_acceptance.json")
    if not os.path.exists(ap): return None
    a = json.load(open(ap)); mb = a["member_gap"]; er = a["email_review"]
    keep = ("account_id", "account", "before_primary", "after_primary", "before_situation", "after_situation", "changed", "assessment", "secondary", "secondary_notes", "evidence", "evidence_strength", "before_feature_in_email", "after_feature_in_email", "feature_not_offered", "source_disagreement", "role_status", "first_task")
    mb = {k: mb[k] for k in ("total", "situations", "changed", "before_access_first", "after_access_first", "access_contradicted_by_portal", "no_additional_licences_needed", "purchased_not_assigned", "feature_in_email_before", "feature_in_email_after", "feature_not_offered", "selection_rule", "role_status")} | {"rows": [{k: x.get(k) for k in keep} for x in a["member_gap"]["rows"]]}
    er = {k: er[k] for k in ("after", "before", "check_titles", "fu_distinct", "kind_variants", "variants_label", "journey_review", "emails_checked_after", "accounts_checked_after")}
    return {"_meta": a["_meta"], "states": a["states"], "criteria": a["criteria"], "guards": a["guards"], "member_gap": mb, "activity_gap": a["activity_gap"], "entitlements": a["entitlements"], "email_review": er, "continuity": a["continuity"], "findings": a["findings"], "matrix": a["matrix"], "draft": a["draft"], "roles": a["roles"], "caveats": a["caveats"], "q5": a["q5"], "by_gap": a["by_gap"], "final_acceptance": {k: v for k, v in a["final_acceptance"].items() if k != "participation"} | {"participation": [{k: x[k] for k in x if k != "email_text"} for x in a["final_acceptance"]["participation"]]}, "final_review": {k: v for k, v in a["final_review"].items() if k != "rows"} | {"rows": [{k: x[k] for k in ("account_id", "account", "type", "subject", "words", "evidence", "checks", "findings")} for x in a["final_review"]["rows"]]},
            "accounts": {k: {"readiness": v["readiness"], "flags": v["flags"], "chain": v["chain"], "before_after": v["before_after"]} for k, v in a["accounts"].items()}}

def slim_prepilot(d):
    """Board copy of the pre-pilot report: shorter guard text, no history item lists, no addresses (the source has none)."""
    out = {k: v for k, v in d.items() if k != "rows"}
    out["limitations"] = [
        "Counted communication channels are unconfirmed: mail from Account Managers, Mandrill and support tools is not visible, so the cap guard stays unknown.",
        "Mailbox history is complete for 93 of 99 Adopting accounts; the 239 Onboarding accounts are not yet scanned.",
        "Reply and bounce feeds cover the onboarding mailbox only; the reply scan reads no message bodies, so a hit is held, not classified.",
        "Pending on a ticket is read as waiting for Katalon until Linh confirms.",
        "Subscription, licence and lifecycle files are older than 24 hours and are refreshed at release, not now.",
        "The dry run uses the ledger in shadow mode: no delivery channel exists, by design."]
    rows = []
    for r in d["rows"]:
        r = dict(r); r["guards"] = [{"id": g["id"], "name": g["name"], "state": g["state"], "why": g["why"][:240]} for g in r["guards"]]
        h = dict(r["history"]); h.pop("items", None); r["history"] = h
        r["blockers"] = [{"guard": b["guard"], "state": b["state"]} for b in r.get("blockers", [])]
        rows.append(r)
    out["rows"] = rows
    return out

def build():
    msinfo = json.loads(re.search(r'<script[^>]*id="msinfo"[^>]*>(.*?)</script>', open(os.path.join(OUT, "board_standalone.html")).read(), re.S).group(1))
    sims = js.run_all(); jobs, recs = collect(sims); rendered, css = render(jobs, recs)
    data = {"generated": "shadow, nothing sent", "scenarios": []}
    core_en = []
    for sc in sims:
        rec = sc.record()
        for ix, ev in enumerate(rec["events"]):
            ev.pop("rt", None); ev.pop("render", None)
            if ev["kind"] == "email":
                r = rendered["J-%s-%d" % (sc.sid, ix)]; ev["email"] = {"html": r["html"], "text": r["text"].split("Evidence and checks")[0], "words": words_of(r["text"]), "open": r["open"], "done": r["done"], "paras": r["paras"], "links": r["links"], "fit": r.get("fit", {})}
        data["scenarios"].append(rec); core_en.append([strip_core(ev) for ev in rec["events"]])
    # one pass per supported language: same decisions, same counters, localized wording only
    loc = {"version": lz.VERSION, "default": lz.ENGLISH, "locales": [], "parity": {}, "missing": {}}
    for tag in lz.SUPPORTED:
        if tag == lz.ENGLISH: continue
        model_loc, tr = lz.localize_model(js.model, tag)
        js.LM = model_loc; js.LOCALE = lz.select_locale(PREVIEW(tag))
        try:
            sims_l = js.run_all(); jobs_l, recs_l = collect(sims_l, (tag, tr, model_loc))
            rend_l, _ = render(jobs_l, recs_l, lz.localize_msinfo(msinfo, model_loc))
        finally:
            js.LM = None; js.LOCALE = None
        same = True
        for si, sc in enumerate(sims_l):
            rec = sc.record(); core = [strip_core(ev) for ev in rec["events"]]
            if json.dumps(core, sort_keys=True, default=str) != json.dumps(core_en[si], sort_keys=True, default=str): same = False
            for ix, ev in enumerate(data["scenarios"][si]["events"]):
                if ev["kind"] != "email": continue
                r = rend_l["J-%s-%d" % (sc.sid, ix)]; txt = lz.polish(r["text"].split("Evidence and checks")[0], tag)
                ev.setdefault("email_l", {})[tag] = {"html": lz.polish(r["html"], tag), "text": txt, "units": lz.length_units(txt.split("Subject", 1)[-1], tag), "open": r["open"], "done": r["done"], "paras": r["paras"], "links": r["links"], "fit": r.get("fit", {})}
            data["scenarios"][si]["events"][0]["locale"] = data["scenarios"][si]["events"][0].get("locale")
        loc["parity"][tag] = same; loc["missing"][tag] = sorted(tr.missing)
        eff = lz.effective_locale(lz.select_locale(PREVIEW(tag)), "production")
        pk = lz.load_pack(tag)
        loc["locales"].append({"tag": tag, "name": lz.REG["supported"][tag]["name"], "native": lz.REG["supported"][tag]["native"], "implementation": pk["review"].get("implementation"), "automated": pk["review"].get("automated"), "linguistic": pk["review"].get("linguistic"), "ai_assisted": pk["review"].get("ai_assisted"), "notes": pk["review"].get("reviewer_notes", []), "production_locale": eff["locale"], "production_reason": eff.get("fallback_reason")})
    loc["locales"].insert(0, {"tag": "en", "name": "English", "native": "English", "implementation": "source language", "automated": "source language", "linguistic": "source language", "ai_assisted": "source language", "notes": [], "production_locale": "en", "production_reason": None})
    data["localization"] = loc
    data["adopting"] = adopting_section()
    op = os.path.join(OUT, "operational_readiness.json"); oc = os.path.join(OUT, "ops_check.json")
    if os.path.exists(op):
        o = json.load(open(op)); o["accounts"] = list(o["accounts"].values()); o["regression"] = json.load(open(oc)) if os.path.exists(oc) else None; data["operations"] = o
    pp = os.path.join(OUT, "prepilot_acceptance.json")
    if os.path.exists(pp): data["prepilot"] = slim_prepilot(json.load(open(pp)))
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
<div class="card"><h2 style="font-size:16px">Language</h2><p class="sub">Review the same scenario in every supported language. Decisions, counters and numbers stay identical; only the wording changes.</p><div class="sel" id="lsel" role="group" aria-label="Language"></div><div id="lstat" class="note"></div></div>
<div class="card"><h2 style="font-size:16px">Localization validation</h2><p class="sub" id="lnote"></p><div id="lval"></div></div>
<div class="card" id="adp" hidden><h2 style="font-size:16px">Adopting to Operating routes</h2><p class="sub" id="adpn"></p><div class="sel" id="adg" role="group" aria-label="Gap type"></div><div id="adr"></div><div class="sel" id="ada" role="group" aria-label="Account"></div><div id="adx"></div></div>
<div class="card" id="adj" hidden><h2 style="font-size:16px">Adopting email journeys (real accounts)</h2><p class="sub" id="adjn"></p><div id="adx2"></div><div class="sel" id="adjg" role="group" aria-label="Journey group"></div><div class="sel" id="adja" role="group" aria-label="Journey account"></div><div class="sel" id="adjs" role="group" aria-label="Journey scenario"></div><div id="adjv"></div><div id="adacc"></div></div>
<div class="sel" id="sel" role="group" aria-label="Scenario"></div><div id="main"></div></div>
<script id="jdata" type="application/json">%(data)s</script>
<script>(function(){var D=JSON.parse(document.getElementById('jdata').textContent).adopting;if(!D)return;var el=document.getElementById('adp');el.hidden=false;
function e(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')}
var G='member_gap',pg=0,sel=null,NM={member_gap:'Member gap',activity_gap:'Activity gap'},GT={member_gap:'MEMBER_GAP',activity_gap:'ACTIVITY_GAP'};
document.getElementById('adpn').textContent='One initial email and up to three follow-ups, limits shared with the New Account journey ('+D.limits_source+'). '+D.email_text;
function lines(L,c){return (L||[]).map(function(x){return '<div style="border-left:3px solid '+c+';padding:2px 8px;margin:2px 0">'+e(x)+'</div>'}).join('')}
function draw(){
 document.getElementById('adg').innerHTML=['member_gap','activity_gap'].map(function(g){return '<button aria-pressed="'+(G===g)+'" data-g="'+g+'">'+NM[g]+' ('+D.records.filter(function(r){return r.gap_type===GT[g]}).length+')</button>'}).join('');
 var R=D.routes[G];document.getElementById('adr').innerHTML='<table><thead><tr><th>Email</th><th>What it does</th><th>Evidence it uses</th></tr></thead><tbody>'+Object.keys(R).map(function(k){return '<tr><td><b>'+k+'</b></td><td>'+e(R[k])+'</td><td>'+(k==='Initial'?'Advisor record: facts and the recommended feature':'Same recommendation record, new evidence only; counters never reset')+'</td></tr>'}).join('')+'</tbody></table><p class="sub">Meaningful progress: '+e(D.progress[G])+'. '+e(D.progress.recommendation_adoption)+'</p>';
 var L=D.records.filter(function(r){return r.gap_type===GT[G]}),pages=Math.max(1,Math.ceil(L.length/10));if(pg>=pages)pg=pages-1;var P=L.slice(pg*10,pg*10+10);
 document.getElementById('ada').innerHTML=P.map(function(r){return '<button aria-pressed="'+(sel===r.record_id)+'" data-r="'+r.record_id+'">'+e(r.account_id)+' - '+e(r.outcome)+'</button>'}).join('')+'<span class="sub">Page '+(pg+1)+' of '+pages+' <button data-p="-1">Previous</button> <button data-p="1">Next</button></span>';
 var r=D.records.filter(function(x){return x.record_id===sel})[0]||P[0];if(!r){document.getElementById('adx').innerHTML='';return}
 var s=r.selected;document.getElementById('adx').innerHTML='<div class="ev"><div><h3>Evidence behind the emails</h3><dl><dt>Account</dt><dd>'+e(r.account_id)+'</dd><dt>Outcome</dt><dd>'+e(r.outcome)+'</dd><dt>Workflow</dt><dd>'+e(r.workflow||'')+'</dd><dt>First-match today</dt><dd>row '+e((r.existing_recommendation||{}).row)+', '+e((r.existing_recommendation||{}).practice||'none')+'</dd></dl>'+lines(r.facts,'#067647')+lines(r.hypotheses,'#b54708')+lines(r.unknowns,'#667085')+'</div><div>'+(s?'<h3>Recommendation carried through Initial, FU1, FU2 and FU3</h3><dl><dt>Feature</dt><dd>'+e(s.name)+' ('+e(s.type)+')</dd><dt>Outcome for customer</dt><dd>'+e(s.outcome)+'</dd><dt>Expected behavior</dt><dd>'+e(r.expected_behavior)+'</dd><dt>Why</dt><dd>'+e(r.why_selected)+'</dd></dl>':'<div class="noem">No customer-facing recommendation: '+e(r.reason||'')+'</div>')+'</div></div>'}
el.addEventListener('click',function(ev){var b=ev.target.closest('button');if(!b)return;if(b.dataset.g){G=b.dataset.g;pg=0;sel=null}else if(b.dataset.r){sel=b.dataset.r}else if(b.dataset.p){pg+=+b.dataset.p}draw()});draw()})();</script>
<script>(function(){var D=JSON.parse(document.getElementById('jdata').textContent).adopting;if(!D)return;document.getElementById('adj').hidden=false;
function e(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')}
var G='Member Gap',A=0,SC='no_change',L='en',PG=0;var SN={no_change:'No change after each email',adopted:'Recommendation adopted',reply:'Customer replies',later:'Relevant later',declined:'Declines',too_soon:'Too soon for a follow-up',language_change:'Language change at FU2',route_change:'Gap type changes at FU1',adopted_stalled:'Action done, not Operating yet',operating_other:'Reaches Operating another way',lost_qualification:'Loses qualification',support_case:'Support case',feature_changed:'Catalog feature changes',evidence_invalid:'New evidence invalidates',activity_to_member:'Activity Gap becomes Member Gap'};
document.getElementById('adjn').textContent=D.journey_meta.labels+' '+D.journey_meta.policy_note;
var X=D.crosstab,O=['Ready to recommend','Needs additional verification','No suitable recommendation','Not suitable'];
document.getElementById('adx2').innerHTML='<table><thead><tr><th>Eligible population</th>'+O.map(function(o){return '<th>'+o+'</th>'}).join('')+'</tr></thead><tbody>'+['MEMBER_GAP','ACTIVITY_GAP'].map(function(g){return '<tr><th>'+(g==='MEMBER_GAP'?'Member Gap':'Activity Gap')+'</th>'+O.map(function(o){return '<td>'+X[g][o]+'</td>'}).join('')+'</tr>'}).join('')+'</tbody></table><p class="sub">'+D.out_of_scope+' accounts missing both conditions are outside the campaign and are not counted above. Activity Gap accounts not emailable now: '+D.not_emailable.map(function(n){return e(n.account)+' ('+e(n.outcome)+')'}).join(', ')+'.</p>';
function J(){return D.journeys.filter(function(j){return j.group===G})}
function draw(){var L1=J(),pages=Math.max(1,Math.ceil(L1.length/10));if(PG>=pages)PG=pages-1;if(A>=L1.length)A=0;
 document.getElementById('adjg').innerHTML=['Member Gap','Activity Gap'].map(function(g){return '<button aria-pressed="'+(G===g)+'" data-g="'+g+'">'+g+' ('+D.journeys.filter(function(j){return j.group===g}).length+' journeys)</button>'}).join('');
 var P=L1.slice(PG*10,PG*10+10);document.getElementById('adja').innerHTML=P.map(function(j,i){return '<button aria-pressed="'+(PG*10+i===A)+'" data-a="'+(PG*10+i)+'">'+e(j.account)+(j.participation?' · '+e(j.participation.replace(/_/g,' ')):'')+'</button>'}).join('')+'<span class="sub">Page '+(PG+1)+' of '+pages+' <button data-p="-1">Previous</button> <button data-p="1">Next</button></span>';
 var j=L1[A];if(!j){document.getElementById('adjv').innerHTML='';return}
 var scs=Object.keys(j.scenarios);if(scs.indexOf(SC)<0)SC='no_change';
 document.getElementById('adjs').innerHTML=scs.map(function(k){return '<button aria-pressed="'+(SC===k)+'" data-s="'+k+'">'+e(SN[k]||k)+'</button>'}).join('');
 var byL=j.scenarios[SC],ev=byL[L]||byL.en,note=byL[L]?'':'<p class="sub">This scenario is shown in English only.</p>';
 var h='<div class="strip"><span class="chip real">Account '+e(j.account_id)+'</span><span class="chip">Record '+e(j.record_id)+'</span><span class="chip">'+e(j.situation||'')+'</span>'+(j.feature?'<span class="chip">Feature: '+e(j.feature)+(j.feature_held?' (held: needs admin-page check, not in the email)':'')+'</span>':'<span class="chip na">No feature in the emails: participation first</span>')+'</div>'+note+(j.route_change_note&&SC==='route_change'?'<p class="sub">'+e(j.route_change_note)+'</p>':'');
 var AC=D.acceptance&&D.acceptance.accounts[j.account_id],RR=D.records.filter(function(r){return r.account_id===j.account_id})[0];if(AC){var rd=AC.readiness;h+='<div class="card"><h3>Readiness</h3><table><tbody>'+[['analysis','Analysis Ready'],['recommendation','Recommendation Ready'],['content','Content Ready'],['send','Send Eligible']].map(function(k){return '<tr><th>'+k[1]+'</th><td>'+e(rd[k[0]].state)+'</td><td>'+e(rd[k[0]].why)+'</td></tr>'}).join('')+'</tbody></table>'+(AC.before_after?'<p class="sub">Before: '+e(String(AC.before_after.before.primary||'-').replace(/_/g,' '))+', feature in email '+e(AC.before_after.before.feature_in_email||'none')+'. After: '+e(String(AC.before_after.after.primary||'-').replace(/_/g,' '))+', feature in email '+e(AC.before_after.after.feature_in_email||'none')+'.</p>':'')+(AC.chain?'<h3>Recommendation chain</h3><table><tbody>'+AC.chain.map(function(c){return '<tr><th>'+e(c.stage)+'</th><td>'+e(c.text)+'</td></tr>'}).join('')+'</tbody></table>':'')+(AC.flags.length?'<p class="sub">Email quality flags: '+AC.flags.map(function(f){return e(f.severity+': '+f.title)}).join('; ')+'</p>':'')+'</div>'}
 var RV=(D.acceptance&&D.acceptance.email_review.journey_review[j.account_id])||{};ev.forEach(function(x){var c=x.continuity;var rv=x.email&&RV[x.email.type];h+='<div class="card"><div class="ev"><div><h3>'+(x.step===0?'Initial':'Step '+x.step)+' · day '+x.day+'</h3><div class="strip"><span class="chip '+(x.step===0?'real':'sim')+'">'+e(x.kind)+'</span><span class="chip">'+e(x.decision)+'</span>'+(x.route_changed?'<span class="chip sim">route changed</span>':'')+'</div><div class="ctr"><span>Emails sent <b>'+x.sent_counter+'</b> of 4</span></div><dl>'+(rv?'<dt>Objective</dt><dd>'+e(rv.objective)+'</dd><dt>Customer evidence used</dt><dd>'+e(rv.evidence)+'</dd><dt>Recommendation</dt><dd>'+e(rv.recommendation)+'</dd><dt>Expected customer behaviour</dt><dd>'+e(rv.expected_behavior||'')+'</dd><dt>Trigger for next email</dt><dd>'+e(rv.next_trigger)+'</dd><dt>Stop conditions</dt><dd>'+rv.stop.map(e).join('; ')+'</dd>':'')+'<dt>Both conditions reassessed</dt><dd>members missing: '+x.reassessment.member_gap+', activity missing: '+x.reassessment.activity_gap+' ('+e(x.reassessment.source)+')</dd><dt>Recommendation adoption</dt><dd>'+e(c.recommendation_adoption)+' (tracked apart from the Operating gap)</dd><dt>Observed behaviour</dt><dd>'+e(c.actual_observed_behavior==null?'none yet':c.actual_observed_behavior)+'</dd><dt>Recommendation record</dt><dd class="mono">'+e(c.recommendation_id)+'</dd><dt>Recommended action</dt><dd>'+e(c.recommended_action||'none')+'</dd><dt>Expected behaviour</dt><dd>'+e(c.expected_adoption_behavior||'')+'</dd><dt>History</dt><dd>'+c.communication_history.map(function(m){return e(m.type)+' d'+m.day+' '+e(m.locale)}).join(' → ')+'</dd><dt>Next decision</dt><dd>'+e(c.next_communication_decision)+'</dd></dl></div><div>'+(x.email?'<div class="lbl">'+e(x.email.objective)+' · '+x.email.words+' words</div>'+x.email.html:'<div class="noem">No email: '+e(x.decision)+'</div>')+'</div></div></div>'});
 document.getElementById('adjv').innerHTML=h}
(function(){var Q=D.acceptance;if(!Q)return;var h='<h2 style="font-size:16px;margin-top:24px">Corrective acceptance (shadow, nothing sent)</h2><p class="sub">'+e(Q._meta.purpose)+' Four readiness states are separate. Synthetic scenarios and unavailable production feeds are labelled.</p>';
function T(hd,rows){return '<table><thead><tr>'+hd.map(function(x){return '<th>'+e(x)+'</th>'}).join('')+'</tr></thead><tbody>'+rows.map(function(r){return '<tr>'+r.map(function(c){return '<td>'+e(c)+'</td>'}).join('')+'</tr>'}).join('')+'</tbody></table>'}
var st=Q.states,SR=function(k,g){var o=(st[k]||{})[g]||{};return Object.keys(o).map(function(a){return a+' '+o[a]}).join(', ')};
h+='<h3>1. Readiness (explicit criteria)</h3>'+T(['State','Criteria','Member Gap (91)','Activity Gap (8)'],[['Analysis Ready',Q.criteria['Analysis Ready'],SR('analysis','MEMBER_GAP'),SR('analysis','ACTIVITY_GAP')],['Recommendation Ready',Q.criteria['Recommendation Ready'],SR('recommendation','MEMBER_GAP'),SR('recommendation','ACTIVITY_GAP')],['Content Ready',Q.criteria['Content Ready'],SR('content','MEMBER_GAP'),SR('content','ACTIVITY_GAP')],['Send Eligible',Q.criteria['Send Eligible'],'No: 0 of 91','No: 0 of 8']])+'<p class="sub">Content Ready means the four emails build and pass semantic validation. It does not make an account Send Eligible. Mandatory guards:</p>'+T(['Guard','Status'],Q.guards);
var q5=Q.q5,QC=q5.counts,PGS={};function pager(id,hd,rows,fn){PGS[id]={hd:hd,rows:rows,fn:fn,p:0};return '<div id="pg_'+id+'"></div>'}
function drawPg(id){var o=PGS[id],sl=o.rows.slice(o.p*10,o.p*10+10);document.getElementById('pg_'+id).innerHTML=T(o.hd,sl.map(o.fn))+'<p class="sub"><button type="button" data-pg="'+id+'" data-d="-1">Previous</button> <button type="button" data-pg="'+id+'" data-d="1">Next</button> Page '+(o.p+1)+' of '+Math.max(1,Math.ceil(o.rows.length/10))+' ('+o.rows.length+' rows, 10 per page)</p>'}
var OP=JSON.parse(document.getElementById('jdata').textContent).operations;if(OP){var RLg=OP.real_ledger,SY=OP.synthetic.summary,RG=OP.regression;h+='<h3>Operational readiness: shared foundation for Onboarding and Adopting</h3><p class="sub">Shadow mode. Nothing was sent, published or enabled. '+e(OP.separation)+'</p>'+T(['Measure','Real history','Synthetic scenarios'],[['Ledger',RLg.events+' events, '+RLg.journeys+' journeys, chain valid: '+RLg.chain_valid,SY.synthetic_events+' events, '+SY.synthetic_journeys+' journeys, chain valid: '+SY.chain_valid],['Sends confirmed',RLg.sends_confirmed,'simulated only'],['Families',RLg.families.join(', '),SY.families.join(', ')],['Regression',RG?RG.pass+' of '+(RG.pass+RG.fail)+' checks pass':'not run',SY.passed+' of '+SY.scenarios+' scenarios, '+SY.checks_passed+' of '+SY.checks+' checks pass']])+'<h4>Audit of the eight logical agents</h4>'+T(['Agent','Status','Existing components','Added in this phase','Still missing'],OP.audit.map(function(a){return [a.agent,a.status,a.existing,a.added,a.missing]}))+'<h4>Reviewed accounts: Customer Evidence, Recommendation, Journey History, Release Guards, Decision, Expected Outcome, Monitoring Result (REAL evidence)</h4>'+pager('opa',['Account','Customer evidence','Recommendation','Journey history','Release guards','Decision','Expected outcome','Monitoring result'],OP.accounts,function(a){var g=a.guards,np=g.filter(function(x){return x.state!=='pass'});return [a.account_id+' '+a.account+' ('+a.gap_type.replace('_',' ')+')',a.evidence.slice(0,2).map(function(x){return x.value}).join('; ')||'none',a.recommendation.action+' (version '+a.recommendation.version+', '+a.recommendation.kind.replace(/_/g,' ')+', '+a.recommendation.status+')',a.history.events+' events; '+a.history.comms.length+' planned, '+a.history.comms.filter(function(c){return c.rendered}).length+' rendered, '+a.history.counters.sent+' sent',g.filter(function(x){return x.state==='pass'}).length+' pass; blocked by: '+(np.map(function(x){return x.name+' ('+x.state+')'}).join(', ')||'none'),a.decision.decision+(a.decision.intended?' (intended '+a.decision.intended+')':'')+': '+a.decision.reason,(a.expected_outcome.behavior||'none recorded').replace(/\\.$/,'')+'. '+a.expected_outcome.tracked_separately,a.monitoring.summary]})+'<h4>Release guards across the reviewed accounts</h4>'+T(['Guard','Pass','Unknown','Fail'],Object.keys(OP.guard_summary).map(function(k){var g=OP.guard_summary[k];return [g.name,g.pass,g.unknown,g.fail]}))+'<h4>Operational scenarios (SYNTHETIC: invented events through the real code, no customer evidence)</h4>'+pager('ops',['Scenario','Family','Result','Checks'],OP.synthetic.scenarios,function(x){return [x.id+' '+x.name,x.family,x.pass?'Pass':'Fail',x.checks.map(function(c){return (c.pass?'Pass: ':'Fail: ')+c.check}).join(' | ')]})+'<h4>Verified blockers and dependencies</h4>'+pager('opb',['Blocker','Kind','Affected accounts or capability','Needed'],OP.blockers,function(b){return [b.blocker,b.kind,b.affects,b.needs]});}
/*PREPILOT*/
var FA=Q.final_acceptance,RL=FA.release;h+='<h3>Release readiness: four separate statuses</h3><p class="sub">Nothing was sent, published or enabled. Each status answers a different question.</p>'+T(['Status','Result','Evidence'],RL.statuses.map(function(s){return [s.name,s.status,s.summary+' '+s.detail.join(' ')]}))+'<h4>Remaining verified blockers for production sending</h4>'+pager('rb',['Blocker','Affected accounts or capability','State','Needed'],RL.blockers,function(r){return [r.blocker,r.affects,r.state,r.needs]})+'<h3>Final acceptance: three levels of value</h3><p class="sub">'+Object.keys(FA.levels).map(function(k){return e(k+': '+FA.levels[k])}).join(' ')+' FU2 states the outcome in '+FA.fu2_states_outcome+' of 9 journeys and repeats the Initial action in '+FA.fu2_repeats_action+'.</p>'+pager('lv',['Account','Functionality (Initial)','Workflow improvement (Initial)','Customer outcome (FU2)'],FA.rows,function(r){return [r.account_id+' '+r.account,r.functionality,r.workflow,r.outcome]})+FA.rows.slice(0,9).map(function(r){return '<details><summary><b>FU2 before and after: '+e(r.account_id+' '+r.account)+'</b></summary>'+T(['','Text'],[['Before',r.before_fu2],['After',r.after_fu2]])+'</details>'}).join('')+'<h3>Member Gap participation guidance</h3><p class="sub">Broader participation, not another interaction. No role is named and no individual usage is shown.</p>'+pager('pg',['Account','Who benefits','Verified basis','Practical action','Why it helps','Role evidence'],FA.participation,function(r){return [r.account_id+' '+r.account,r.who,r.basis,r.action,r.why+' '+r.benefit,r.role_status]})+'<h3>Validation failures resolved (#5, #10, #11, #18)</h3>'+FA.failures.map(function(f){return '<details><summary><b>Check '+e(f.id)+'</b> · '+e(f.wrong)+' was incorrect, the implementation is correct</summary>'+T(['Item','Finding'],[['Requirement',f.requirement],['Expected',f.expected],['Actual',f.actual],['Root cause',f.root_cause],['Production impact',f.impact],['Resolution',f.resolution],['Regression evidence',f.evidence]])+'</details>'}).join('');
var FR=Q.final_review;h+='<h3>0. Final customer-facing content review ('+FR.emails+' emails, '+FR.journeys+' journeys)</h3><p class="sub">'+e(FR.scope)+' '+e(FR.rule)+'</p>'+T(['Check','What it means','Passed'],Object.keys(FR.checks).map(function(k){return [k,FR.checks[k],FR.passed[k]+' of '+FR.emails]}))+'<p class="sub">Recent-activity tiles: '+FR.tiles_before+' of '+FR.journeys+' Initial Emails before, '+FR.tiles_after+' after. Mechanical wording: '+FR.mechanical_before+' before, '+FR.mechanical_after+' after. Distinct FU2 texts: '+FR.distinct_fu2_texts+' for '+FR.distinct_actions+' recommended actions. SCSK FU2 identical to Momentum FU2: '+FR.scsk_vs_momentum_fu2_identical_before+' before, '+FR.scsk_vs_momentum_fu2_identical_after+' after. Held journey kept: '+FR.held.map(function(x){return e(x.account_id+' '+x.account+' ('+x.state+')')}).join('; ')+'.</p>'+pager('fr',['Account','Email','Evidence used','Factual','Evidence','Actionable','Value','Continuity'],FR.rows,function(r){var c=r.checks,P=function(b){return b?'Pass':'Review'};return [r.account_id+' '+r.account,r.type+' · '+r.words+' words',r.evidence,P(c.factual),P(c.evidence),P(c.actionable),P(c.value),P(c.continuity)]})+FR.examples.map(function(x){return '<details><summary><b>Before and after: '+e(x.account_id+' '+x.account)+'</b></summary>'+T(['Email','Before','After'],['initial','FU1','FU2','FU3'].map(function(t){return [t,x.before[t]?x.before[t].subject+' | '+x.before[t].text:'(none)',x.after[t]?x.after[t].subject+' | '+x.after[t].text:'(none)']}))+'</details>'}).join('');
h+='<h3>0a. Q5: the Initial Email is actionable (before and after)</h3><p class="sub">'+e(q5.rule)+'</p>'+T(['Measure','Before','After'],[['Member Gap Initial Emails with a concrete action',QC.member_gap_before_with_concrete_action+' of '+QC.member_gap_total,QC.member_gap_after_actionable+' of '+QC.member_gap_total+' (held: '+QC.member_gap_held+')'],['Actions used after',Object.keys(QC.member_gap_after_by_action).map(function(k){return k.replace(/_/g,' ')+' '+QC.member_gap_after_by_action[k]}).join(', '),''],['Activity Gap Initial Emails with a feature action','-',QC.activity_gap_actionable+' of 8 (held: '+QC.activity_gap_held+')']])+'<p class="sub">Follow-up roles: '+Object.keys(q5.followup_roles).map(function(k){return e(k+' = '+q5.followup_roles[k])}).join('. ')+'.</p>'+q5.examples.map(function(x){return '<details><summary><b>'+e(x.account_id+' '+x.account)+'</b> · '+e(x.kind)+(x.outcome!=='Ready to recommend'?' · HELD':'')+'</summary>'+T(['','Initial Email text'],[['Before',x.before?x.before.subject+' | '+x.before.text:'(no email)'],['After',x.after?x.after.subject+' | '+x.after.text:'HELD, no email: '+(x.reason||x.outcome)]])+'</details>'}).join('');
var RO=Q.roles;h+='<h3>0b. Project-role observations ('+RO.total+' accounts)</h3><p class="sub">'+e(RO.correction)+' '+e(RO.rule)+' Access changes recommended: '+RO.access_changes_recommended+'. Participation stays eligible: '+RO.participation_eligible+'. Held for another reason: '+RO.held_other_reason+'.</p>'+pager('roles',['Account','Status','Warehouse (read)','Portal (read)','Verify','Impact'],RO.rows,function(r){return [r.account_id+' '+r.account,r.status,r.warehouse.with_role+' of '+r.warehouse.licensed+' with a role, '+r.warehouse.lacking+' lack ('+r.warehouse.snapshot+')',r.portal.explicit_roles+' roles, '+r.portal.admin_only_roles+' admin-only, '+r.portal.empty+' empty, '+r.portal.unknown+' unreadable ('+r.portal.fetched_at+')',r.verification,r.eligibility]})+'<p class="sub">Definitions: '+e(RO.rows[0].definitions.join(' '))+'</p>';
var CV=Q.caveats;h+='<h3>0c. The '+CV.previous_total+' caveated recommendations</h3><p class="sub">'+e(CV.rule)+' Now: '+CV.now_held+' held, '+CV.now_with_caveat+' kept with a stated contribution, '+CV.now_clean+' clean. Caveat kinds across all accounts: '+Object.keys(CV.by_kind_all_accounts).map(function(k){return e(CV.kinds[k]+' '+CV.by_kind_all_accounts[k])}).join('; ')+'.</p>'+pager('cav',['Account','Now','Caveat kinds','Detail','Resolution'],CV.rows,function(r){return [r.account_id+' '+r.account,r.now,r.kinds.map(function(k){return CV.kinds[k]}).join('; ')||'none',r.caveats.map(function(c){return c.text}).join(' | ')||'-',r.resolution]});
var A58=Q.activity_gap.filter(function(a){return a.account_id==='1290458'})[0];if(A58&&A58.release_readiness){var W=A58.release_readiness;h+='<h3>0d. Account 1290458: Scheduling and Release Readiness</h3><p class="sub"><b>'+e(W.verdict)+'.</b> '+e(W.decision)+'</p>'+T(['Candidate','Verified evidence'],[['Scheduling automated test runs (retained)',W.supports.join(' ')],['Release Readiness (considered, not retained)',W.weak.join(' ')]])}
var M=Q.member_gap;h+='<h3>2. Member Gap: before and after on the same 91 accounts</h3><p class="sub">Access-first: '+M.before_access_first+' before, '+M.after_access_first+' after. Project-role evidence: '+Object.keys(M.role_status).filter(function(k){return k!=='none'}).map(function(k){return M.role_status[k]+' '+k}).join(', ')+'; access is only considered when both sources agree. Primary changed for '+M.changed+'. Features in the email: '+M.feature_in_email_before+' before, '+M.feature_in_email_after+' after; '+M.feature_not_offered+' features not offered because members are not shown to be ready. Rule: '+e(M.selection_rule)+'</p>'+T(['Situation','Before','After','Intervention','Confirmed','Inferred'],Object.keys(M.situations).map(function(k){var v=M.situations[k];return [v.label,v.before,v.after,v.intervention,v.confirmed,v.inferred]}));
var PGM=0,MR=M.rows;function mrows(){var sl=MR.slice(PGM*10,PGM*10+10);document.getElementById('mgpage').innerHTML=T(['Account','Before','After','Evidence','Secondary','Feature (before > after)'],sl.map(function(r){return [r.account_id+' '+r.account,String(r.before_primary).replace(/_/g,' '),String(r.after_primary).replace(/_/g,' ')+(r.changed?' (changed)':''),r.evidence_strength+': '+(r.evidence||[]).join('; '),(r.secondary_notes||[]).join('; ')||(r.secondary||[]).join('; '),(r.before_feature_in_email||'none')+' > '+(r.after_feature_in_email||(r.feature_not_offered?'none (not offered: '+r.feature_not_offered.name+')':'none'))]}))+'<p class="sub"><button type="button" id="mgp">Previous</button> <button type="button" id="mgn">Next</button> Page '+(PGM+1)+' of '+Math.ceil(MR.length/10)+' ('+MR.length+' accounts, 10 per page)</p>'}
h+='<div id="mgpage"></div>';
var mx=Q.matrix;h+='<h3>3. Quality issue resolution matrix</h3>'+T(['#','Issue','Before','After','Status','How verified'],mx.map(function(m){return [m.id,m.issue,m.before,m.after,m.status,m.verification]}))+'<p class="sub">A check passing is not the evidence: each row was also verified by reading the rendered emails or the record.</p>';
h+='<h3>4. Activity Gap accounts (8)</h3>'+Q.activity_gap.map(function(a){var o=a.operating_gap;return '<details><summary><b>'+e(a.account_id+' '+a.account)+'</b> · '+e(a.outcome)+'</summary>'+T(['Item','Detail'],[['Package',[a.package.sku,a.package.program,a.package.plan,'licensed '+a.package.licensed,'purchased '+a.package.purchased,a.package.projects+' projects'].join(', ')],['Entitlements',Object.keys(a.entitlements).map(function(k){return k+': '+a.entitlements[k]}).join('; ')],['Operating gap','best week '+o.best_week_active_users+' of '+o.users_needed_total+' needed; at mark '+o.at_mark_4w+'; close '+o.close_4w+'; no action '+o.no_action_4w],['Recent usage (4 weeks, users)',Object.keys(a.recent_usage.counted_users_4w).map(function(k){return k+' '+a.recent_usage.counted_users_4w[k]}).join('; ')],['History',a.history.text+'; runs 12w manual '+a.history.runs_12w.manual+', automated '+a.history.runs_12w.automated+', uploaded '+a.history.runs_12w.uploaded],['Workflow',a.workflow||'none matched'],['Confirmed needs',(a.confirmed_needs.join('; ')||'none')+' '+(a.confirmed_needs_note||'')],['Inferred',a.inferred.join('; ')||'none'],['Candidates',a.candidates.map(function(c){return c.name+(c.eligible?'':' (excluded)')}).join('; ')],['Exclusions',a.exclusions.map(function(c){return c.name+': '+c.why}).join(' | ')||'none'],['Held for entitlement',a.held_for_entitlement.map(function(c){return c.name+' '+c.why}).join(' | ')||'none'],['Candidate comparison',a.comparison?(a.comparison.close_call?'CLOSE CALL. ':'')+'Selected '+a.comparison.selected.name+' against '+a.comparison.rivals.map(function(r){return r.name}).join(', ')+'. '+a.comparison.rule:'-'],['Selected',a.selected?a.selected.name+': '+(a.selected.why||''):'None: '+(a.reason||'')],['Expected outcome',a.expected_outcome||'-'],['Still to verify',a.verification.join('; ')],['Reviewer note',a.review_note]].concat(a.draft_investigation?[['Draft investigation',a.draft_investigation]]:[]).concat(a.release_readiness?[['Release Readiness',a.release_readiness.verdict+'. For: '+a.release_readiness.supports.join(' ')+' Against: '+a.release_readiness.weak.join(' ')+' Decision: '+a.release_readiness.decision]]:[]))+'</details>'}).join('');
var E=Q.entitlements;h+='<h3>5. Entitlement dependencies ('+E.total+' entries)</h3>'+T(['Type','Features','Evidence needed','Authorized source','Available now'],['A','B','C'].map(function(k){return [E.type_names[k],E.by_type[k],E.evidence[k].needed,E.evidence[k].authorized,E.evidence[k].now]}))+'<p class="sub">'+e(E.ai_note)+'</p>';
var V=Q.email_review;h+='<h3>6. Rendered email validation ('+V.accounts_checked_after+' accounts, '+V.emails_checked_after+' emails)</h3>'+T(['Check','Before (accounts)','After (accounts)'],Object.keys(V.check_titles).map(function(k){return [k+' '+V.check_titles[k],(V.before.counts[k]||0)+' of '+V.before.n,(V.after.counts[k]||0)+' of '+V.after.n]}))+'<p class="sub">Follow-up texts: '+V.fu_distinct.distinct_FU2_texts+' distinct FU2 and '+V.fu_distinct.distinct_FU3_texts+' distinct FU3 (before: 1 and 1). Interventions present: '+V.fu_distinct.interventions_present.join(', ')+'.</p>';
h+='<h3>7. Follow-up variants by intervention ('+e(V.variants_label)+')</h3>'+Object.keys(V.kind_variants).map(function(k){var v=V.kind_variants[k];return '<details><summary><b>'+e(k.replace(/_/g,' '))+'</b> · SYNTHETIC'+(v.findings&&v.findings.length?' · '+v.findings.length+' validator findings':'')+'</summary>'+(v.emails?T(['Email','Subject','Text'],v.emails.map(function(m){return [m.type,m.subject,m.text]})):'<p class="sub">'+e(v.hold)+'</p>')+'</details>'}).join('');
h+='<h3>8. Journey continuity (synthetic)</h3>'+T(['Account','Scenario','Decisions','History kept'],Q.continuity.map(function(r){return [r.account,r.scenario.replace(/_/g,' '),r.steps.map(function(s){return s.decision+(s.email?'('+s.email+')':'')}).join(' > '),r.history_kept?'yes':'NO']}));
var F=Q.findings;function L(t,a){return '<h4>'+t+'</h4><ul>'+a.map(function(x){return '<li>'+e(typeof x==='string'?x:x.id+' ['+x.severity+'] '+x.text)+'</li>'}).join('')+'</ul>'}
h+='<h3>9. Acceptance report</h3>'+L('Verified findings',F.verified)+L('Quality issues',F.quality)+L('Remaining evidence gaps',F.evidence_gaps)+L('Business decisions required',F.decisions)+L('Production dependencies',F.dependencies);
document.getElementById('adacc').innerHTML=h;mrows();Object.keys(PGS).forEach(drawPg);document.getElementById('adacc').addEventListener('click',function(v){var b=v.target.closest('button');if(!b)return;if(b.dataset.pg){var o=PGS[b.dataset.pg],d=+b.dataset.d;if(o.p+d>=0&&(o.p+d)*10<o.rows.length){o.p+=d;drawPg(b.dataset.pg)}return}if(b.id==='mgp'&&PGM>0){PGM--;mrows()}if(b.id==='mgn'&&(PGM+1)*10<MR.length){PGM++;mrows()}})})();
document.getElementById('adj').addEventListener('click',function(v){var b=v.target.closest('button');if(!b)return;if(b.dataset.g){G=b.dataset.g;A=0;PG=0}else if(b.dataset.a){A=+b.dataset.a}else if(b.dataset.s){SC=b.dataset.s}else if(b.dataset.p){PG+=+b.dataset.p;A=PG*10}draw()});
document.getElementById('lsel').addEventListener('click',function(v){var b=v.target.closest('button');if(b){L=b.getAttribute('data-l');draw()}});draw()})();</script>
<script>(function(){var D=JSON.parse(document.getElementById('jdata').textContent),S=D.scenarios,V=D.validation||{},cur=0,L='en',LO=D.localization||{locales:[]},LC=LO.locales||[];
function e(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')}
var TN={initial:'Initial email',individual_initial:'Initial email (individual)',milestone:'Next milestone email',milestone_guidance:'Guidance after progress',FU1:'Follow-up 1 (barrier and enablement)',FU2:'Follow-up 2 (product value and expectation)',FU3:'Follow-up 3 (adoption intent)'};
var CAT=[['decision','Decision continuity'],['content','Rendered content continuity'],['quality','Email content quality'],['control','Communication control']];
function val(){var h='<table class="val"><thead><tr><th>Scenario</th>'+CAT.map(function(c){return '<th>'+c[1]+'</th>'}).join('')+'</tr></thead><tbody>';
 S.forEach(function(s){var v=(V[s.id]||{});h+='<tr><th>'+e(s.id+' '+s.title)+'</th>'+CAT.map(function(c){var r=v[c[0]]||{r:'Not Validated',n:''};var k=r.r==='Pass'?'pass':r.r==='Fail'?'fail':r.r==='Not Applicable'?'na':'nv';return '<td><span class="chip '+k+'">'+e(r.r)+'</span> <span class="note">'+e(r.n)+'</span></td>'}).join('')+'</tr>'});
 document.getElementById('val').innerHTML=h+'</tbody></table>'}
function list(a){return a&&a.length?'<ul style="margin:0;padding-left:16px">'+a.map(function(x){return '<li>'+e(x)+'</li>'}).join('')+'</ul>':'None'}
function obs(a){if(!a||!a.length)return 'No recommended step to observe';return '<table><thead><tr><th>Step</th><th>Was</th><th>Now</th><th>Result</th></tr></thead><tbody>'+a.map(function(o){var L={d:'Done',m:'Missing',u:'Unknown'};return '<tr><td>'+e(o.text)+'</td><td>'+L[o.baseline]+'</td><td>'+L[o.now]+'</td><td>'+e(o.why)+(o.progress?' (counts as progress)':'')+'</td></tr>'}).join('')+'</tbody></table>'}
function evHTML(s,ev,i){var lc=LC.filter(function(x){return x.tag===L})[0]||{},real=ev.real_baseline,tag='<span class="chip '+(real?'real':'sim')+'">'+(real?'REAL baseline':'SIMULATED')+'</span>';
 var title=(ev.group?e(ev.label)+' · ':'')+(ev.kind==='email'?'Email '+(ev.n||'')+' · '+(TN[ev.email_type]||ev.email_type):(ev.decision+' · no email')) ;
 var d='<dl><dt>Week and type</dt><dd>Week '+ev.week+' (day '+ev.day+') · '+e(ev.kind==='email'?(TN[ev.email_type]||ev.email_type):ev.decision+', no email')+'</dd>'
  +'<dt>Target milestone</dt><dd>'+(ev.target==null?'None':'Milestone '+ev.target)+'</dd><dt>Trigger condition</dt><dd>'+e(ev.trigger)+(ev.label?'. '+e(ev.label):'')+'</dd>'
  +'<dt>Previously recommended</dt><dd>'+list(ev.previous)+'</dd><dt>Expected vs observed</dt><dd>'+(ev.expected&&ev.expected.length?list(ev.expected.map(function(x){return x.text+' · expected: '+x.criterion+' · source: '+x.source})):'Not applicable')+(ev.observed?obs(ev.observed):'')+(ev.note?'<div class="note">'+e(ev.note)+'</div>':'')+'</dd>'
  +'<dt>Progress assessment</dt><dd>'+e(ev.assessment)+'</dd><dt>Remaining actions</dt><dd>'+list(ev.remaining)+'</dd><dt>Reason for this decision</dt><dd>'+e(ev.reason)+(ev.hold_until?' Held until '+e(ev.hold_until)+'.':'')+'</dd>'
  +'<dt>Expected outcome</dt><dd>'+(ev.expected_outcome&&ev.expected_outcome.length?list(ev.expected_outcome):'None')+'</dd><dt>Next decision</dt><dd>'+(ev.forecast?'No change: '+e(ev.forecast.if_no_change)+'<br>Progress: '+e(ev.forecast.if_progress):'Journey ends or waits for a person')+'</dd>'
  +'<dt>Language</dt><dd>'+e(lc.native||'English')+' ('+e(L)+'). Preview language chosen by the reviewer; in a real journey the selection rules decide and the evidence source is stored with the journey.</dd>'
  +'<dt>Counters</dt><dd><div class="ctr"><span>Consecutive follow-ups <b>'+ev.counters.consecutive_followups+'</b></span><span>Total proactive <b>'+ev.counters.total_proactive+'</b></span></div></dd></dl>';
 var em=ev.email?(L==='en'?ev.email:((ev.email_l||{})[L]||null)):null;
 var cnt=em?(L==='en'?em.words+' words':em.units+(L.slice(0,2)==='zh'?' characters and words':' words')):'';
 var m=em?'<div class="lbl">Customer-facing email · '+e(lc.native||'English')+' ('+e(L)+') · '+cnt+'</div>'+em.html:'<div class="noem"><b>'+e(ev.decision)+': no email is generated.</b><br>'+e(ev.reason)+'</div>';
 return '<div class="card"><h3>'+title+' '+tag+'</h3><div class="ev"><div><div class="lbl">Internal decision (not in the email)</div>'+d+'</div><div>'+m+'</div></div></div>'}
function show(i){cur=i;var s=S[i];document.getElementById('sel').querySelectorAll('button').forEach(function(b,k){b.setAttribute('aria-pressed',k===i)});
 var h='<div class="card"><h2 style="font-size:18px">'+e(s.id+' · '+s.title)+'</h2><p class="sub">'+e(s.purpose)+'</p><div class="strip"><span class="chip '+(s.real_baseline?'real':'sim')+'">'+e(s.base)+'</span><span class="chip">'+e(s.family==='individual'?'Individual journey: at most 3 emails':'Account journey, '+s.licences+' licences, deadline '+(s.deadline||'').slice(0,10))+'</span><span class="chip">'+s.emails+' emails</span><span class="chip">Total proactive '+s.final_counters.total_proactive+'</span></div></div>';
 s.events.forEach(function(ev,k){h+=evHTML(s,ev,k)});document.getElementById('main').innerHTML=h;history.replaceState(null,'','#'+s.id)}
function lang(){document.getElementById('lsel').innerHTML=LC.map(function(x){return '<button type="button" aria-pressed="'+(x.tag===L)+'" data-l="'+e(x.tag)+'" lang="'+e(x.tag)+'">'+e(x.native)+' · '+e(x.tag)+'</button>'}).join('');
 var c=LC.filter(function(x){return x.tag===L})[0]||{};document.getElementById('lstat').innerHTML=L==='en'?'English is the default and the fallback language.':'Automated validation: '+e(c.automated)+'. AI-assisted review: '+e((c.ai_assisted||'').split(':')[0])+'. Qualified human review: <b>'+e(c.linguistic)+'</b>. Production sending uses '+e(c.production_locale)+(c.production_reason?' ('+e(c.production_reason)+')':'')+' until the review is approved.'}
function lval(){var C=LO.check;if(!C){return}document.getElementById('lnote').textContent=C.note;var h='<div class="strip"><span class="chip '+(C.summary.failed?'fail':'pass')+'">'+(C.summary.checks-C.summary.failed)+' of '+C.summary.checks+' automated checks passed</span><span class="chip nv">Qualified human review: pending for every non-English language</span></div><p class="sub"><b>Phase: Implementation Complete — Production Localization Pending.</b> Production dependencies: qualified linguistic review of each language and a verified customer language preference.</p><h3 style="font-size:14px;margin:12px 0 6px">Readiness by language</h3><table><thead><tr><th>Language</th><th>Implementation</th><th>Automated</th><th>AI-assisted review</th><th>Qualified human review</th><th>Production sending</th></tr></thead><tbody>'+LO.locales.filter(function(x){return x.tag!=='en'}).map(function(x){return '<tr><th>'+e(x.name)+'</th><td>'+e(x.implementation)+'</td><td>'+e(x.automated)+'</td><td>'+e((x.ai_assisted||'').split(':')[0])+'</td><td>'+e(x.linguistic)+'</td><td>English until approved'+(x.notes&&x.notes.length?'<details><summary>Reviewer notes</summary>'+x.notes.map(function(n){return '<div class="note">'+e(n)+'</div>'}).join('')+'</details>':'')+'</td></tr>'}).join('')+'</tbody></table><table style="margin-top:12px"><thead><tr><th>Check group</th><th>Passed</th></tr></thead><tbody>';
 Object.keys(C.groups).forEach(function(g){var x=C.groups[g];h+='<tr><th>'+e(g)+'</th><td><span class="chip '+(x[0]===x[1]?'pass':'fail')+'">'+x[0]+' of '+x[1]+'</span></td></tr>'});
 h+='</tbody></table><details style="margin-top:10px"><summary><b>Language selection and language change tests</b></summary><table><thead><tr><th>Case</th><th>Result</th><th>Outcome</th></tr></thead><tbody>'+C.cases.map(function(x){return '<tr><td>'+e(x.name)+'</td><td><span class="chip '+(x.ok?'pass':'fail')+'">'+(x.ok?'Pass':'Fail')+'</span></td><td>'+e(x.note)+'</td></tr>'}).join('')+'</tbody></table></details>';document.getElementById('lval').innerHTML=h}
document.getElementById('lsel').addEventListener('click',function(ev){var b=ev.target.closest('button');if(b){L=b.getAttribute('data-l');lang();show(cur)}});
document.getElementById('sel').innerHTML=S.map(function(s,i){return '<button type="button" aria-pressed="false" data-i="'+i+'">'+e(s.id+' '+s.title)+'</button>'}).join('');
document.getElementById('sel').addEventListener('click',function(ev){var b=ev.target.closest('button');if(b)show(+b.getAttribute('data-i'))});
val();lang();lval();var h=(location.hash||'').slice(1),k=S.findIndex(function(s){return s.id===h});show(k<0?0:k)})();</script></body></html>"""

def write_board(data, css):
    global PAGE
    if "/*PREPILOT*/" in PAGE:
        d = os.path.dirname(os.path.abspath(__file__))
        PAGE = PAGE.replace("/*PREPILOT*/", open(os.path.join(d, "prepilot_board.js")).read().replace("%", "%%"))
        PAGE = PAGE.replace("</body>", "<script>" + open(os.path.join(d, "prepilot_board_post.js")).read().replace("%", "%%") + "</script></body>", 1)
        PAGE = PAGE.replace("</style>", ".jb .ppd{position:fixed;top:0;right:0;bottom:0;width:min(520px,92vw);overflow:auto;background:var(--bg,#fff);border-left:1px solid var(--border,#ddd);padding:16px;box-shadow:-4px 0 16px rgba(0,0,0,.12);z-index:50}.ppd[hidden]{display:none}</style>", 1)
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    page = PAGE % {"css": css, "data": payload}
    sx = os.path.join(OUT, "strategy_board.json"); d = os.path.dirname(os.path.abspath(__file__))
    if os.path.exists(sx):   # Adoption and Operating strategy engine section (shadow): reuses this board, no second dashboard
        page = page.replace("</style></head>", open(os.path.join(d, "strategy_board.css")).read() + "</style></head>", 1)
        page = page.replace('<div class="sel" id="sel"', '<div class="card sx" id="sx" hidden></div><aside class="sxd" id="sxd" hidden aria-label="Account details"></aside><script id="sxdata" type="application/json">' + open(sx).read().replace("</", "<\\/") + '</script><div class="sel" id="sel"', 1)
        page = page.replace("</body>", "<script>" + open(os.path.join(d, "strategy_board.js")).read() + "</script></body>", 1)
    open(os.path.join(OUT, "journey_board.html"), "w").write(page)

if __name__ == "__main__":
    data, css = build()
    rc = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_journey_board.py")], cwd=os.path.dirname(R)).returncode
    data = json.load(open(os.path.join(OUT, "journey_board_data.json")))   # now holds the validation block
    import check_localization as cl
    res = cl.run(data); json.dump(res, open(os.path.join(OUT, "localization_check.json"), "w"), ensure_ascii=False, indent=1)
    data["localization"]["check"] = {"note": res["note"], "summary": res["summary"], "groups": {g: [sum(x["ok"] for x in v), len(v)] for g, v in res["groups"].items()},
        "cases": [{"name": x["name"], "ok": x["ok"], "note": x["note"]} for g in ("Language selection", "Language change") for x in res["groups"][g]]}
    json.dump(data, open(os.path.join(OUT, "journey_board_data.json"), "w"), indent=1, ensure_ascii=False)
    if res["summary"]["failed"]: rc = rc or 1
    write_board(data, css)
    print("journey board: %s" % os.path.join(OUT, "journey_board.html")); sys.exit(rc)
