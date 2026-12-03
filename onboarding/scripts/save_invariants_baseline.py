#!/usr/bin/env python3
"""Save a dated baseline of the invariant results so before/after is always comparable (Linh, 3 Dec 2026).
Writes out/latest/invariants_baseline_<date>[_n].json from out/latest/invariants.json plus the account ids per conflict kind (recomputed with model_route).
Never overwrites an earlier baseline. Run from the repo root after check_invariants.py: python3 onboarding/scripts/save_invariants_baseline.py [--date YYYY-MM-DD] [--label text]"""
import argparse, collections, datetime, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_route as mr
R = mr.R
ap = argparse.ArgumentParser(); ap.add_argument('--date', default=str(datetime.date.today())); ap.add_argument('--label', default='after check_invariants.py'); a = ap.parse_args()
J = lambda *p: json.load(open(os.path.join(R, *p)))
m = mr.load_model(); ss = J('out', 'latest', 'stage_scan.json'); sc = J('out', 'latest', 'step_check.json'); acc = J('data', 'accounts.json'); bd = {c['id']: c for c in J('data', 'board_data.json')['cohort']}
kinds = collections.defaultdict(list); fix = []; habit = []; n = 0
for i, x in acc.items():
    if i == '_meta' or x.get('program') not in ('true_automation', 'true_manual') or i not in ss or i not in sc or not sc[i].get('steps'): continue
    n += 1; b = bd.get(i, {})
    r = mr.route(m, x['program'], ss[i], sc[i], {'ks': b.get('ks'), 'tup': b.get('tup'), 'rw': b.get('rw'), 'id': i})
    if r['fx']:
        fix.append(i)
        for f in r['fx']: kinds['next.first belongs to another milestone' if f.startswith('next.first') else 'reached milestone has a missing step' if f.startswith('proof says') else 'all known steps done but proof says not reached'].append(i)
    if r.get('habit'): habit.append(i)
in_list = [i for i in fix if acc[i].get('counted_in_stage_totals') and acc[i].get('stage') in ('NOT_STARTED', 'ONBOARDING')]
out = dict(date=a.date, label=a.label, accounts_checked=n, needs_fix=len(fix), needs_fix_onboarding_list=len(in_list), weekly_habit_ready=len(habit),
           conflicts_by_kind={k: len(set(v)) for k, v in kinds.items()}, ids_by_kind={k: sorted(set(v)) for k, v in kinds.items()}, ids_needs_fix=sorted(fix), ids_weekly_habit=sorted(habit),
           model_sha_note='programs/model.json windows and steps as of this run')
dst = os.path.join(R, 'out', 'latest', 'invariants_baseline_%s.json' % a.date); k = 1
while os.path.exists(dst): k += 1; dst = os.path.join(R, 'out', 'latest', 'invariants_baseline_%s_%d.json' % (a.date, k))
json.dump(out, open(dst, 'w'), indent=1); print('wrote', dst, '| needs fix', len(fix), 'of', n, '| onboarding list', len(in_list), '| weekly habit ready', len(habit))
