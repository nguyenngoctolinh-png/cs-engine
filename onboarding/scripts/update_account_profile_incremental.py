#!/usr/bin/env python3
"""Account-level incremental update of data/account_profile.json from SAVED files. No network, no people-level data.
Run from onboarding/: python3 scripts/update_account_profile_incremental.py --date 2026-12-03
Inputs: out/scratch/account_profile_refetch_ids_<date>.json, account_profile_sfdc_arr_<date>.json,
account_profile_projects_<date>.json, data/accounts.json (read only), previous data/account_profile.json.
Members are copied unchanged from the previous profile (Linh, 2 Dec 2026: no people-level pulls)."""
import argparse, datetime, hashlib, json, os, re, sys
from collections import Counter
ap = argparse.ArgumentParser(); ap.add_argument('--date', required=True); D = ap.parse_args().date
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(R, *a); S = P('out', 'scratch') + os.sep
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
accp = P('data', 'accounts.json'); h0 = sha(accp)
acc = json.load(open(accp)); ids = [k for k in acc if k != '_meta']
prevp = P('data', 'account_profile.json'); prev = json.load(open(prevp)); pm = prev['_meta']
now = datetime.datetime.now().astimezone().isoformat(timespec='seconds')
refetch = set(json.load(open(S + 'account_profile_refetch_ids_%s.json' % D)))
arr = {}
for resp in json.load(open(S + 'account_profile_sfdc_arr_%s.json' % D))['responses']:
    for r in resp['records']: arr[r['Id']] = r['ARR__c']
g = json.load(open(S + 'account_profile_projects_%s.json' % D)); assert not g['truncated'] and g['statement_state'] == 'SUCCEEDED'
cols = [c['name'] for c in g['columns']]; names, hasrow, seen = {}, {}, set()
for row in g['rows']:
    d = dict(zip(cols, row)); k = str(d['account_id']); seen.add(k)
    hasrow[k] = hasrow.get(k, False) or str(d['has_table_row']).lower() == 'true'
    if d['project_name']: names.setdefault(k, []).append(d['project_name'])
assert refetch <= seen, 'Genie result misses refetched accounts'
SRC = 'Genie gold_obj.dim_testops_project, conversation 3638256c77bc45ee8c96987373aeb844, 2026-12-03; filter: is_deleted=false, is_sample_project=false, name not like %Trial #%, name<>First Project'
out = {}; kept = 0; added = []
for aid in ids:
    a = acc[aid]; sf = a['sfdc_account_id']
    if aid in prev and aid not in refetch:
        e = prev[aid]; kept += 1
    else:
        if aid in prev: e = prev[aid]
        else:
            e = dict(id=aid, name=a['name'], unknown={}, needs_linh_decision=[], members='unknown', fetched_at=now); added.append(aid)
            e['unknown']['members'] = 'portal members.csv (account not covered); Genie roster pull stopped 2 Dec 2026 (Linh)'
        if sf in arr and arr[sf] is not None:
            e['arr'] = dict(value=arr[sf], source='Salesforce Account.ARR__c by sfdc_account_id %s' % sf, fetched_at=now); e['unknown'].pop('arr', None)
        else:
            e['arr'] = dict(value='unknown', source='Salesforce Account.ARR__c (%s)' % ('null' if sf in arr else 'account not returned'), fetched_at=now); e['unknown']['arr'] = 'Salesforce Account.ARR__c'
        if aid in names:
            nm = sorted(set(names[aid])); e['true_platform_projects'] = dict(status='known', count=len(nm), first_names=nm[:3], source=SRC); e['unknown'].pop('true_platform_projects', None)
        elif hasrow.get(aid):
            e['true_platform_projects'] = dict(status='no real project yet', count=0, first_names=[], source=SRC); e['unknown'].pop('true_platform_projects', None)
        else:
            e['true_platform_projects'] = 'unknown'; e['unknown']['true_platform_projects'] = 'Genie gold_obj.dim_testops_project: no row for this account (3 Dec 2026)'
        e['fetched_at'] = now
    # expiry, sku, name: free copy from accounts.json for every account (no fetch)
    e['name'] = a['name']
    e['expiry'] = dict(value=a['subscription_end'], source='data/accounts.json subscription_end') if a.get('subscription_end') else dict(value='unknown', source='data/accounts.json subscription_end')
    e['sku'] = a['sku'] if a.get('sku') else 'unknown'
    for f, v in (('expiry', e['expiry']['value']), ('sku', e['sku'])):
        if v == 'unknown': e['unknown'][f] = 'data/accounts.json ' + f
        else: e['unknown'].pop(f, None)
    out[aid] = e
