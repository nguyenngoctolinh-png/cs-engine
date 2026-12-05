#!/usr/bin/env python3
"""Business validation page for Customer Strategy Library v2. SHADOW ONLY.
Integrates into the existing review page: reads the page that strategy_review_v3.py wrote, adds the v2 tabs in front of the v3 tabs and keeps every earlier tab, the 10-row pager and the right-side drawer.
Writes out/latest/strategy_review.html (same file), out/latest/strategy_review_v4.json and docs/strategy_v2_review.md (aggregates only). No addresses, no email bodies."""
import json, os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strategy_v2 as D
ROOT = D.ROOT; LAT = os.path.join(ROOT, "out", "latest")
J = lambda n: json.load(open(os.path.join(LAT, n)))
PF = J("strategy_v2_portfolio.json"); RP = J("strategy_v2_reports.json"); JR = J("strategy_v2_journeys.json"); SC = J("strategy_v2_scenarios.json"); VAL = J("strategy_v2_validation.json")
LIB = json.load(open(os.path.join(ROOT, "programs", "strategy_library_v2.json")))
ADDR = re.compile(r"[\w.+-]+@[\w-]+\.(com|org|net|io|mx|fr)")


def slim(r):
    return {k: r[k] for k in ("account_id", "name", "program", "lifecycle_stage", "health", "recovery_signal", "participation", "decision", "decision_reason", "objective", "selected", "participation_selected", "backlog", "guards_applied", "release_eligibility", "limits", "v3", "changed", "change_reason", "evidence_summary", "populations")} | {"candidates": [{"variant": c["variant"], "status": c["status"], "entry_step": c.get("entry_step"), "reasons": c["reasons"][:2], "open_verifications": c.get("open_verifications")} for c in r["candidates"]]}


def data():
    lib = [{"id": v["id"], "name": v["name"], "strategy": v["strategy"], "scope": v["scope"], "customer_objective": v["customer_objective"], "entry_evidence": v["entry_evidence"], "selection_evidence": v["selection_evidence"], "target_participants": v["target_participants"], "intervention_owner": v["intervention_owner"],
            "steps": [{k: s[k] for k in ("id", "objective", "primary", "supporting", "relation_to_previous", "role", "condition", "completion", "skip_if")} for s in v["steps"]], "technical_prerequisites": v["technical_prerequisites"], "expected_behavior": v["expected_behavior"], "completion_evidence": v["completion_evidence"],
            "skip_conditions": v["skip_conditions"], "hold_conditions": v["hold_conditions"], "reassessment_conditions": v["reassessment_conditions"], "exit_conditions": v["exit_conditions"], "intended_customer_outcome": v["intended_customer_outcome"]} for v in LIB["variants"].values()]
    d4 = {"library": {"meta": LIB["_meta"], "variants": lib}, "register": VAL["register"], "register_findings": VAL["findings"], "register_summary": VAL["summary"], "matrix": RP["matrix"], "matrix_summary": RP["matrix_summary"], "blockers": RP["blockers"], "comparison": RP["comparison"],
          "portfolio": [slim(r) for r in PF["rows"]], "portfolio_summary": PF["summary"], "journeys": JR["journeys"], "deepen": JR["deepen"], "scenarios": SC["results"], "scenario_summary": SC["summary"]}
    return d4


