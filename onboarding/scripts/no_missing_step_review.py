#!/usr/bin/env python3
"""List accounts whose step check says "no missing step" (next.first empty) while `steps` still lists missing steps.
Linh, 2 Dec 2026: review file only, nothing is changed. Run from onboarding/: python3 scripts/no_missing_step_review.py
Reads out/latest/step_check.json, data/accounts.json, out/latest/scan_start.json. Writes out/latest/no_missing_step_review.md."""
import json, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sc = json.load(open(os.path.join(R, 'out', 'latest', 'step_check.json')))
acc = json.load(open(os.path.join(R, 'data', 'accounts.json')))
ss = json.load(open(os.path.join(R, 'out', 'latest', 'scan_start.json'))).get('accounts', {})
rows = []
for i, v in sc.items():
    if i == '_meta' or not isinstance(v, dict): continue
    n = v.get('next') or {}
    if n.get('first'): continue                      # a first missing step exists: not in scope
    st = v.get('steps') or {}
    miss = [k for k, s in st.items() if isinstance(s, dict) and s.get('status') == 'missing']
    if not miss: continue
    a = acc.get(i, {})
    rows.append((i, a.get('name', '?'), v.get('program') or a.get('program'), a.get('stage'), 'yes' if a.get('counted_in_stage_totals') else 'no',
                 ','.join(miss), n.get('no_missing_step_case') or '-', n.get('do') or '-', i in ss))
onb = [r for r in rows if r[3] in ('NOT_STARTED', 'ONBOARDING') and r[4] == 'yes']
def line(r): return '| %s | %s | %s | %s | %s | %s | (empty) | %s |' % (r[0], r[1], r[2], r[3], r[5], r[6], r[7])
head = '| Account | Name | Program | Stage | Steps listed as missing | No-missing-step case | next.first | next.do |\n|---|---|---|---|---|---|---|---|\n'
md = f'''# No missing step, but steps still listed as missing (2 Dec 2026)

Result: {len(rows)} accounts have no `next.first` (the step check says "no missing step") while `steps` still lists at least one missing step; {len(onb)} of them are Onboarding rows (counted, Not started or Onboarding), the rows the weekly report shows as "No missing step".
Source: `out/latest/step_check.json` (`steps.<letter>.status` = missing, `next.first` empty, `next.no_missing_step_case`), `data/accounts.json` (stage, counted_in_stage_totals).
Why it matters: the board and report treat these accounts as having no step to do, while the checks list steps that are not done (for example a, q, r). Nothing was changed. Linh decides whether the first missing step should lead.
Next steps for Linh: choose one: (1) keep as is (the rule decides by users needed and activity, not by the step list); (2) make the first missing step lead for these accounts; (3) keep as is for Adopting and Operating, change only the Onboarding rows.

## Onboarding rows ({len(onb)})
{head}{chr(10).join(line(r) for r in sorted(onb))}

## Other accounts ({len(rows)-len(onb)}): Adopting, Operating or not counted
{head}{chr(10).join(line(r) for r in sorted(rows) if r not in onb)}
'''
open(os.path.join(R, 'out', 'latest', 'no_missing_step_review.md'), 'w').write(md)
print('total', len(rows), '| onboarding rows', len(onb))
