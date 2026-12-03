#!/usr/bin/env python3
"""Content-field validation for the onboarding email (Linh, 3 Dec 2026, Phase 2).
Checks the model fields value, prereq, prereq_steps, outcome, done_when (step) and value (milestone), the route that carries them (model_route.py) and the rendered email (board_template.html, headless Chrome).
  A. Model: all four step fields present together, 20 words or fewer each, no internal telemetry words, valid prereq_steps, value does not restate the step title, done_when consistent with done_text, AI wording only where the step has a with-AI option.
  B. Router tests on real accounts with a doctored copy of the model: reason when several steps are open, outcome when one is open, prerequisite only when a prerequisite step is not done and not already listed, nothing for omitted (Unknown) steps.
  C. Rendered emails: every account with a ready route; the page text for these fields equals what the route carries (propagation), and nothing renders for done or omitted steps.
Prints how many fields and content elements were checked. Writes out/latest/email_content_check.json. Exit 0 all pass, 1 any failure, 2 Chrome not found.
Run from the repo root: python3 onboarding/scripts/check_email_content.py [board.html] [--no-render] [--require-all]"""
import copy, html as H, json, os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_route as mr
R = mr.R
J = lambda *p: json.load(open(os.path.join(R, *p)))
model = mr.load_model(); fails = []; counts = dict(step_fields=0, milestone_values=0, words_checked=0, prereq_steps=0, router_cases=0, rendered_emails=0, rendered_elements=0, hooks_shown=0, max_words=0, steps_total=0, steps_enriched=0)
NEW = ('value', 'prereq', 'outcome', 'done_when')
REQ = ('value', 'outcome', 'done_when')   # prereq is optional: only steps with a real prerequisite step carry one
INTERNAL = re.compile(r'\b(WATU|telemetry|page view|page load|counted|evidence|stage_scan|step_check|fct_|dim_|Genie|Databricks|PostHog|warehouse)\b', re.I)
def need(c, why):
    if not c: fails.append(why)
def words(t): return len(str(t).split())
def tokens(t): return set(re.findall(r'[a-z]+', str(t).lower())) - {'the', 'a', 'an', 'to', 'in', 'of', 'and', 'your', 'you', 'is', 'it', 'on', 'for', 'with', 'that', 'are', 'or', 'as'}
def jac(a, b):
    x, y = tokens(a), tokens(b)
    return len(x & y) / max(1, len(x | y))
