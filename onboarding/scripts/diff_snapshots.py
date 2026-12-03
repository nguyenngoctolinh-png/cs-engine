#!/usr/bin/env python3
"""Daily change tracking for onboarding.
Run after the scanner writes out/latest/stage_scan.json (from the repo root):
  python3 onboarding/scripts/diff_snapshots.py
1. Saves today's scan as out/snapshots/stage_scan_<date>.json (never overwrites).
2. Compares with the previous snapshot.
3. Writes out/latest/changes.json: per account events, per group summary, action status.
No previous snapshot = baseline: no changes, so the board shows no star.
Option: --rebaseline "<reason>" (Linh, 2 Dec 2026). Saves today's snapshot (never overwrites an earlier one), writes changes.json as a
baseline with no stars and the reason, and writes out/latest/changes_manual_review_<date>.json with every event NOT explained by a changed
subscription_start (group moves with a changed start date in data/accounts.json versus out/archive/<date>/accounts.json are listed as restated)."""
import json, os, glob, re, sys, datetime
REBASE = sys.argv[sys.argv.index('--rebaseline') + 1] if '--rebaseline' in sys.argv else None
R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(R, 'out'); SNAP = os.path.join(OUT, 'snapshots')
FIELDS = ('group', 'group_sub', 'stage', 'milestone_reached', 'program')

def load(p): return json.load(open(p, encoding='utf-8'))
scan = load(os.path.join(OUT, 'latest', 'stage_scan.json'))
date = (scan.get('_meta', {}).get('generated_at') or datetime.date.today().isoformat())[:10]
# Pending re-baseline marker (Linh, 2 Dec 2026): data/rebaseline_pending.json {"date": "YYYY-MM-DD", "reason": "..."}.
# Used on every run whose scan date equals the marker date (no --rebaseline argument given); marked consumed by the first.
MARK = os.path.join(R, 'data', 'rebaseline_pending.json')
if REBASE is None and os.path.exists(MARK):
    _m = load(MARK)
    if _m.get('date') == date:
        REBASE = _m['reason']  # same-day reruns stay a baseline (the 3 Dec snapshot is saved by the first run)
        if not _m.get('consumed'):
            _m['consumed'] = True; _m['consumed_by_run'] = datetime.datetime.now().isoformat(timespec='seconds')
            json.dump(_m, open(MARK, 'w', encoding='utf-8'), indent=1)
os.makedirs(SNAP, exist_ok=True)
today_path = os.path.join(SNAP, f'stage_scan_{date}.json')
if not os.path.exists(today_path):
    json.dump(scan, open(today_path, 'w', encoding='utf-8'), indent=1)
prev = sorted(p for p in glob.glob(os.path.join(SNAP, 'stage_scan_*.json')) if os.path.basename(p) < f'stage_scan_{date}.json')
accts = {k: v for k, v in scan.items() if k != '_meta'}

# optional action log: {account_id: [{"date": "YYYY-MM-DD", "kind": "email_sent|reply|support"}]} (no email text)
ap = os.path.join(R, 'data', 'actions.json')
actions = load(ap) if os.path.exists(ap) else None
def action(aid):
    if actions is None: return 'unknown'
    since = prev_date or '0000-00-00'
    done = [a for a in actions.get(aid, []) if a['date'] >= since]
    return 'done' if done else 'none'

prev_date = None; changes = {}; groups = {}
baseline = not prev
if prev:
    pscan = load(prev[-1]); prev_date = re.search(r'(\d{4}-\d{2}-\d{2})', prev[-1]).group(1)
    pacc = {k: v for k, v in pscan.items() if k != '_meta'}
    for aid, cur in accts.items():
        old = pacc.get(aid); ev = []
        if old is None: ev.append(('new_in_scope', None, cur.get('group_sub') or cur.get('group'), 'entered scope'))
        else:
            if cur.get('milestone_reached') != old.get('milestone_reached') and isinstance(cur.get('milestone_reached'), int) and isinstance(old.get('milestone_reached'), int):
                ev.append(('milestone_up' if cur['milestone_reached'] > old['milestone_reached'] else 'milestone_down', old['milestone_reached'], cur['milestone_reached'], f"milestone {old['milestone_reached']} to {cur['milestone_reached']}"))
            if cur.get('group') != old.get('group'):
                ev.append(('group_moved', old.get('group'), cur.get('group'), f"moved {old.get('group')} to {cur.get('group')}"))
            if cur.get('group') == old.get('group') and (cur.get('group_sub') or None) != (old.get('group_sub') or None):
                # Linh 2 Dec 2026: a sub-group change inside one group (for example New Accounts to New License Assignment) is a change
                ev.append(('subgroup_changed', old.get('group_sub'), cur.get('group_sub'), f"moved {old.get('group_sub') or 'no sub-group'} to {cur.get('group_sub') or 'no sub-group'}"))
            if cur.get('stage') != old.get('stage'):
                ev.append(('stage_changed', old.get('stage'), cur.get('stage'), f"stage {old.get('stage')} to {cur.get('stage')}"))
        if ev: changes[aid] = dict(group=cur.get('group'), group_sub=cur.get('group_sub'), events=[dict(type=t, frm=f, to=o, text=x) for t, f, o, x in ev], action=action(aid))
    for aid in pacc:
        if aid not in accts:
            changes[aid] = dict(group=pacc[aid].get('group'), group_sub=pacc[aid].get('group_sub'), events=[dict(type='left_scope', frm=None, to=None, text='left scope')], action='unknown')

