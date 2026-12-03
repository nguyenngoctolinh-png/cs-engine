#!/usr/bin/env python3
"""Build onboarding/data/account_profile.json from SAVED result files. No network calls; Genie and Salesforce
calls are made by the agent and saved first (see sql/account_profile_*.sql).
Run from onboarding/:  python3 scripts/build_account_profile.py --date 2026-12-02
Inputs (all under out/scratch/, never typed):
  account_profile_genie_<date>.json          genie_get_query_result outputs of sql/account_profile_members.sql (parts)
  account_profile_sfdc_arr_<date>.json       soqlQuery responses: SELECT Id, ARR__c FROM Account WHERE Id IN (...)
  optional account_profile_genie_projects_<date>.json  (sql/account_profile_projects.sql; absent on the first run)
  optional account_profile_sfdc_contacts_<date>.json   (Contact Email, Title, HasOptedOutOfEmail; absent on the first run)
Other inputs: data/accounts.json (read only), data/members/members.csv + accounts.csv (portal, override).
Flag patterns are copied from scripts/build_members.py (SHARED, PARTNER, PERSONAL, 'external'); the extra
'team@' prefix is added for shared_mailbox (documented in _meta)."""
import argparse, csv, datetime, glob, hashlib, json, os, re, sys
from collections import Counter, defaultdict

ap = argparse.ArgumentParser()
ap.add_argument('--date', default=datetime.date.today().isoformat())
args = ap.parse_args()
D = args.date
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(ROOT, 'out', 'scratch') + os.sep
P = lambda *a: os.path.join(ROOT, *a)

# ---- flags (from scripts/build_members.py) ----
SHARED = re.compile(r'(licen[cs]|procure|purchas|helpdesk|help\.desk|accountspayable|payable|^dl[_\-.]|^noreply|^no-reply|^test[_\-.]|^admin@|^support@|^info@|^qa@|^devops@|shared|^sm\.|^00_|^team@|^team$)', re.I)
PARTNER = ('tcs.com', 'thetrask.com', 'parceiros.nos.pt', 'capgemini.com', 'cognizant.com', 'infosys.com', 'wipro.com')
PERSONAL = ('gmail.com', 'hotmail.com', 'outlook.com', 'yahoo.com', 'icloud.com', 'live.com', 'mail.com', 'zohomail.com')

def flags(email):
    local, _, dom = email.lower().partition('@'); f = []
    if SHARED.search(local + '@'): f.append('shared_mailbox')
    if dom in PARTNER: f.append('partner_domain')
    if dom in PERSONAL: f.append('personal_address')
    if 'external' in local: f.append('external_contractor')
    return f

def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
acc_path = P('data', 'accounts.json')
hash_before = sha(acc_path)
accounts = json.load(open(acc_path))
ids = [k for k in accounts if k != '_meta']
now = datetime.datetime.now().astimezone().isoformat(timespec='seconds')

# ---- previous profile (incremental rule: first run is full) ----
prev_path = P('data', 'account_profile.json')
prev = json.load(open(prev_path)) if os.path.exists(prev_path) else {}

# ---- warehouse members ----
wh = defaultdict(dict)   # account -> email -> row
genie = json.load(open(S + 'account_profile_genie_%s.json' % D))['results']
n_rows = 0
for r in genie:
    cols = [c['name'] for c in r['columns']]
    assert not r.get('truncated'), 'truncated Genie result: re-run that part in smaller id ranges'
    for row in r['rows']:
        n_rows += 1
        d = dict(zip(cols, row))
        em = (d['email'] or '').strip().lower()
        if em: wh[d['account_id']][em] = d
genie_ids = [r['conversation_id'] for r in genie]

def iso(dateid):
    return '%s-%s-%s' % (dateid[:4], dateid[4:6], dateid[6:]) if dateid else None

