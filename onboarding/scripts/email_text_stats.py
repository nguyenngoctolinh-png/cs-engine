#!/usr/bin/env python3
"""Word counts and repetition measures of the customer part of every email preview (Linh, 3 Dec 2026). Renders the previews in headless Chrome.
Prints average, 90th percentile and maximum words, and how many emails repeat a line, a product name, the licensed-users number or the AI note.
Writes out/latest/email_text_stats_<label>.json. Run from the repo root: python3 onboarding/scripts/email_text_stats.py [--label before|after]"""
import argparse, json, os, re, subprocess, sys, tempfile, html as H, statistics, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_route as mr
R = mr.R
ap = argparse.ArgumentParser(); ap.add_argument('--label', default='now'); a = ap.parse_args()
board = json.load(open(os.path.join(R, 'data', 'board_data.json')))
ids = [c['id'] for c in board['cohort'] if c['stg'] != 'ADOPTING' and c.get('rt') and not c.get('fx') and not c.get('hd')]
P = "window.addEventListener('load',function(){setTimeout(function(){var o={};%s.forEach(function(id){window.EMOPEN(id,null);o[id]=document.getElementById('emb').innerText+'\u0001HOOK:'+(document.querySelector('#emb .emhk')?document.querySelector('#emb .emhk').innerText:'')});var p=document.createElement('pre');p.id='__R';p.textContent=JSON.stringify(o);document.body.appendChild(p)},1500)});" % json.dumps(ids)
src = open(os.path.join(R, 'out', 'latest', 'board_standalone.html')).read()
f = os.path.join(tempfile.mkdtemp(), 'p.html'); open(f, 'w').write(src.replace('</body>', '<script>' + P + '</script></body>'))
CH = os.environ.get('CHROME') or '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
r = subprocess.run([CH, '--headless', '--disable-gpu', '--virtual-time-budget=60000', '--dump-dom', 'file://' + f], capture_output=True, text=True, timeout=300)
T = json.loads(H.unescape(re.search(r'<pre id="__R">(.*?)</pre>', r.stdout, re.S).group(1)))
W = []; pm_ = []; T_hook = {}; rep = collections.Counter(); ex = {}
for i, t in T.items():
    T_hook[i] = t.split('\u0001HOOK:')[-1]; t = t.split('\u0001HOOK:')[0]
    body = t.split('Evidence and checks')[0]
    body = body.split('Subject', 1)[-1]
    words = len(re.findall(r"\S+", body)); W.append(words)
    lines = [re.sub(r'\W+', ' ', l).strip().lower() for l in body.splitlines() if len(l.split()) >= 4]
    if len(lines) != len(set(lines)): rep['duplicate line'] += 1
    if re.search(r'licensed', T_hook.get(i) or '', re.I): rep['hook repeats the licensed-users number'] += 1
    if len(re.findall(r'Katalon True Platform', body)) > 1: rep['Katalon True Platform named more than once'] += 1
    if len(re.findall(r'Available when AI is turned on', body)) > 1: rep['AI note more than once'] += 1
    if re.search(r'YOUR ROUTE|^Milestone \d \u00b7 ', body, re.M): rep['Your route or Later block present'] += 1
    pm_.append(len(re.findall(r'Katalon True Platform', body)))
    ex.setdefault('max', (words, i)) if words >= ex.get('max', (0, ''))[0] else None
    if words >= ex.get('max', (0, ''))[0]: ex['max'] = (words, i)
W.sort()
out = dict(label=a.label, avg_mentions_of_Katalon_True_Platform=round(statistics.mean(pm_), 1), emails=len(W), average_words=round(statistics.mean(W), 1), p90_words=W[int(len(W) * 0.9) - 1], max_words=W[-1], max_account=ex['max'][1], repeats=dict(rep))
json.dump(out, open(os.path.join(R, 'out', 'latest', 'email_text_stats_%s.json' % a.label), 'w'), indent=1); print(json.dumps(out))
