#!/usr/bin/env python3
"""Weekly reviewer sample (Linh, 3 Dec 2026): 10 random email previews written verbatim to out/latest/preview_sample_<date>.md.
The reviewer (qa-review-outputs) reads them word for word, notes any contradiction between milestone, steps and text, and records the result in its review file.
Seeded by the date, so a rerun on the same day gives the same sample. Run from the repo root: python3 onboarding/scripts/sample_previews.py [--date YYYY-MM-DD] [--n 10]"""
import argparse, datetime, json, os, random, re, subprocess, sys, tempfile, html as H
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_route as mr
R = mr.R
ap = argparse.ArgumentParser(); ap.add_argument('--date', default=str(datetime.date.today())); ap.add_argument('--n', type=int, default=10); a = ap.parse_args()
J = lambda *p: json.load(open(os.path.join(R, *p)))
board = J('data', 'board_data.json'); ids = [c['id'] for c in board['cohort'] if c['stg'] != 'ADOPTING' and c.get('rt') and not c.get('hd')]
random.Random(a.date).shuffle(ids); pick = ids[:a.n]
P = "window.addEventListener('load',function(){setTimeout(function(){var o={};%s.forEach(function(id){window.EMOPEN(id,null);o[id]=document.getElementById('emb').innerText});var p=document.createElement('pre');p.id='__R';p.textContent=JSON.stringify(o);document.body.appendChild(p)},1500)});" % json.dumps(pick)
src = open(os.path.join(R, 'out', 'latest', 'board_standalone.html')).read()
t = tempfile.mkdtemp(); f = os.path.join(t, 'p.html'); open(f, 'w').write(src.replace('</body>', '<script>' + P + '</script></body>'))
CH = os.environ.get('CHROME') or '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
r = subprocess.run([CH, '--headless', '--disable-gpu', '--virtual-time-budget=30000', '--dump-dom', 'file://' + f], capture_output=True, text=True, timeout=200)
txt = json.loads(H.unescape(re.search(r'<pre id="__R">(.*?)</pre>', r.stdout, re.S).group(1)))
out = ['# Preview sample for the reviewer (%s)' % a.date, '', 'Read each preview word for word. Record, per account: does the THIS WEEK milestone, the checklist, the sentence and the videos agree? Any contradiction is a FAIL item.', '']
for i in pick: out += ['## Account %s' % i, '', '```', txt.get(i, '').split('Evidence and checks')[0].strip(), '```', '']
dst = os.path.join(R, 'out', 'latest', 'preview_sample_%s.md' % a.date)
if os.path.exists(dst): dst = dst.replace('.md', '_%d.md' % (len([x for x in os.listdir(os.path.dirname(dst)) if x.startswith('preview_sample_' + a.date)]) + 1))
open(dst, 'w').write('\n'.join(out) + '\n'); print('wrote', dst, len(pick), 'previews')