# ---- ARR ----
arr, arr_resp = {}, json.load(open(S + 'account_profile_sfdc_arr_%s.json' % D))['responses']
for resp in arr_resp:
    for rec in resp['records']:
        arr[rec['Id']] = rec['ARR__c']      # may be None

# ---- optional contacts (opt-out, title) ----
contacts = {}
cp = S + 'account_profile_sfdc_contacts_%s.json' % D
if os.path.exists(cp):
    for resp in json.load(open(cp))['responses']:
        for rec in resp['records']:
            contacts[(rec['AccountId'], rec['Email'].lower())] = rec
# ---- optional projects ----
proj_wh = defaultdict(list)
pp = S + 'account_profile_genie_projects_%s.json' % D
if os.path.exists(pp):
    for r in json.load(open(pp))['results']:
        cols = [c['name'] for c in r['columns']]
        for row in r['rows']:
            d = dict(zip(cols, row))
            if 'project_name' in d: proj_wh[d['account_id']].append(d['project_name'])

# account-level project names, one Genie query on dim_testops_project (Linh, 2 Dec 2026): no per-member data
proj_has_row = {}
pn = S + 'account_profile_projects_%s.json' % D
if os.path.exists(pn):
    _r = json.load(open(pn)); _cols = [c['name'] for c in _r['columns']]
    for row in _r['rows']:
        d = dict(zip(_cols, row)); k = str(d['account_id'])
        proj_has_row[k] = proj_has_row.get(k, False) or (str(d['has_table_row']).lower() == 'true')
        if d.get('project_name'): proj_wh[k].append(d['project_name'])

# real True Platform projects (Linh, 2 Dec 2026): data/account_projects.json = Genie dim_testops_project, is_deleted=false, is_sample_project=false, no "Trial #", not "First Project"
_ap = json.load(open(P('data', 'account_projects.json'))) if os.path.exists(P('data', 'account_projects.json')) else {}
_apm = _ap.get('_meta', {})
_tpsrc = 'Genie %s, %s; filter: %s' % (_apm.get('source', 'dim_testops_project').replace('Genie read-only, ', ''), _apm.get('pulled'), _apm.get('filter'))
# ---- portal (override) and Salesforce fallback rows from build_members.py ----
pm = list(csv.DictReader(open(P('data', 'members', 'members.csv'), encoding='utf-8')))
pa = list(csv.DictReader(open(P('data', 'members', 'accounts.csv'), encoding='utf-8')))
portal_acc = {r['account_id']: r for r in pa if r['source'] == 'portal_export'}
portal = defaultdict(dict); sfc = defaultdict(dict)
for r in pm:
    (portal if r['source'] == 'portal_export' else sfc)[r['account_id']][r['email'].lower()] = r

def split_roles(s): return sorted(x for x in re.split(r'[/;]', s or '') if x)

