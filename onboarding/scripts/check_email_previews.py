#!/usr/bin/env python3
"""Pre-preview check of the board email previews, rendered in headless Chrome (Linh, 3 Dec 2026).
Per Onboarding-list account with a route (True Automation, True Manual), compared with model_route.route computed from the sources
(stage_scan, step_check, accounts, programs/model.json):
  - fail closed: an account with a conflict shows 'needs fix (internal)' and no email; one without must show the email;
  - THIS WEEK in the bar equals the first unreached milestone of the proof; done count below THIS WEEK, equal to the 'N of 4' in the email;
  - the checklist in the email has every done and missing step of Set up and of the milestone, in model order;
  - the 'You reach milestone N when you:' sentence equals the one built from that checklist;
  - each missing step shows its Without AI video and every with-AI video of the model (and docs link when the model has one);
  - the route view is present; no internal label in customer text (no AI version, if owned, (owned), unknown, licence mismatch).
Exit 0 all consistent; 1 on any mismatch (build_board.py fails the build); 2 Chrome not found. Writes out/latest/email_preview_check.json.
Run from the repo root: python3 onboarding/scripts/check_email_previews.py [board.html]"""
import collections, json, os, re, subprocess, sys, tempfile, html as H
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_route as mr
R = mr.R
_args = [x for x in sys.argv[1:] if not x.startswith('--')]
page = _args[0] if _args else os.path.join(R, 'out', 'latest', 'board_standalone.html')
CHROME = os.environ.get('CHROME') or next((p for p in ('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium') if os.path.exists(p)), None)
if not CHROME:
    print('check_email_previews: Chrome not found (set CHROME)'); sys.exit(2)