JS4 = r"""
var V4=DATA4,T4=[['s4','Library v2 summary'],['rm4','Reconciliation (29)'],['lb4','Library variants (18)'],['rg4','Relationship register (69)'],['pf4','Portfolio (179)'],['cp4','v3 to v2 changes'],['dr4','Decision records (10)'],['dp4','Deepen case'],['ac4','Acceptance (38)'],['bk4','Blockers (23)']];
var PF4={};V4.portfolio.forEach(function(x){PF4[x.account_id]=x});var CH4=V4.comparison.rows.filter(function(x){return x.v3!==x.v2});
function sm(o){return Object.keys(o).map(function(k){return k+' '+o[k]}).join(', ')}
function rowsV4(t){
 if(t==='s4'){var s=V4.portfolio_summary,sc=V4.scenario_summary,m=V4.matrix_summary;return {h:['Item','Result','Status'],r:[
  ['Populations','78 participation inside 99 Adopting; 80 Operating; 179 in total','Reconciled'],
  ['Decisions (179)',sm(s.decisions.all),'Shadow'],['Objectives',sm(s.objectives.adopting_99)+'; Operating '+sm(s.objectives.operating_80),'Shadow'],
  ['Recovery signals kept',s.recovery_signals_preserved+' of '+s.recovery_signals_total,'Pass'],['Changed from v3',s.changed_from_v3+' of 179, each with a reason','Review'],
  ['Selected variants',sm(s.selected_variants)+'; conditional Develop '+s.conditional_develop,'Shadow'],['Send eligible',s.release_eligible+' of 179','No authorization'],
  ['Acceptance',sc.Pass+' Pass, '+sc.Fail+' Fail, '+sc['Not Validated']+' Not Validated ('+sc.acceptance+' acceptance, '+sc.extra+' extra)','Synthetic'],
  ['Reconciliation matrix',sm(m),'Review'],['Library','18 variants, 69 steps, version '+V4.library.meta.version,'Versioned'],
  ['Spec cases','8 of 10 decisions match the spec; LimoLink and Safe-Guard differ and are flagged, not forced','Business decision'],
  ['Deepen',V4.deepen.status+': '+V4.deepen.established_and_stable+' stable accounts with established review, none with a complementary need','Insufficient evidence'],
  ['Next step','Business review by Linh and ChatGPT. No email design, no production authorization.','Stop']].map(function(r,i){return {id:'s4:'+i,c:r}})}}
 if(t==='rm4')return {h:['ID','Requirement','Status','Gap or conflict'],r:V4.matrix.map(function(r){return {id:'rm4:'+r.id,c:[r.id,r.requirement.slice(0,90),r.status,r.gap_or_conflict.slice(0,90)]}})};
 if(t==='lb4')return {h:['Variant','Name','Scope','Steps','Customer objective'],r:V4.library.variants.map(function(v){return {id:'lb4:'+v.id,c:[v.id,v.name,v.scope.join(', '),v.steps.length,v.customer_objective.slice(0,90)]}})};
 if(t==='rg4')return {h:['Variant step','Objective','Relation','Catalog status','Verified prerequisite'],r:V4.register.map(function(r,i){return {id:'rg4:'+i,c:[r.variant+' '+r.step,r.objective.slice(0,70),r.relationship||'first',r.status.slice(0,50),r.verified_technical_prerequisites.length?'yes':'no']}})};
 if(t==='pf4')return {h:['Account','Stage','Program','Decision','Objective','Selected','v3 decision'],r:V4.portfolio.map(function(r){return {id:'pf4:'+r.account_id,c:[r.name,r.lifecycle_stage,r.program,r.decision,r.objective,r.selected?r.selected.variant+' '+r.selected.entry_step+(r.selected.conditional?' (conditional)':''):(r.participation_selected?r.participation_selected.code:'none'),(r.v3&&r.v3.decision)||'']}})};
 if(t==='cp4')return {h:['Account','Stage','v3 decision','v2 decision','Objective','Reason'],r:CH4.map(function(r){return {id:'pf4:'+r.account_id,c:[r.account,r.stage,r.v3,r.v2,r.objective,r.reason.slice(0,90)]}})};
 if(t==='dr4')return {h:['Account','Spec proposal','Engine decision','Objective','Match','Strategy steps'],r:V4.journeys.map(function(j){return {id:'dr4:'+j.account_id,c:[j.account,j.spec_proposal,j.engine.decision,j.engine.objective,j.agrees_with_spec_decision?'yes':'differs',j.strategy_steps]}})};
 if(t==='dp4')return {h:['Account','Decision','Review users 4w','Trend users 12w','Started in True Platform 12w','Scheduled runs 12w'],r:V4.deepen.nearest.map(function(n){return {id:'dp4:'+n.account_id,c:[n.account,n.decision,n.review_users_4w,n.trend_users_12w,n.started_in_true_platform_12w,n.scheduled_runs_12w]}})};
 if(t==='ac4')return {h:['ID','Scenario','Result','Kind','Origin'],r:V4.scenarios.map(function(r){return {id:'ac4:'+r.id,c:[r.id,r.title.slice(0,90),r.result,r.kind,r.origin]}})};
 if(t==='bk4')return {h:['ID','Blocker','Owner','Type','Affected'],r:V4.blockers.map(function(r){return {id:'bk4:'+r.id,c:[r.id,r.blocker.slice(0,80),r.owner,r.type,r.affected.slice(0,70)]}})};
 return null}
function stepHtml(s,i){if(s.kind==='verification')return '<div class="step"><h3>Step '+(i+1)+': verify first</h3>'+kv({objective:s.objective,evidence_needed:s.evidence_needed,authorized_source:s.authorized_source,blocks:s.blocks,customer_facing:s.customer_facing})+'</div>';
 if(s.kind==='participation')return '<div class="step"><h3>Step '+(i+1)+': participation '+e(s.code)+'</h3>'+kv(s)+'</div>';
 return '<div class="step"><h3>Step '+(i+1)+': '+e(s.variant)+' '+e(s.step)+'</h3>'+kv(s)+'</div>'}
function pathHtml(c){if(!c||!c.happy)return '<p>'+e((c&&c.note)||'No communication path.')+'</p>';return ['happy','unhappy','mixed'].map(function(k){return '<h4>'+k+' path</h4><table><thead><tr><th>Point</th><th>Strategy step</th><th>Action</th><th>Communication</th><th>Email number if sent</th></tr></thead><tbody>'+c[k].map(function(p){return '<tr><td>'+p.decision_point+'</td><td>'+e(p.strategy_position)+'</td><td>'+e(p.action)+'</td><td>'+e(p.communication||'none')+'</td><td>'+e(p.email_number_if_sent||'')+'</td></tr>'}).join('')+'</tbody></table>'}).join('')+'<p>'+e(c.note)+'</p>'}
function open4(id){var t=id.split(':'),k=t[0],v=t.slice(1).join(':'),h='',f=function(L,key,val){return L.filter(function(x){return x[key]===val})[0]};
 if(k==='s4'){h='<h2>Summary</h2>'+kv({populations:V4.portfolio_summary.populations,decisions_by_population:V4.portfolio_summary.decisions,transitions_v3_to_v2:V4.portfolio_summary.transitions,guards_applied:V4.portfolio_summary.guards_applied,opportunity_not_selected:V4.portfolio_summary.opportunity_types_not_selected})}
 else if(k==='rm4'){h='<h2>'+e(v)+'</h2>'+kv(f(V4.matrix,'id',v))}
 else if(k==='lb4'){h='<h2>'+e(v)+'</h2>'+kv(f(V4.library.variants,'id',v))}
 else if(k==='rg4'){h='<h2>Step relationship</h2>'+kv(V4.register[+v])+'<h3>Rule</h3><p>Each arrow is logical progression. Only a verified catalog prerequisite is shown as PRE.</p>'}
 else if(k==='pf4'){var r=PF4[v];h='<h2>'+e(r.name)+'</h2>'+kv({stage:r.lifecycle_stage,program:r.program,decision:r.decision,reason:r.decision_reason,objective:r.objective,health:r.health,recovery_signal:r.recovery_signal,selected:r.selected,participation:r.participation_selected,v3:r.v3,changed:r.changed,change_reason:r.change_reason,release_eligibility:r.release_eligibility,limits:r.limits})+'<h3>Candidates</h3>'+kv(r.candidates.reduce(function(a,c){a[c.variant]=c.status+(c.entry_step?' at '+c.entry_step:'')+': '+c.reasons[0];return a},{}))+'<h3>Single-signal guards applied</h3>'+kv(r.guards_applied.reduce(function(a,g){a[g.variant]=g.pattern;return a},{}))+'<h3>Backlog</h3>'+kv(r.backlog.reduce(function(a,b){a[b.variant]=b.status+': '+b.why;return a},{}))+'<h3>Evidence summary</h3>'+kv(r.evidence_summary)}
 else if(k==='dr4'){var j=f(V4.journeys,'account_id',v);h='<h2>'+e(j.account)+'</h2>'+kv({spec_proposal:j.spec_proposal,engine:j.engine,agrees_with_spec_decision:j.agrees_with_spec_decision,customer_objective:j.customer_objective,selected_strategy:j.selected_strategy,participation_selected:j.participation_selected,alternatives:j.alternatives,recovery_signal:j.recovery_signal,target_participants:j.target_participants,intervention_owner:j.intervention_owner,guards_applied:j.guards_applied.map(function(g){return g.pattern}),release_eligibility:j.release_eligibility,email_rendered:j.email_rendered})+'<h3>Observed workflow</h3>'+kv(j.observed_workflow)+'<h3>Feature sequence ('+j.sequence.length+' strategy steps)</h3>'+(j.sequence.length?j.sequence.map(stepHtml).join(''):'<p>No proactive sequence: Monitor.</p>')+'<h3>Communication</h3><p>'+e(j.communication_precondition||'')+'</p>'+pathHtml(j.communication)+'<h3>Limits</h3><p>'+e(j.communication_limits)+'</p><p>'+e(j.counters_note)+'</p><h3>Measurement plan</h3>'+j.measurement.map(function(m){return '<p><b>'+e(m.level)+' '+e(m.name)+'</b>: '+e(m.measure)+' ('+e(m.source)+')</p>'}).join('')}
 else if(k==='dp4'){h='<h2>Deepen: '+e(V4.deepen.status)+'</h2>'+kv({reason:V4.deepen.reason,evidence_needed:V4.deepen.evidence_needed,owner:V4.deepen.owner,established_and_stable:V4.deepen.established_and_stable})+'<h3>Near-miss account</h3>'+kv(f(V4.deepen.nearest,'account_id',v))}
 else if(k==='ac4'){h='<h2>'+e(v)+'</h2>'+kv(f(V4.scenarios,'id',v))}
 else if(k==='bk4'){h='<h2>'+e(v)+'</h2>'+kv(f(V4.blockers,'id',v))}
 var dr=document.getElementById('drawer');dr.innerHTML='<button class="x" id="cl">Close</button>'+h;dr.classList.add('open')}
(function(){var pr=rowsFor,po=open_;TABS=T4.concat(TABS);TAB='s4';
 rowsFor=function(t){return rowsV4(t)||pr(t)};
 open_=function(id){if(/^(s4|rm4|lb4|rg4|pf4|dr4|dp4|ac4|bk4):/.test(id))return open4(id);return po(id)};
 draw()})();
"""