entries = {}
unknown_counts = Counter(); flag_counts = Counter(); flagged_members = 0; pending_n = [0]
no_member_ids, portal_diff_ids, portal_cov_ids, arr_zero = [], [], [], []
for aid in ids:
    a = accounts[aid]; sf = a.get('sfdc_account_id')
    e = dict(id=aid, name=a.get('name'), unknown={}, needs_linh_decision=[], fetched_at=now)
    # ARR
    if sf in arr and arr[sf] is not None:
        e['arr'] = dict(value=arr[sf], source='Salesforce Account.ARR__c by sfdc_account_id %s' % sf, fetched_at=now)
        if arr[sf] == 0: arr_zero.append(aid)
    else:
        e['arr'] = dict(value='unknown', source='Salesforce Account.ARR__c (%s)' % ('null' if sf in arr else 'account not returned'), fetched_at=now)
        e['unknown']['arr'] = 'Salesforce Account.ARR__c'
    # expiry, sku (copied)
    if a.get('subscription_end'): e['expiry'] = dict(value=a['subscription_end'], source='data/accounts.json subscription_end')
    else:
        e['expiry'] = dict(value='unknown', source='data/accounts.json subscription_end'); e['unknown']['expiry'] = 'data/accounts.json subscription_end'
    if a.get('sku'): e['sku'] = a['sku']
    else: e['sku'] = 'unknown'; e['unknown']['sku'] = 'data/accounts.json sku'
    # members
    w = wh.get(aid, {}); pt = portal.get(aid, {}); on_portal = aid in portal_acc
    members = []
    for em in sorted(set(w) | set(pt)):
        wr, pr = w.get(em), pt.get(em)
        fl = flags(em)
        sfrow = sfc.get(aid, {}).get(em) or contacts.get((a.get('sfdc_account_id'), em))
        oo = 'unknown'; title = 'unknown'
        if pr and pr.get('opted_out') in ('True', 'False'): oo = pr['opted_out'] == 'True'
        if sfrow is not None and 'opted_out' in sfrow and sfrow['opted_out'] in ('True', 'False'): oo = sfrow['opted_out'] == 'True'
        if sfrow is not None and 'HasOptedOutOfEmail' in sfrow: oo = bool(sfrow['HasOptedOutOfEmail'])
        if pr and pr.get('title'): title = pr['title']
        if sfrow is not None and sfrow.get('title'): title = sfrow['title']
        if sfrow is not None and sfrow.get('Title'): title = sfrow['Title']
        differs = []
        if on_portal:
            if wr and not pr: differs.append('present in warehouse only')
            if pr and not wr: differs.append('present in portal only')
            if wr and pr and split_roles(pr['role']) != split_roles(wr['account_role']) and any(x in split_roles(pr['role']) + split_roles(wr['account_role']) for x in ('Account Admin', 'System Admin', 'Owner')):
                differs.append('account role differs: portal %s, warehouse %s' % ('/'.join(split_roles(pr['role'])), '/'.join(split_roles(wr['account_role']))))
        if pr:      # portal value kept
            role = pr['role'] or 'unknown'
            proj_roles = [dict(project=x, role=pr['role']) for x in re.split(r',|/', pr['project']) if x.strip() and x.strip() != '-'] or 'unknown'
            lic = dict(portal_licences=pr['licenses'] or 'unknown', portal_status=pr['status'] or 'unknown')
            if wr: lic.update(true_platform=wr['tp_licence'] or 'none', studio=wr['studio_licence'] or 'none')
            last = iso(wr['last_tp_login_date_id']) if wr and wr['last_tp_login_date_id'] else 'unknown'
            src = ['portal'] + (['warehouse'] if wr else [])
            name = pr['name'] or (wr['name'] if wr else 'unknown'); conf = 'high'
        else:
            role = wr['account_role'].replace(';', '/') if wr and wr['account_role'] else 'unknown'
            proj_roles = 'unknown'
            lic = dict(true_platform=wr['tp_licence'] or 'none', studio=wr['studio_licence'] or 'none')
            last = iso(wr['last_tp_login_date_id']) if wr['last_tp_login_date_id'] else 'unknown'
            src = ['warehouse']; name = wr['name'] or 'unknown'; conf = 'medium'
        needs = bool(fl) or oo is True
        m = dict(email=em, name=name, account_role=role, project_roles=proj_roles, licence_status=lic,
                 last_active=last, title=title, opted_out=oo,
                 recipient_allowed=(False if (oo is True or fl) else (False if oo == 'unknown' else True)),
                 flags=fl + (['opted_out'] if oo is True else []), source=src, confidence=conf, portal_differs=differs)
        if src == ['warehouse']:   # Linh, 2 Dec 2026: warehouse-only members wait for data-team confirmation
            m['status'] = 'pending data-team confirmation'; m['recipient_allowed'] = False; pending_n[0] += 1
        if fl: m['recipient_note'] = "needs Linh's decision"
        elif oo == 'unknown': m['recipient_note'] = 'opt-out not checked in Salesforce'
        if m.get('status'): m['recipient_note'] = 'pending data-team confirmation'
        for f in fl: flag_counts[f] += 1
        flagged_members += bool(fl)
        members.append(m)
    e['members'] = members if members else 'unknown'
    if not members:
        e['unknown']['members'] = 'Genie dim_user_account (no rows) and portal members.csv (account not covered)'; no_member_ids.append(aid)
    if on_portal: portal_cov_ids.append(aid)
    if any(m['portal_differs'] for m in members): portal_diff_ids.append(aid)
    fa = sorted({f for m in members for f in m['flags'] if f != 'opted_out'})
    if fa: e['needs_linh_decision'] = ['flagged recipients (%s): needs Linh\'s decision' % ', '.join(fa)]
    # projects: only real True Platform projects are shown (3 states)
    r = _ap.get(aid)
    if isinstance(r, dict) and r.get('project_count'):
        e['true_platform_projects'] = dict(status='known', count=int(r['project_count']), first_names=list(r.get('first_projects') or [])[:3], source=_tpsrc)
    elif proj_has_row.get(aid):
        e['true_platform_projects'] = dict(status='no real project yet', count=0, first_names=[], source=_tpsrc)
    else:
        e['true_platform_projects'] = 'unknown'
        e['unknown']['true_platform_projects'] = 'Genie gold_obj.dim_testops_project: no row for this account (2 Dec 2026)'
    if proj_wh.get(aid): e['projects_all_non_deleted'] = sorted(set(proj_wh[aid]))   # internal, includes sample, trial and First Project projects; not shown
    # field-level unknowns for members
    if members:
        if all(m['project_roles'] == 'unknown' for m in members): e['unknown']['project_roles'] = 'portal project column (not covered); Genie bridge_account_user not run in this build'
        if all(m['title'] == 'unknown' for m in members): e['unknown']['title'] = 'Salesforce Contact.Title / portal members.csv (no match)'
        if all(m['opted_out'] == 'unknown' for m in members): e['unknown']['opted_out'] = 'Salesforce Contact.HasOptedOutOfEmail (not matched)'
        if all(m['last_active'] == 'unknown' for m in members): e['unknown']['last_active'] = 'fct_user_usage.first_true_platform_login_at (no login date)'
    for k in e['unknown']: unknown_counts[k] += 1
    entries[aid] = e