J = lambda *p: json.load(open(os.path.join(R, *p)))
model, board, ss, sc, acc = mr.load_model(), J('data', 'board_data.json'), J('out', 'latest', 'stage_scan.json'), J('out', 'latest', 'step_check.json'), J('data', 'accounts.json')
B = {a['id']: a for a in board['cohort']}
ids = [a['id'] for a in board['cohort'] if a['stg'] != 'ADOPTING']
PROBE = """window.__IDS=%s;window.addEventListener('load',function(){setTimeout(function(){var out={};
window.__IDS.forEach(function(id){try{window.EMOPEN(id,null);var b=document.getElementById('emb');var now=b.querySelector('.emc.now b');var rt=b.querySelector('[data-route]');
out[id]={ids:[].map.call(b.querySelectorAll('a[href]'),function(x){return x.href}),now:now?now.innerText.replace('Milestone ',''):null,route:rt?rt.getAttribute('data-route'):null,txt:b.innerText,hold:b.innerText.indexOf('Email on hold')>=0,nf:b.innerText.toLowerCase().indexOf(%s)>=0,
bars:[].map.call(b.querySelectorAll('.emc span'),function(x){return x.innerText}),tiles:[].map.call(b.querySelectorAll('.emtl span'),function(x){return x.innerText}),hook:(function(){var e=b.querySelector('.emhk');return e?e.innerText:null})(),head:(b.innerText.match(/(\\d) of 4 milestones done/i)||[])[1]||null,sent:(function(){var e=b.querySelector('p.emr');return e?e.innerText:null})(),heading:!!b.querySelector('[data-route] ol.ems')}}catch(e){out[id]={err:String(e)}}});
var p=document.createElement('pre');p.id='__R';p.textContent=JSON.stringify(out);document.body.appendChild(p)},1500)});""" % (json.dumps(ids), json.dumps(model['email']['needs_fix'].lower()))
src = open(page).read()
_tpl = open(os.path.join(R, 'board', 'board_template.html')).read()
_typed = re.findall(r"Excludes \d+|\(\d+ of them|\b\d+ accounts that finished", _tpl)
if _typed: print('page health: typed count in board_template.html: %s' % _typed[:3]); sys.exit(1)
# page health (Linh, 3 Dec 2026): a JavaScript error or an empty tab means a blank board. Load #onboarding and #overview with an error listener at the top of the page.
HEALTH = "<script>window.__E=[];window.addEventListener('error',function(e){window.__E.push(String(e.message)+' @'+e.lineno)});window.addEventListener('load',function(){setTimeout(function(){var t=document.getElementById('tkt'),h=document.getElementById('obhero'),ts=document.getElementById('tksum');var p=document.createElement('pre');p.id='__H';p.textContent=JSON.stringify({errs:window.__E,tk:t?t.innerText.length:0,body:document.body.innerText.length,hero:h?{disp:getComputedStyle(h).display,len:h.innerText.length,done:h.getAttribute('data-done'),total:h.getAttribute('data-total'),left:(h.querySelector('.hk')||{innerText:''}).innerText,rows:[].map.call(h.querySelectorAll('.sgr'),function(r){var n=r.querySelector('.sgn'),v=r.querySelector('.sgv'),t='';if(v){var c=v.cloneNode(true),e=c.querySelector('em');if(e)e.remove();t=c.innerText}return [n?n.innerText:'',t]})}:null,trk:ts?{done:ts.getAttribute('data-done'),total:ts.getAttribute('data-total')}:null});document.body.appendChild(p)},1500)});</script>"
hb = tempfile.mkdtemp(prefix='emhealth_'); hp = os.path.join(hb, 'h.html')
open(hp, 'w').write(src.replace('<head>', '<head>' + HEALTH, 1) if '<head>' in src else HEALTH + src)
health_bad = []; WL = {}
for h in ('onboarding',):
    r0 = subprocess.run([CHROME, '--headless', '--disable-gpu', '--virtual-time-budget=30000', '--dump-dom', 'file://' + hp + '#' + h], capture_output=True, text=True, timeout=200)
    m0 = re.search(r'<pre id="__H">(.*?)</pre>', r0.stdout, re.S)
    hd = json.loads(H.unescape(m0.group(1))) if m0 else {'errs': ['no output'], 'tk': 0, 'body': 0}
    ho = hd.get('hero') or {}; tr = hd.get('trk') or {}
    if h == 'onboarding':   # the Onboarding group hero must show (Linh, 3 Dec 2026), be filled, and agree with the tracker header
        if not ho or ho.get('disp') == 'none': hd['errs'] = list(hd['errs']) + ['#obhero is hidden']
        elif ho.get('len', 0) < 100: hd['errs'] = list(hd['errs']) + ['#obhero is empty']
        else:   # every count in the hero equals a recount from board_data.json: no typed count can drift (Linh, 3 Dec 2026)
            D_ = [c for c in board['cohort'] if c['stg'] != 'ADOPTING']; isdone = lambda c: bool(c.get('m')) and all(x is True for x in c['m'])
            def sub_(c):   # the group rule of the hero: within 28 days = New Accounts; else Changed SKU, Recent Migration, License Reassignment, New License Assignment; otherwise Re-onboarding
                tg = c.get('tg') or [0, 0, 0, 0]
                return 'New Accounts' if (c.get('d') or 0) <= 28 else 'Changed SKU' if tg[2] else 'Recent Migration' if tg[3] else 'License Reassignment' if c.get('ra') else 'New License Assignment' if tg[0] else 'Re'
            grp = {'Onboarding (within 28 days)': [c for c in D_ if sub_(c) != 'Re'], 'Re-Onboarding (greater than 28 days)': [c for c in D_ if sub_(c) == 'Re']}
            for nm, key in (('New Accounts', 'New Accounts'), ('New License Assignment', 'New License Assignment'), ('Recent Migration (Gen 3)', 'Recent Migration'), ('Changed SKU', 'Changed SKU')): grp[nm] = [c for c in D_ if sub_(c) == key]
            for nm, tx in ho.get('rows') or []:
                mm_ = re.match(r'^\s*(\d+) of (\d+)\s*$', tx or '')
                if nm in grp and mm_ and (int(mm_.group(1)), int(mm_.group(2))) != (sum(1 for c in grp[nm] if isdone(c)), len(grp[nm])): hd['errs'] = list(hd['errs']) + ['hero row %s shows %s but the recount is %d of %d' % (nm, tx, sum(1 for c in grp[nm] if isdone(c)), len(grp[nm]))]
            ex_ = sum(1 for c in board['cohort'] if c['stg'] == 'ADOPTING' and isdone(c)); mx = re.search(r'Excludes (\d+) account', ho.get('left') or '')
            if (int(mx.group(1)) if mx else 0) != ex_: hd['errs'] = list(hd['errs']) + ['hero says it excludes %s Adopting accounts but the recount is %d' % (mx.group(1) if mx else 0, ex_)]
            if (ho.get('done'), ho.get('total')) != (str(sum(1 for c in D_ if isdone(c))), str(len(D_))): hd['errs'] = list(hd['errs']) + ['hero %s of %s differs from the recount %d of %d' % (ho.get('done'), ho.get('total'), sum(1 for c in D_ if isdone(c)), len(D_))]
        if not hd['errs'] and (ho.get('done'), ho.get('total')) != (tr.get('done'), tr.get('total')): hd['errs'] = list(hd['errs']) + ['hero %s of %s differs from tracker %s of %s' % (ho.get('done'), ho.get('total'), tr.get('done'), tr.get('total'))]
    if hd['errs'] or hd['tk'] < 200 or hd['body'] < 500: health_bad.append(dict(tab=h, **hd))