def build():
    d4 = data()
    s = json.dumps(d4)
    assert not ADDR.search(s.replace("onboarding@katalon.com", "")), "address in v4 data"
    p = os.path.join(LAT, "strategy_review.html"); h = open(p).read()
    h = re.sub(r"<script>var DATA4=.*?</script>", "", h, flags=re.S)
    inj = "<script>var DATA4=" + s.replace("</", "<\\/") + ";" + JS4 + "</script>"
    h = h.replace("<title>Customer strategy review v3 (shadow)</title>", "<title>Customer strategy review v2 library (shadow)</title>").replace("</body></html>", inj + "</body></html>")
    h = re.sub(r"<h1>.*?</h1>", "<h1>Customer strategy library v2 &middot; business validation &middot; shadow &middot; 5 Dec 2026</h1>", h, count=1)
    assert not ADDR.search(h.replace("onboarding@katalon.com", "")), "address in html"
    open(p, "w").write(h)
    json.dump({"_meta": {"title": "Strategy v2 review data (SHADOW)", "date": "2026-12-05"}, "tabs": ["s4", "rm4", "lb4", "rg4", "pf4", "cp4", "dr4", "dp4", "ac4", "bk4"], "rows": {"matrix": len(d4["matrix"]), "variants": len(d4["library"]["variants"]), "register": len(d4["register"]), "portfolio": len(d4["portfolio"]), "journeys": len(d4["journeys"]), "scenarios": len(d4["scenarios"]), "blockers": len(d4["blockers"])}}, open(os.path.join(LAT, "strategy_review_v4.json"), "w"), indent=1)
    doc(d4)
    print("v4 page written", len(h))