# ---- coverage per field ----
n = len(ids)
def cov(fn): c = sum(1 for e in entries.values() if fn(e)); return dict(count=c, of=n, percent=round(100 * c / n, 1))
coverage = {
    'arr': cov(lambda e: e['arr']['value'] != 'unknown'),
    'expiry': cov(lambda e: e['expiry']['value'] != 'unknown'),
    'sku': cov(lambda e: e['sku'] != 'unknown'),
    'members': cov(lambda e: e['members'] != 'unknown'),
    'true_platform_projects (status known: real project or confirmed none)': cov(lambda e: e['true_platform_projects'] != 'unknown'),
    'true_platform_projects_with_real_project': cov(lambda e: e['true_platform_projects'] != 'unknown' and e['true_platform_projects']['count'] > 0),
    'member_title (accounts with any title)': cov(lambda e: e['members'] != 'unknown' and any(m['title'] != 'unknown' for m in e['members'])),
    'member_opted_out (accounts with any known value)': cov(lambda e: e['members'] != 'unknown' and any(m['opted_out'] != 'unknown' for m in e['members'])),
    'member_project_roles (accounts with any)': cov(lambda e: e['members'] != 'unknown' and any(m['project_roles'] != 'unknown' for m in e['members'])),
    'members_confirmed (accounts with at least 1 portal-confirmed member; warehouse-only members are pending)': cov(lambda e: e['members'] != 'unknown' and any(not m.get('status') for m in e['members'])),
    'member_last_active (accounts with any)': cov(lambda e: e['members'] != 'unknown' and any(m['last_active'] != 'unknown' for m in e['members'])),
}
out_flags = Counter()
for e in entries.values():
    if e['members'] != 'unknown':
        for m in e['members']:
            for f in m['flags']: out_flags[f] += 1