# ---------- A. model
for pg in ('true_automation', 'true_manual'):
    steps = model[pg]
    for k, s in steps.items():
        if s.get('plan_only') or s.get('setup'): continue
        if s.get('content_pending'): counts['pending'] = counts.get('pending', 0) + 1; continue
        counts['steps_total'] += 1
        have = [f for f in NEW if s.get(f)]
        w = '%s.%s' % (pg, k)
        if have: counts['steps_enriched'] += 1
        if have and not all(s.get(f) for f in REQ): fails.append('%s: has %s but not all of %s' % (w, '/'.join(have), '/'.join(REQ)))
        if '--require-all' in sys.argv and not have and not s.get('content_pending'): fails.append('%s: no content fields (--require-all)' % w)
        for f in NEW:
            if s.get(f):
                counts['step_fields'] += 1; counts['words_checked'] += words(s[f])
                need(words(s[f]) <= 20, '%s.%s is over 20 words' % (w, f))
                need(not INTERNAL.search(s[f]), '%s.%s uses an internal or telemetry word: %r' % (w, f, INTERNAL.search(s[f]).group(0) if INTERNAL.search(s[f]) else ''))
                need(len(re.findall(r'[.!?](\s|$)', s[f])) <= 1, '%s.%s is more than one sentence' % (w, f))
        for r_ in s.get('prereq_steps') or []:
            counts['prereq_steps'] += 1
            need(r_ in steps and r_ != k, '%s: prereq_steps %s is not another step of %s' % (w, r_, pg))
            if r_ in steps: need(steps[r_]['milestone'] <= s['milestone'], '%s: prereq step %s belongs to a later milestone' % (w, r_))
        if s.get('prereq'): need(bool(s.get('prereq_steps')), '%s: a prereq text needs prereq_steps (when it applies)' % w)
        if have:
            need(jac(s.get('value', ''), s['do']) < 0.6 and jac(s.get('value', ''), s['first']) < 0.6, '%s: value restates the step title (%s)' % (w, s.get('value')))
            need(jac(s.get('value', ''), s.get('outcome', '')) < 0.6, '%s: value and outcome repeat each other' % w)
            mv = ((model.get('milestones') or {}).get(pg) or {}).get(str(s['milestone'])) or {}
            for f_ in ('value', 'outcome'):
                if s.get(f_) and isinstance(mv, dict):
                    for g_ in ('value', 'reached_text'):
                        need(jac(s[f_], mv.get(g_, '')) < 0.45, '%s: %s repeats the milestone %s (%r)' % (w, f_, g_, s[f_]))   # no redundancy between milestone value, completion statement and step content (Linh, 3 Dec 2026)
                    need(jac(s[f_], s['clause']) < 0.6, '%s: %s restates the step clause (%r)' % (w, f_, s[f_]))
            need(jac(s.get('outcome', ''), s['done_text']) < 0.8, '%s: outcome repeats done_text' % w)
            need(jac(s.get('done_when', ''), s['done_text']) >= 0.3, '%s: done_when is not consistent with done_text (%r vs %r)' % (w, s.get('done_when'), s['done_text']))
            ai_in = bool(re.search(r'\bAI\b', ' '.join(str(s.get(f, '')) for f in NEW)))
            need((not ai_in) or bool(s.get('with_ai')), '%s: mentions AI but the step has no with-AI option' % w)
            need(not (s.get('link_pending') and re.search(r'https?://', ' '.join(str(s.get(f, '')) for f in NEW))), '%s: a link typed in a content field' % w)
for pg, d in (model.get('milestones') or {}).items():
    for n, x in (d.items() if isinstance(d, dict) else []):
        if isinstance(x, dict) and x.get('value'):
            counts['milestone_values'] += 1; counts['words_checked'] += words(x['value'])
            need(words(x['value']) <= 20, 'milestones.%s.%s value is over 20 words' % (pg, n))
            need(not INTERNAL.search(x['value']), 'milestones.%s.%s value uses an internal word' % (pg, n))
            need(jac(x['value'], x.get('reached_text', '')) < 0.8, 'milestones.%s.%s value repeats reached_text' % (pg, n))
E = model['email']
for f in ('outcome_label', 'prereq_label', 'intro'): need(bool(E.get(f)), 'email.%s missing' % f)
for ln in ([] if not E.get('intro') else [E['intro']] if isinstance(E['intro'], str) else E['intro']): need(words(ln) <= 20, 'email.intro sentence is over 20 words: %r' % ln[:40])
# ---------- B. router tests on real accounts
ss, sc, acc, board = J('out', 'latest', 'stage_scan.json'), J('out', 'latest', 'step_check.json'), J('data', 'accounts.json'), J('data', 'board_data.json')
B = {a['id']: a for a in board['cohort']}
def route(md, i):
    b = B.get(i) or {}; return mr.route(md, acc[i]['program'], ss.get(i), sc.get(i), {'ks': b.get('ks'), 'tup': b.get('tup'), 'rw': b.get('rw'), 'id': i})
multi = single = None; manual = None
for i, b in B.items():
    if b['stg'] == 'ADOPTING' or b.get('hd') or i not in acc or acc[i].get('program') != 'true_automation': continue
    rt = route(model, i)
    if not rt or rt['fx'] or rt['t'] != 3: continue
    op = [x for x in rt['cur'] if not x['done']]
    if len(op) > 1 and not multi: multi = (i, rt)
    if len(op) == 1 and not single: single = (i, rt)
    if multi and single: break