def doc(d4):
    ps = d4["portfolio_summary"]; ss = d4["scenario_summary"]; m = d4["matrix_summary"]; dp = d4["deepen"]
    L = ["# Customer Strategy Library v2: business validation (shadow)", "", "Date 2026-12-05. Aggregates only: no emails, no user ids, no customer text. Nothing sent. No production authorization.", "",
         "## Populations", "", "- 78 participation accounts sit inside 99 Adopting EV07 accounts (21 Adopting only); 80 Operating accounts are separate; 179 in total.", "",
         "## Decisions (179)", "", "- All: %s." % json.dumps(ps["decisions"]["all"]), "- Participation 78: %s. Adopting 99: %s. Operating 80: %s." % (json.dumps(ps["decisions"]["participation_78"]), json.dumps(ps["decisions"]["adopting_99"]), json.dumps(ps["decisions"]["operating_80"])),
         "- Objectives: Adopting %s; Operating %s." % (json.dumps(ps["objectives"]["adopting_99"]), json.dumps(ps["objectives"]["operating_80"])), "- Recovery signals preserved: %s of %s. Changed from v3: %s. Send eligible: %s." % (ps["recovery_signals_preserved"], ps["recovery_signals_total"], ps["changed_from_v3"], ps["release_eligible"]), "",
         "## Reconciliation matrix", "", "- %s." % json.dumps(m), "", "## Representative cases", ""] + ["- %s: spec %s; engine %s / %s; %s." % (j["account"], j["spec_proposal"], j["engine"]["decision"], j["engine"]["objective"], "matches" if j["agrees_with_spec_decision"] else "differs, flagged for business decision") for j in d4["journeys"]] + [
         "- Deepen: %s. %s" % (dp["status"], dp["reason"]), "", "## Acceptance (synthetic)", "", "- %s Pass, %s Fail, %s Not Validated (%s acceptance, %s extra)." % (ss["Pass"], ss["Fail"], ss["Not Validated"], ss["acceptance"], ss["extra"]), "", "## Blockers", ""] + ["- %s %s (owner: %s)" % (b["id"], b["blocker"], b["owner"]) for b in d4["blockers"]]
    s = "\n".join(L) + "\n"
    assert not ADDR.search(s.replace("onboarding@katalon.com", ""))
    open(os.path.join(ROOT, "docs", "strategy_v2_review.md"), "w").write(s)


if __name__ == "__main__":
    build()