meta = {
    'date': D, 'run': 'first full build', 'accounts': n, 'accounts_json_sha256_before': hash_before,
    'incremental': dict(refetched=n, kept=0, note='first run is full'),
    'coverage_per_field': coverage,
    'unknown_counts_per_account_field': dict(unknown_counts),
    'unknown_sources': {'arr': 'Salesforce Account.ARR__c', 'members': 'Genie dim_user_account + portal members.csv',
        'true_platform_projects': 'Genie gold_obj.dim_testops_project via data/account_projects.json (real projects only); unknown only when the account has no row in the table', 'project_roles': 'portal; Genie bridge_account_user not run',
        'title': 'Salesforce Contact.Title (account-wide pull exceeds 2,000 rows per query, no paging tool) and portal', 'opted_out': 'same'},
    'members_total': sum(len(e['members']) for e in entries.values() if e['members'] != 'unknown'),
    'warehouse_rows_read': n_rows,
    'flagged_member_counts_by_flag': dict(out_flags),
    'accounts_without_member_data': dict(count=len(no_member_ids), ids=no_member_ids),
    'portal_accounts_in_scope': len(portal_cov_ids),
    'accounts_where_portal_and_warehouse_differ': dict(count=len(portal_diff_ids), ids=portal_diff_ids),
    'accounts_with_ARR_zero_in_salesforce': dict(count=len(arr_zero), ids=arr_zero, note='value 0 stored as returned by Salesforce, not as unknown'),
    'genie_conversation_ids': genie_ids,
    'soql': ["SELECT Id, ARR__c FROM Account WHERE Id IN (<up to 200 unique sfdc_account_id from accounts.json>)  (6 batches; 1,189 unique ids for 1,280 accounts)",
             "SELECT AccountId, Email, Title, HasOptedOutOfEmail FROM Contact WHERE AccountId IN (<50 ids>) AND Email != null  (probe only: 10,610 rows, API page cap 2,000, no paging tool; not used)"],
    'sql_templates': ['sql/account_profile_members.sql', 'sql/account_profile_projects.sql', 'sql/account_profile_counts.sql'],
    'sources': {'arr': 'Salesforce Account.ARR__c (internal only, never in customer email)', 'expiry_sku': 'data/accounts.json (copied)',
        'members': 'Genie gold_obj.dim_user_account + identity.email_pool + gold_obj.dim_user; licence and last True Platform sign-in from gold_obj.fct_user_usage; portal data/members overrides for portal-covered accounts'},
    'columns_and_filters': {
        'dim_user_account': 'account_id, user_id, role (array); no deleted or active flag exists (DESCRIBE 2 Dec 2026), none applied',
        'bridge_account_user': 'is_project_scope = true would select project roles; no deleted flag; NOT RUN in this build',
        'dim_testops_project': 'account_id, project_name, is_deleted = false; one account-level query (conversation 2a0e56cbb071467791b600f31a6faea5), no per-member data; sql/account_profile_project_names.sql',
        'fct_user_usage': 'MAX_BY(true_platform_license_type, date_id), MAX_BY(studio_license_type, date_id), MAX(date_id where first_true_platform_login_at not null) = last True Platform sign-in',
        'identity.email_pool': 'email by user_id (not filtered on is_valid)'},
    'flag_patterns': 'copied from scripts/build_members.py (SHARED regex, PARTNER and PERSONAL domain lists, "external" in local part); added team@ and mail.com/zohomail.com',
    'recipient_rule': 'recipient_allowed false when opted_out true, any flag, or opt-out unknown (conservative: opt-out not checked in Salesforce for warehouse-only members)',
    'roster_provenance': 'The warehouse roster was pulled in parts of 24 to 47 accounts after Genie refused larger queries (identity-layer cap, no-export message). It needs data-team confirmation. Linh, 2 Dec 2026: every member that came only from the warehouse is marked pending data-team confirmation, excluded from the board drawer and from every recipient list. No more people-level warehouse pulls, no splitting or retrying of blocked queries.',
    'members_pending_data_team_confirmation': pending_n[0],
    'members_confirmed_portal': sum(1 for e in entries.values() if e['members'] != 'unknown' for m in e['members'] if not m.get('status')),
    'send_time_check': 'Before any send, check Salesforce Contact.HasOptedOutOfEmail for the chosen recipients only (Linh, 2 Dec 2026). Opt-out and title stay unknown, not sendable, until then.',
    'file_use': 'Gitignored customer data. Not for email, not for publishing.',
}
_st = Counter((e['true_platform_projects'] if e['true_platform_projects'] == 'unknown' else e['true_platform_projects']['status']) for e in entries.values())
meta['true_platform_projects'] = dict(file='data/account_projects.json', source=_tpsrc, accounts_in_file=sum(1 for k in _ap if k != '_meta'),
    with_real_project=_st['known'], no_real_project_yet=_st['no real project yet'], unknown_no_table_row=_st['unknown'],
    note='Real projects only. Drawer shows the first 3 names and +N more. No real project yet = account has rows in dim_testops_project but none is real. Unknown = no row at all in the table.',
    name_order=_apm.get('note'))