need(bool(multi and single), 'router tests need one True Automation account with several open milestone 3 steps and one with a single open step')
if multi and single:
    i, rt = multi; op = [x for x in rt['cur'] if not x['done']]; counts['router_cases'] += 1
    need(all(x.get('val') for x in op if model['true_automation'][x['s']].get('value')) and not any(x.get('out') for x in op), 'several open steps: each step with a value carries it and none carries an outcome (%s)' % i)
    for x in rt['cur']:
        if x['done']: need(not any(k in x for k in ('val', 'out', 'pre')), 'a done step carries a content field (%s %s)' % (i, x['s']))
    i, rt = single; op = [x for x in rt['cur'] if not x['done']]; counts['router_cases'] += 1
    need(op[0].get('out') == model['true_automation'][op[0]['s']].get('outcome') and 'val' not in op[0], 'one open step: outcome only, no step reason (%s)' % i)
    # prerequisite: appears only when its prerequisite step is not done and not already listed
    md = copy.deepcopy(model); st_ = mr.statuses(md, 'true_automation', sc[single[0]], {'ks': B[single[0]].get('ks'), 'tup': B[single[0]].get('tup'), 'rw': B[single[0]].get('rw'), 'id': single[0]})
    h = op[0]['s']; shown = {x['s'] for x in single[1]['setup'] + single[1]['cur']}
    miss_hidden = [s for s, v in st_.items() if v != 'd' and s not in shown and s in md['true_automation'] and not md['true_automation'][s].get('plan_only')]
    done_ = [s for s, v in st_.items() if v == 'd' and s in md['true_automation'] and s != h]
    for label, ps, want in (('missing step not listed', miss_hidden[:1], True), ('done step', done_[:1], False), ('step already listed', [x['s'] for x in single[1]['cur'] if x['s'] != h][:1], False)):
        if not ps: continue
        md2 = copy.deepcopy(md); md2['true_automation'][h]['prereq'] = 'Test prerequisite text.'; md2['true_automation'][h]['prereq_steps'] = ps
        r2 = route(md2, single[0]); counts['router_cases'] += 1
        got = [x for x in r2['cur'] if x['s'] == h][0].get('pre')
        need((got == 'Test prerequisite text.') == want, 'prerequisite %s (%s): shown=%s expected=%s' % (label, ps, bool(got), want))
    # a step with no content fields carries none
    md3 = copy.deepcopy(model)
    for f in NEW: md3['true_automation'][h].pop(f, None)
    r3 = route(md3, single[0]); counts['router_cases'] += 1
    need(not any(k in [x for x in r3['cur'] if x['s'] == h][0] for k in ('val', 'out', 'pre')), 'a step without content fields still carries one')
    # an omitted (Unknown) step never shows its fields
    for pg_, i_ in (('true_automation', None),):
        pass
    for i2, b2 in B.items():
        if b2['stg'] == 'ADOPTING' or i2 not in acc or acc[i2].get('program') not in ('true_automation', 'true_manual'): continue
        r4 = route(model, i2)
        if r4 and not r4['fx'] and r4['omit']:
            counts['router_cases'] += 1
            need(not any(x['s'] in r4['omit'] for x in r4['cur'] if not r4['empty']), 'an omitted step appears in the route (%s)' % i2); break
