#!/usr/bin/env python3
"""Merge portal exports + Salesforce fallback into onboarding/data/members/members.csv, accounts.csv, coverage.csv.
Run from the repo root:  python3 onboarding/scripts/build_members.py"""
import csv, glob, os, re, datetime
R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'data','members')
today = datetime.date.today().isoformat()
SHARED = re.compile(r'(licen[cs]|procure|purchas|helpdesk|help\.desk|accountspayable|payable|^dl[_\-.]|^noreply|^no-reply|^test[_\-.]|^admin@|^support@|^info@|^qa@|^devops@|shared|^sm\.|^00_)', re.I)
PARTNER = ('tcs.com','thetrask.com','parceiros.nos.pt','capgemini.com','cognizant.com','infosys.com','wipro.com')
PERSONAL = ('gmail.com','hotmail.com','outlook.com','yahoo.com','icloud.com','live.com')

def flags(email):
    e = email.lower(); local, _, dom = e.partition('@'); f = []
    if SHARED.search(local): f.append('shared_or_service_mailbox')
    if dom in PARTNER: f.append('partner_domain')
    if dom in PERSONAL: f.append('personal_address')
    if 'external' in local: f.append('external_contractor')
    return ';'.join(f)

def ids_in(path):
    return re.findall(r'\b\d{3,7}\b', open(path).read()) if os.path.exists(path) else []

inp = os.path.join(R,'inputs')
b1 = [l.split('\t')[0].strip() for l in open(os.path.join(inp,'queue_adopting.txt')) if l.strip()]
b2 = [x for x in open(os.path.join(inp,'rest288.txt')).read().strip().split(',') if x]
batch = {i:'batch1_adopting' for i in b1}; batch.update({i:'batch2_not_started_onboarding' for i in b2})

members, accounts = [], {}
for p in sorted(glob.glob(os.path.join(R,'raw','portal_exports_b*','*.csv'))):
    base = os.path.basename(p)[:-4]; aid, _, name = base.partition('_')
    rows = list(csv.DictReader(open(p, encoding='utf-8-sig')))
    admins, projs = [], set()
    for r in rows:
        em = (r.get('EMAIL') or '').strip().lower()
        if not em: continue
        role = r.get('ROLE','')
        isadm = 'Admin' in role
        if isadm: admins.append(em)
        for pr in [x.strip() for x in (r.get('PROJECT') or '').split(',') if x.strip() and x.strip()!='-']: projs.add(pr)
        members.append(dict(account_id=aid, account=name, name=r.get('NAME',''), email=em, role=role,
            organization=r.get('ORGANIZATION',''), project=r.get('PROJECT',''), status=r.get('STATUS',''),
            licenses=r.get('LICENSES',''), title='', opted_out='', is_admin=int(isadm),
            source='portal_export', confidence='high', fetched_at=datetime.date.fromtimestamp(os.path.getmtime(p)).isoformat(),
            flags=flags(em)))
    accounts[aid] = dict(account_id=aid, account=name, batch=batch.get(aid,'unknown'), source='portal_export', confidence='high',
        members=len([r for r in rows if r.get('EMAIL')]), active_members=len([r for r in rows if r.get('STATUS','').upper()=='ACTIVE']),
        leaders_admin_emails=';'.join(sorted(set(admins))), project_count=len(projs), projects=';'.join(sorted(projs)))

# Salesforce fallback (blocked accounts)
sf = os.path.join(inp,'sfdc_blocked8.csv'); sfc = {}
if os.path.exists(sf):
    for r in csv.DictReader(open(sf, encoding='utf-8-sig')):
        aid = r['account_id']; em = r['email'].strip().lower()
        if aid in accounts and accounts[aid]['source']=='portal_export': continue
        oo = r['opted_out']; fl = [flags(em)] if flags(em) else []
        if oo.lower()=='true': fl.append('opted_out')
        members.append(dict(account_id=aid, account=r['account'], name=(r['first']+' '+r['last']).strip(), email=em, role='', organization='',
            project='', status='', licenses='', title=r['title'], opted_out=oo, is_admin=0, source='salesforce_contact',
            confidence='low', fetched_at=today, flags=';'.join(fl)))
        sfc.setdefault(aid, dict(n=0, name=r['account'])); sfc[aid]['n']+=1
    for aid, v in sfc.items():
        accounts[aid] = dict(account_id=aid, account=v['name'], batch=batch.get(aid,'unknown'), source='salesforce_contact', confidence='low',
            members=v['n'], active_members='', leaders_admin_emails='', project_count='', projects='')

# coverage
blocked = {}
for l in open(os.path.join(inp,'portal_progress.txt')):
    t = l.split(None,1)
    if len(t)==2 and t[0].isdigit() and re.search(r'block', t[1], re.I): blocked[t[0]] = t[1].strip()[:200]
cov = []
for aid in dict.fromkeys(b1+b2):
    if aid in accounts and accounts[aid]['source']=='portal_export': st, why = 'done_portal', ''
    elif aid in accounts: st, why = 'done_salesforce_fallback', blocked.get(aid,'')
    elif aid in blocked: st, why = 'blocked_no_fallback_yet', blocked[aid]
    else: st, why = 'pending', ''
    cov.append(dict(account_id=aid, batch=batch[aid], status=st, note=why))

def w(name, rows):
    with open(os.path.join(R,name),'w',newline='',encoding='utf-8') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys())); wr.writeheader(); wr.writerows(rows)
w('members.csv', members); w('accounts.csv', sorted(accounts.values(), key=lambda a:int(a['account_id']))); w('coverage.csv', cov)
from collections import Counter
c = Counter(x['status'] for x in cov)
print('members', len(members), 'accounts', len(accounts), dict(c), 'targets', len(cov))
print('flagged', sum(1 for m in members if m['flags']), 'opted_out', sum(1 for m in members if 'opted_out' in m['flags']))