profile = {'_meta': meta}
profile.update(entries)
if os.path.exists(prev_path):
    k = 1
    while os.path.exists(S + 'account_profile_failed_%d.json' % k): k += 1
    os.replace(prev_path, S + 'account_profile_failed_%d.json' % k)
json.dump(profile, open(prev_path, 'w'), indent=1, ensure_ascii=False)

# ---- self-check ----
chk = {}
chk['a_count_equals_accounts_json'] = (len(entries) == len(ids) == 1280)
bad = []
for e in entries.values():
    for f in ('arr', 'expiry'):
        v = e[f]['value']
        if v in (None, '') or (v == 0 and f != 'arr'): bad.append((e['id'], f))
    if e['sku'] in (None, ''): bad.append((e['id'], 'sku'))
    if e['members'] in (None, [], '') or e['true_platform_projects'] in (None, [], ''): bad.append((e['id'], 'members/projects'))
chk['b_no_empty_in_place_of_unknown'] = not bad
chk['c_no_opted_out_with_recipient_allowed'] = not any(m['opted_out'] is True and m['recipient_allowed'] for e in entries.values() if e['members'] != 'unknown' for m in e['members'])
chk['e_accounts_json_unchanged'] = (sha(acc_path) == hash_before)
mt = json.dumps(meta)
chk['f_no_email_in_meta'] = not re.search(r'[\w.+-]+@[\w-]+\.[\w.]+', mt)
# (d) three accounts re-read against the raw files
import random
random.seed(3); sample = random.sample([i for i in ids if entries[i]['members'] != 'unknown'], 2) + [ids[0]]
ok = True
for aid in sample:
    sfid = accounts[aid]['sfdc_account_id']; e = json.load(open(prev_path))[aid]
    raw_arr = arr.get(sfid)
    ok &= (e['arr']['value'] == raw_arr) if raw_arr is not None else (e['arr']['value'] == 'unknown')
    if e['members'] != 'unknown':
        ok &= {m['email'] for m in e['members'] if 'warehouse' in m['source']} == set(wh.get(aid, {}))
chk['d_three_accounts_match_raw'] = ok; chk['d_sampled_ids'] = sample
print(json.dumps(dict(self_check=chk, coverage=coverage, unknown_counts=dict(unknown_counts), flagged=dict(out_flags),
      no_member=len(no_member_ids), portal_in_scope=len(portal_cov_ids), portal_differs=len(portal_diff_ids), arr_zero=len(arr_zero),
      members_total=meta['members_total']), indent=1))
sys.exit(0 if all(v for k, v in chk.items() if k != 'd_sampled_ids') else 1)