n = len(ids)
def cov(fn): c = sum(1 for e in out.values() if fn(e)); return dict(count=c, of=n, percent=round(100 * c / n, 1))
cv = dict(pm['coverage_per_field'])
cv['arr'] = cov(lambda e: e['arr']['value'] != 'unknown'); cv['expiry'] = cov(lambda e: e['expiry']['value'] != 'unknown'); cv['sku'] = cov(lambda e: e['sku'] != 'unknown')
cv['members'] = cov(lambda e: e['members'] != 'unknown')
cv['true_platform_projects (status known: real project or confirmed none)'] = cov(lambda e: e['true_platform_projects'] != 'unknown')
cv['true_platform_projects_with_real_project'] = cov(lambda e: e['true_platform_projects'] != 'unknown' and e['true_platform_projects']['count'] > 0)
def mem(fn): return cov(lambda e: e['members'] != 'unknown' and any(fn(m) for m in e['members']))
cv['member_title (accounts with any title)'] = mem(lambda m: m['title'] != 'unknown')
cv['member_opted_out (accounts with any known value)'] = mem(lambda m: m['opted_out'] != 'unknown')
cv['member_project_roles (accounts with any)'] = mem(lambda m: m['project_roles'] != 'unknown')
cv['members_confirmed (accounts with at least 1 portal-confirmed member; warehouse-only members are pending)'] = mem(lambda m: not m.get('status'))
cv['member_last_active (accounts with any)'] = mem(lambda m: m['last_active'] != 'unknown')
uc = Counter(k for e in out.values() for k in e['unknown'])
fl = Counter(f for e in out.values() if e['members'] != 'unknown' for m in e['members'] for f in m['flags'])
nomem = [i for i in ids if out[i]['members'] == 'unknown']
pdiff = [i for i in ids if out[i]['members'] != 'unknown' and any(m['portal_differs'] for m in out[i]['members'])]
dropped = sorted(set(k for k in prev if k != '_meta') - set(ids), key=int)
meta = dict(pm)
meta.update(date=D, run='daily incremental, account level only', accounts=n, accounts_json_sha256_before=h0,
    incremental=dict(refetched=len(refetch), kept=kept, added_new_accounts=len(added), dropped_from_profile=len(dropped), dropped_ids=dropped,
        refetch_reason='added 5, changed 2 (account_list_changes.json), ARR unknown 1, true_platform_projects unknown 75 (missing field); none older than 7 days; expiry, sku and name re-copied for all from accounts.json',
        scope='ARR, true_platform_projects (names and count), expiry, sku only. Members, titles and opt-out copied unchanged: Linh 2 Dec 2026 stopped people-level warehouse pulls.'),
    coverage_per_field=cv, unknown_counts_per_account_field=dict(uc),
    flagged_member_counts_by_flag=dict(fl), accounts_without_member_data=dict(count=len(nomem), ids=nomem),
    accounts_where_portal_and_warehouse_differ=dict(count=len(pdiff), ids=pdiff),
    members_total=sum(len(e['members']) for e in out.values() if e['members'] != 'unknown'),
    members_pending_data_team_confirmation=sum(1 for e in out.values() if e['members'] != 'unknown' for m in e['members'] if m.get('status')),
    members_confirmed_portal=sum(1 for e in out.values() if e['members'] != 'unknown' for m in e['members'] if not m.get('status')),
    accounts_with_ARR_zero_in_salesforce=dict(count=sum(1 for e in out.values() if e['arr']['value'] == 0), ids=[i for i in ids if out[i]['arr']['value'] == 0], note='value 0 stored as returned by Salesforce, not as unknown'),
    incremental_2026_12_03=dict(genie_conversation_id='3638256c77bc45ee8c96987373aeb844', genie_rows=len(g['rows']), genie_truncated=False,
        genie_table='data_platform_prod.gold_obj.dim_testops_project (account-level, no user or member columns)',
        soql='SELECT Id, ARR__c FROM Account WHERE Id IN (<76 unique sfdc_account_id of the 83 refetched accounts>)  (1 batch)',
        saved_files=['out/scratch/account_profile_projects_%s.json' % D, 'out/scratch/account_profile_sfdc_arr_%s.json' % D, 'out/scratch/account_profile_extract_%s.py' % D]))