if '--health-only' in sys.argv:   # used by run_checks.py: promote fails when the page is blank or has a JavaScript error
    print('page health: %s' % ('FAILED ' + json.dumps(health_bad) if health_bad else 'ok (no JavaScript error, tracker has content)'))
    sys.exit(1 if health_bad else 0)
tmp = tempfile.mkdtemp(prefix='emcheck_'); probe = os.path.join(tmp, 'probe.html')
open(probe, 'w').write(src.replace('</body>', '<script>' + PROBE + '</script></body>'))
r = subprocess.run([CHROME, '--headless', '--disable-gpu', '--virtual-time-budget=60000', '--dump-dom', 'file://' + probe], capture_output=True, text=True, timeout=300)
m = re.search(r'<pre id="__R">(.*?)</pre>', r.stdout, re.S)
if not m:
    print('check_email_previews: no probe output'); sys.exit(2)
P = json.loads(H.unescape(m.group(1)))
VID = lambda hs: {x.group(1) for h in hs or [] for x in [re.search(r'(?:v=|youtu\.be/)([A-Za-z0-9_-]{11})', h)] if x}
BANNED = ('no AI version', 'if owned', '(owned)', 'unknown', 'licence mismatch', 'Studio licence')
bad, checked, fixed, held, ai_checked, ai_bad = [], 0, 0, 0, 0, 0
for i, v in P.items():
    a = acc.get(i, {}); prog = a.get('program')
    if prog not in ('true_automation', 'true_manual') or (B.get(i) or {}).get('hd'):
        held += 1 if (B.get(i) or {}).get('hd') else 0
        continue
    b = B.get(i) or {}
    rt = mr.route(model, prog, ss.get(i), sc.get(i), {'ks': b.get('ks'), 'tup': b.get('tup'), 'rw': b.get('rw'), 'id': i})
    if rt is None: continue
    why = []
    if v.get('err'): why.append('preview error ' + v['err'])
    elif rt['fx']:
        fixed += 1
        if not v.get('nf'): why.append('conflict %r but the preview does not say needs fix' % rt['fx'][0])
        if v.get('route'): why.append('conflict account still shows the email')
    else:
        checked += 1
        if v.get('nf') or not v.get('route'): why.append('no conflict but the preview shows needs fix or no route')
        else:
            dr = json.loads(v['route']); steps = model[mr.PROG[prog]]
            exp = [x['s'] for x in rt['setup'] + rt['cur']]
            if not v.get('heading'): why.append('route view missing')
            if dr['t'] != rt['t'] or (v.get('now') and int(v['now']) != rt['t']): why.append('bar THIS WEEK %s != proof %s' % (v.get('now'), rt['t']))
            if rt['t'] > 4 and v.get('now'): why.append('all reached but the bar shows THIS WEEK')
            if not dr['c'] < dr['t'] or v.get('head') is None or int(v['head']) != dr['c']: why.append('done count %s is not below THIS WEEK %s or differs from the email head %s' % (dr['c'], dr['t'], v.get('head')))
            names = [model['milestones'][mr.PROG[prog]][str(k)]['name'] for k in (1, 2, 3, 4)]
            if v.get('bars') != names: why.append('milestone names %s are not the model names of %s' % (v.get('bars'), prog))
            if prog == 'true_manual' and 'Katalon Studio' in (v.get('tiles') or []): why.append('Studio tile on a package without Studio')
            hk = v.get('hook') or ''
            if re.match(r'^\s*1\s+(licensed users|suite runs|runs)\b', hk) or re.match(r'^\s*0\b', hk): why.append('hook line reads %r' % hk)
            if dr['ids'] != exp: why.append('checklist %s != model order %s' % (dr['ids'], exp))
            if rt['t'] <= 4 and rt['cur'] and (dr['sentence'] != mr.sentence(model, rt['t'], [steps[s]['clause'] for s in [x['s'] for x in rt['cur']]], mr.PROG[prog]) or v.get('sent') != dr['sentence']): why.append('sentence not built from the checklist')
            got = VID(v.get('ids'))
            for x in rt['setup'] + rt['cur']:
                if x['done']: continue
                need = ([x['v']] if x.get('v') else []) + ([] if model['email'].get('ai_in_email') is False else [y['v'] for y in x.get('ai', [])])
                ai_checked += len(x.get('ai', []))
                miss = [n for n in need if n not in got]
                if miss: why.append('step %s: missing video(s) %s' % (x['s'], miss)); ai_bad += 1
                if x.get('d') and not any(x['d'] in (h or '') for h in (v.get('ids') or [])): why.append('step %s: docs link missing' % x['s'])
                if x.get('l') and x['l'] not in (v.get('ids') or []): why.append('step %s: page link missing' % x['s'])
        for w in BANNED:
            if w.lower() in (v.get('txt') or '').lower().split('evidence and checks')[0]: why.append('customer text contains "%s"' % w)
    if not rt['fx'] and v.get('route'):   # repetition guard and word limit (Linh, 3 Dec 2026)
        body = (v.get('txt') or '').split('Evidence and checks')[0].split('Subject', 1)[-1]
        words = len(body.split()); WL[i] = words; maxw = model['email'].get('max_words')
        if maxw and words > maxw: why.append('email has %d words, limit %d' % (words, maxw))
        ls = [re.sub(r'\W+', ' ', l).strip().lower() for l in body.splitlines() if len(l.split()) >= 4]
        d_ = [l for l, c in collections.Counter(ls).items() if c > 1]
        if d_: why.append('repeated line: %r' % d_[0])
        if model['email'].get('ai_in_email') is False and re.search(r'With AI|Available when AI|Katalon AI', body): why.append('AI-assisted guidance in a customer email')
        if body.count('Available when AI is turned on') > 1: why.append('the AI note appears more than once')
        if re.search(r'licensed', v.get('hook') or '', re.I): why.append('the hook repeats the licensed-users number of the sign-in tile')
        if re.search(r'YOUR ROUTE|^Milestone \d \u00b7 ', body, re.M): why.append('the Your route or Later block is back')
        pm = model['milestones'][mr.PROG[prog]][str(rt['t'])]['product'] if rt['t'] <= 4 else ''
        if pm and body.count(' · in ' + pm) > 0: why.append('product repeated on a step that has the milestone product')
    if why: bad.append(dict(id=i, program=prog, this_week=rt['t'], why=why))
if health_bad: bad.append(dict(id='PAGE', program='-', this_week='-', why=['page health: %s' % json.dumps(health_bad)]))
import statistics as _st
wl = sorted(WL.values())
out = dict(email_words=dict(emails=len(wl), min=wl[0] if wl else None, median=_st.median(wl) if wl else None, max=wl[-1] if wl else None, over_limit=sum(1 for x in wl if x > (model['email'].get('max_words') or 10**9)), limit=model['email'].get('max_words'), population='previews with a route and no needs-fix flag, body between Subject and Evidence and checks'), page=page, accounts_in_list=len(ids), previews_checked=checked, needs_fix_previews=fixed, held_previews=held, with_ai_options_checked=ai_checked, with_ai_failures=ai_bad, inconsistent=len(bad), examples=bad[:50])
json.dump(out, open(os.path.join(R, 'out', 'latest', 'email_preview_check.json'), 'w'), indent=1)
print('email preview check: %d email previews, %d needs-fix previews, %d with-AI options, %d inconsistent' % (checked, fixed, ai_checked, len(bad)))
for x in bad[:10]: print(' ', x)
sys.exit(1 if bad else 0)