# group summaries (short tooltip text)
LABEL = {'new_in_scope': 'new', 'milestone_up': 'reached a milestone', 'milestone_down': 'lost a milestone', 'group_moved': 'moved group', 'subgroup_changed': 'moved sub-group', 'stage_changed': 'changed stage', 'left_scope': 'left scope'}
for aid, c in changes.items():
    keys = {c['group'], f"{c['group']}/{c['group_sub']}" if c.get('group_sub') else None}
    keys |= {e['frm'] for e in c['events'] if e['type'] == 'group_moved'}  # the group it left also gets a star
    for e in c['events']:  # a sub-group change gives a star to both sub-group rows (the one it left and the one it joined)
        if e['type'] == 'subgroup_changed':
            keys |= {f"{c['group']}/{e['frm']}" if e['frm'] else None, f"{c['group']}/{e['to']}" if e['to'] else None}
    for key in keys - {None}:
        g = groups.setdefault(key, dict(accounts=0, counts={}, action_none=0, action_done=0))
        g['accounts'] += 1
        for e in c['events']: g['counts'][e['type']] = g['counts'].get(e['type'], 0) + 1
        if c['action'] == 'none': g['action_none'] += 1
        if c['action'] == 'done': g['action_done'] += 1
for key, g in groups.items():
    d = datetime.date.fromisoformat(date).strftime('%-d %b')
    parts = [f"{n} {LABEL[t]}" for t, n in g['counts'].items()]
    act = '' if actions is None else f" Action: {g['action_done']} done, {g['action_none']} none yet."
    g['tooltip'] = f"{d}: " + ', '.join(parts) + '.' + act
if REBASE and prev:
    # events explained by the subscription_start redefinition: a group move for an account whose start date changed
    ap_new = os.path.join(R, 'data', 'accounts.json'); ap_old = os.path.join(OUT, 'archive', date, 'accounts.json')
    old_start = {k: v.get('subscription_start') for k, v in load(ap_old).items() if k != '_meta'} if os.path.exists(ap_old) else {}
    new_start = {k: v.get('subscription_start') for k, v in load(ap_new).items() if k != '_meta'}
    restated = {}; manual = {}
    for aid, c in changes.items():
        start_changed = aid in old_start and old_start[aid] != new_start.get(aid)
        rest = [e for e in c['events'] if not (e['type'] == 'group_moved' and start_changed)]
        gone = [e for e in c['events'] if e['type'] == 'group_moved' and start_changed]
        if gone: restated[aid] = dict(events=gone, start_before=old_start.get(aid), start_after=new_start.get(aid))
        if rest: manual[aid] = dict(group=c['group'], group_sub=c['group_sub'], events=rest, start_changed=start_changed)
    json.dump(dict(_meta=dict(date=date, previous_date=prev_date, reason=REBASE, events_total=sum(len(c['events']) for c in changes.values()),
                    restated_group_moves=len(restated), manual_review_accounts=len(manual),
                    note='Restated moves are listed with old and new start dates. Everything else is for manual review; no stars are shown for any of it.'),
                    manual_review=manual, restated=restated), open(os.path.join(OUT, 'latest', f'changes_manual_review_{date}.json'), 'w', encoding='utf-8'), indent=1)
    json.dump(dict(_meta=dict(date=date, previous_date=prev_date, baseline=True, rebaseline_reason=REBASE, accounts_changed=0,
                    restated_group_moves=len(restated), manual_review_accounts=len(manual), manual_review_file=f'changes_manual_review_{date}.json',
                    action_source='data/actions.json' if actions is not None else None), accounts={}, groups={}),
              open(os.path.join(OUT, 'latest', 'changes.json'), 'w', encoding='utf-8'), indent=1)
    print('date', date, 'previous', prev_date, 'REBASELINE:', REBASE, '| events', sum(len(c['events']) for c in changes.values()), '| restated group moves', len(restated), '| manual review accounts', len(manual))
    sys.exit(0)
json.dump(dict(_meta=dict(date=date, previous_date=prev_date, baseline=baseline, accounts_changed=len(changes), action_source='data/actions.json' if actions is not None else None),
               accounts=changes, groups=groups), open(os.path.join(OUT, 'latest', 'changes.json'), 'w', encoding='utf-8'), indent=1)
print('date', date, 'previous', prev_date, 'baseline' if baseline else f'{len(changes)} accounts changed', {k: v['tooltip'] for k, v in groups.items()})
