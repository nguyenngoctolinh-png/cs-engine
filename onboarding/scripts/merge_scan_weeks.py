"""Incremental scan_weeks: merge a small Genie row dump (latest weeks only) into the previous scan_weeks.json.
Usage (from onboarding/): python3 scripts/merge_scan_weeks.py PREV.json NEW.json DUMP.json [DUMP2.json ...] [--last YYYYMMDD]
PREV = archived previous out/latest/scan_weeks.json. NEW = output path (must not exist).
DUMP = genie_get_query_result files with columns account_id, date_id, true_platform_active_user, true_platform_health_score,
studio_health_score, studio_account_stage_status, true_platform_account_stage, true_platform_account_stage_status,
true_platform_license_purchased. Weeks in the dumps replace the same weeks in PREV (restated data wins). Weeks older
than the 12-week window are dropped. Same rules as the full build: weeks ending before subscription_start are left out,
a missing row is left out (never 0), stage is the raw warehouse stage."""
import json, sys, os, datetime, collections
args = [a for a in sys.argv[1:] if not a.startswith('--')]
last = None
if '--last' in sys.argv:
    last = int(sys.argv[sys.argv.index('--last') + 1]); args = [a for a in args if a != str(last)]
prev_p, out_p, dumps = args[0], args[1], args[2:]
if os.path.exists(out_p): sys.exit('output exists: archive or choose a new path')
prev = json.load(open(prev_p))
rows = collections.defaultdict(dict)
for p in dumps:
    d = json.load(open(p))
    assert d['statement_state'] == 'SUCCEEDED' and d['total_row_count'] == len(d['rows']), p
    cols = [c['name'] for c in d['columns']]
    for r in d['rows']:
        x = dict(zip(cols, r)); rows[str(int(x['account_id']))][int(x['date_id'])] = x
new_weeks = sorted({w for v in rows.values() for w in v})
LAST = last or max(new_weeks)
ld = datetime.datetime.strptime(str(LAST), '%Y%m%d').date()
assert ld.weekday() == 0
weeks = [int((ld - datetime.timedelta(weeks=11 - i)).strftime('%Y%m%d')) for i in range(12)]
acc = json.load(open('data/accounts.json')); ids = [k for k in acc if k != '_meta']
num = lambda v, f: None if v is None else f(v)
out = {}; replaced = added = dropped_old = presub = 0
for k in ids:
    start = acc[k].get('subscription_start'); sd = datetime.date.fromisoformat(start[:10]) if start else None
    by_week = {s[0]: s for s in prev['accounts'].get(k, [])}
    for w in new_weeks:
        x = rows.get(k, {}).get(w)
        if x is None: continue
        wd = datetime.datetime.strptime(str(w), '%Y%m%d').date()
        if sd and wd + datetime.timedelta(days=6) < sd: presub += 1; continue
        row = [w, num(x['true_platform_active_user'], int), num(x['true_platform_health_score'], float),
               num(x['studio_health_score'], float), x['studio_account_stage_status'], x['true_platform_account_stage'],
               x['true_platform_account_stage_status'], num(x['true_platform_license_purchased'], float)]
        if w in by_week: replaced += 1
        else: added += 1
        by_week[w] = row
    kept = {w: s for w, s in by_week.items() if w in weeks}; dropped_old += len(by_week) - len(kept)
    out[k] = [kept[w] for w in sorted(kept)]
meta = dict(prev['_meta']); meta.update({'generated_at': datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
    'last_full_week': LAST, 'incremental': {'previous_file': prev_p, 'weeks_pulled': new_weeks, 'rows_replaced': replaced,
    'rows_added': added, 'rows_dropped_outside_window': dropped_old, 'rows_before_subscription_skipped': presub}})
json.dump({'_meta': meta, 'weeks': weeks, 'accounts': out}, open(out_p, 'w'), separators=(',', ':'))
print(json.dumps(meta['incremental']))