# ---------- C. rendered emails
render = '--no-render' not in sys.argv
page = next((a for a in sys.argv[1:] if not a.startswith('--')), os.path.join(R, 'out', 'latest', 'board_standalone.html'))
ids = [i for i, b in B.items() if b['stg'] != 'ADOPTING' and not b.get('hd') and i in acc and acc[i].get('program') in ('true_automation', 'true_manual')]
rendered = {}
if render:
    CH = os.environ.get('CHROME') or '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
    if not os.path.exists(CH):
        print('check_email_content: Chrome not found (set CHROME)'); sys.exit(2)
    P = "window.addEventListener('load',function(){setTimeout(function(){var o={};%s.forEach(function(id){try{window.EMOPEN(id,null);var b=document.getElementById('emb');o[id]={mv:[].map.call(b.querySelectorAll('.emmv'),function(x){return x.innerText}),w:[].map.call(b.querySelectorAll('.emw'),function(x){return x.innerText}),intro:(b.querySelector('.emp')||{}).innerText||'',links:[].map.call(b.querySelectorAll('a[href]'),function(x){return x.href}),ai:b.innerText.indexOf('Available when AI is turned on')>=0,hook:!!b.querySelector('.emhk'),words:b.querySelector('.eml').innerText.split('Evidence and checks')[0].split('Subject').slice(1).join(' ').trim().split(/\\s+/).length}}catch(e){o[id]={err:String(e)}}});var p=document.createElement('pre');p.id='__R';p.textContent=JSON.stringify(o);document.body.appendChild(p)},1500)});" % json.dumps(ids)
    t = tempfile.mkdtemp(); f = os.path.join(t, 'p.html'); open(f, 'w').write(open(page).read().replace('</body>', '<script>' + P + '</script></body>'))
    r = subprocess.run([CH, '--headless', '--disable-gpu', '--virtual-time-budget=60000', '--dump-dom', 'file://' + f], capture_output=True, text=True, timeout=300)
    m_ = re.search(r'<pre id="__R">(.*?)</pre>', r.stdout, re.S)
    if not m_: print('check_email_content: no probe output'); sys.exit(2)
    rendered = json.loads(H.unescape(m_.group(1)))
    norm = lambda s: re.sub(r'\s+', ' ', s).strip()
    intro_exp = norm(' '.join([E['intro']] if isinstance(E['intro'], str) else E['intro']))
    for i in ids:
        rt = route(model, i)
        v = rendered.get(i) or {}
        if not rt or rt['fx']: continue
        counts['rendered_emails'] += 1
        if v.get('err'): fails.append('%s: preview error %s' % (i, v['err'])); continue
        need(intro_exp in norm(v.get('intro', '')), '%s: the approved introduction is not in the rendered email' % i)
        exp = []
        for x in rt['cur']:
            if x['done']: continue
            if x.get('val'): exp.append(x['val'])
            if x.get('out'): exp.append(norm(E['outcome_label'] + ' ' + x['out']))
            if x.get('pre'): exp.append(norm(E['prereq_label'] + ' ' + x['pre']))
        for x in rt['setup']:
            need(not any(k in x for k in ('val', 'out', 'pre')), '%s: setup step %s carries a content field' % (i, x['s']))
        got = [norm(s) for s in v.get('w', [])]
        counts['rendered_elements'] += len(got); counts['hooks_shown'] += 1 if v.get('hook') else 0; counts['max_words'] = max(counts['max_words'], v.get('words') or 0)
        need(got == [norm(s) for s in exp], '%s: rendered step lines %r differ from the route %r' % (i, got, exp))
        mv = ((model['milestones'][rt['pk'].lower().replace(' ', '_')].get(str(rt['t'])) or {}).get('value') if rt['t'] <= 4 else None)
        need([norm(s) for s in v.get('mv', [])] == ([norm(mv)] if mv and rt['cur'] else []), '%s: rendered milestone value %r differs from the model %r' % (i, v.get('mv'), mv))
        counts['rendered_elements'] += len(v.get('mv', []))
        need(not any('{' in l for l in v.get('links', [])), '%s: an unresolved link placeholder' % i)
        if re.search(r'\bAI\b', ' '.join(got)): need(v.get('ai'), '%s: AI wording without the AI availability note' % i)
out = dict(counts=counts, failures=fails[:60], failed=len(fails))
json.dump(out, open(os.path.join(R, 'out', 'latest', 'email_content_check.json'), 'w'), indent=1)
print('email content check: %d step fields, %d milestone values, %d content words, %d prerequisite links, %d router cases, %d rendered emails, %d rendered content lines; steps with content %d of %d; hook shown in %d; longest email %d words; %d failures' % (counts['step_fields'], counts['milestone_values'], counts['words_checked'], counts['prereq_steps'], counts['router_cases'], counts['rendered_emails'], counts['rendered_elements'], counts['steps_enriched'], counts['steps_total'], counts['hooks_shown'], counts['max_words'], len(fails)))
for f in fails[:15]: print('  FAIL', f)
sys.exit(1 if fails else 0)