meta['true_platform_projects'] = dict(pm['true_platform_projects'])
st = Counter((e['true_platform_projects'] if e['true_platform_projects'] == 'unknown' else e['true_platform_projects']['status']) for e in out.values())
meta['true_platform_projects'].update(with_real_project=st['known'], no_real_project_yet=st['no real project yet'], unknown_no_table_row=st['unknown'])
# backup then write
k = 1
while os.path.exists(S + 'account_profile_failed_%d.json' % k): k += 1
bak = S + 'account_profile_failed_%d.json' % k
open(bak, 'wb').write(open(prevp, 'rb').read())
prof = {'_meta': meta}; prof.update(out); json.dump(prof, open(prevp, 'w'), indent=1, ensure_ascii=False)
# self-check
chk = {}; new = json.load(open(prevp))
chk['a_count'] = (len(out) == n == len(ids) and n == 1278 and set(out) == set(ids))
bad = [i for i, e in out.items() if e['arr']['value'] in (None, '') or e['expiry']['value'] in (None, '', 0) or e['sku'] in (None, '', 0) or e['true_platform_projects'] in (None, '', 0)]
chk['b_no_empty_for_unknown'] = not bad
chk['b2_unknown_has_source'] = all(e['unknown'].get(f) for e in out.values() for f in ('arr',) if e['arr']['value'] == 'unknown')
chk['c_no_opted_out_recipient'] = not any(m['opted_out'] is True and m['recipient_allowed'] for e in out.values() if e['members'] != 'unknown' for m in e['members'])
chk['members_unchanged'] = all(new[i]['members'] == prev[i]['members'] for i in ids if i in prev)
chk['warehouse_only_not_recipient'] = not any(m.get('status') and m['recipient_allowed'] for e in out.values() if e['members'] != 'unknown' for m in e['members'])
ok = True; rs = sorted(refetch, key=int); sample = [rs[0], rs[10], sorted(set(ids) - refetch, key=int)[0]]
for i in sample[:2]:
    v = arr.get(acc[i]['sfdc_account_id']); ok &= (new[i]['arr']['value'] == v) if v is not None else new[i]['arr']['value'] == 'unknown'
chk['d_three_accounts'] = ok and new[sample[2]]['arr']['value'] == prev[sample[2]]['arr']['value'] and new[sample[0]]['true_platform_projects'] == out[sample[0]]['true_platform_projects']
chk['e_accounts_json_unchanged'] = sha(accp) == h0
chk['f_no_email_in_meta'] = not re.search(r'[\w.+-]+@[\w-]+\.[\w.]+', json.dumps(meta))
print(json.dumps(dict(self_check=chk, backup=os.path.basename(bak), refetched=len(refetch), kept=kept, added=added, dropped=dropped, coverage=cv, unknown=dict(uc), flagged=dict(fl),
    no_member=len(nomem), portal_differs=len(pdiff), tp=dict(st), arr_zero=meta['accounts_with_ARR_zero_in_salesforce']['count'], sha=h0), indent=1))
sys.exit(0 if all(chk.values()) else 1)
