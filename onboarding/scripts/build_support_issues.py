#!/usr/bin/env python3
"""Open support issues per account (Linh, 3 Dec 2026). Read-only: reads a saved SFDC Case result, never calls SFDC itself.
Input : a saved soqlQuery result (JSON {records:[...]}) with Status, CreatedDate, Jira__c, Type, IsEscalated, Account.Account_ID__c
        for Case WHERE IsClosed = false (add CaseNumber). Rows come from the saved tool-result file, never typed.
Output: out/latest/support_issues.json   per account in scope: status group, age, IsEscalated, KSR key, type (never case text)
        out/latest/support_issues_status_table.md   all statuses with case counts, and the cases that are not a topic by status name
Scope (parameter): accounts counted in stage totals whose stage is in --stages (default NOT_STARTED,ONBOARDING = Onboarding and Re-onboarding list).
Support case status is an email topic for Linh, never a hold (Linh, 3 Dec 2026): no account is held for a support issue.
Groups: pending = Pending | open = Open, New | eng = On-Hold Bug Report, On-Hold Collaboration, On-Hold (Dev is Verifying) |
        planning = On-hold (Bug-fix-planning): an engineering topic only when the linked KSR shows an ETA (Jira duedate or fixVersions), else other |
        review = On-Hold (User Request): needs Linh review | skip = Pending Internal: no topic, no hint | other = any other open status.
ETA: Jira is not connected here, so KSR duedate and fixVersions are not read: every case stores eta "none" and ETA-dependent statuses are not topics. Never inferred from Jira__c notes.
Run from onboarding/: python3 scripts/build_support_issues.py --raw <file> --date 2026-12-03"""
import argparse, collections, datetime as dt, hashlib, json, os, re

ap = argparse.ArgumentParser()
ap.add_argument('--raw', required=True)
ap.add_argument('--date', required=True)
ap.add_argument('--stages', default='NOT_STARTED,ONBOARDING')
ap.add_argument('--max-age-days', type=int, default=180, help='an open case older than this is not may_block automatically: needs Linh review (Linh, 3 Dec 2026)')
ap.add_argument('--min-age-days', type=int, default=5, help='a case counts as may_block only when open this many days or more (Linh, 3 Dec 2026)')
a = ap.parse_args()
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
today = dt.date.fromisoformat(a.date)
stages = set(s.strip() for s in a.stages.split(',') if s.strip())

GROUP = {'Pending': 'pending', 'Open': 'open', 'New': 'open',
         'On-Hold Bug Report': 'eng', 'On-Hold (Bug Report)': 'eng', 'On-Hold Collaboration': 'eng',
         'On-Hold (Dev is Verifying)': 'eng', 'On-Hold (User Request)': 'review',
         'On-hold (Bug-fix-planning)': 'planning', 'Pending Internal': 'skip'}
TOPIC_GROUPS = ('pending', 'open', 'eng')
MAY_BLOCK = {'Pending', 'Open', 'New', 'On-Hold Bug Report', 'On-Hold (Bug Report)'}   # definitions/issues.md: other statuses never set may_block
OVERRIDE_FILE = os.path.join(R, 'data', 'support_impact.json')   # Linh's manual override: {account_id: 'blocks_milestone' | 'does_not_block'}
KSR = re.compile(r'KSR-\d+')

override = {k: v for k, v in (json.load(open(OVERRIDE_FILE)) if os.path.exists(OVERRIDE_FILE) else {}).items() if not k.startswith('_')}
assert all(v in ('blocks_milestone', 'does_not_block') for v in override.values()), 'support_impact.json: use blocks_milestone or does_not_block'
raw_bytes = open(a.raw, 'rb').read()
raw = json.loads(raw_bytes)
recs = raw['records']
acc = json.load(open(os.path.join(R, 'data', 'accounts.json')))
scope = {i: v for i, v in acc.items() if i != '_meta' and v.get('counted_in_stage_totals') and v.get('stage') in stages}

per = collections.defaultdict(list)
status_in_scope = collections.Counter()
group_in_scope = collections.Counter()
for r in recs:
    aid = ((r.get('Account') or {}).get('Account_ID__c')) or ''
    if aid not in scope: continue
    st = r.get('Status') or 'unknown'
    g = GROUP.get(st, 'other')
    eta = 'none'   # Jira duedate / fixVersions of the KSR are not read (Jira not connected); never inferred from Jira__c notes
    if g == 'planning': g = 'eng' if eta != 'none' else 'other'
    created = dt.date.fromisoformat((r.get('CreatedDate') or '')[:10])
    keys = sorted(set(KSR.findall(r.get('Jira__c') or '')), key=lambda k: int(k.split('-')[1]))
    per[aid].append(dict(group=g, status=st, age_days=(today - created).days, escalated=bool(r.get('IsEscalated')), eta=eta, status_may_block=(g != 'skip' and st in MAY_BLOCK), may_block=(g != 'skip' and st in MAY_BLOCK and a.min_age_days <= (today - created).days <= a.max_age_days),
                         stale_review=(g != 'skip' and st in MAY_BLOCK and (today - created).days > a.max_age_days),
                         may_block_before_cap=(g != 'skip' and st in MAY_BLOCK and (today - created).days >= a.min_age_days),
                         ksr=keys, num=r.get('CaseNumber') or '', type=r.get('Type') or 'unknown'))
    status_in_scope[st] += 1
    group_in_scope[g] += 1

accounts = {}
for aid, cs in per.items():
    cs.sort(key=lambda c: -c['age_days'])
    gc = collections.Counter(c['group'] for c in cs)
    accounts[aid] = dict(stage=scope[aid].get('stage'), groups=dict(gc), oldest_age_days=cs[0]['age_days'],
                         any_escalated=any(c['escalated'] for c in cs), topic=any(gc.get(g) for g in TOPIC_GROUPS),
                         may_block_auto=any(c['may_block'] for c in cs), may_block_before_cap=any(c['may_block_before_cap'] for c in cs), stale_review=any(c['stale_review'] for c in cs), status_only_may_block=any(c['status_may_block'] for c in cs), impact_override=override.get(aid),
                         may_block_issue=(override[aid] == 'blocks_milestone') if aid in override else any(c['may_block'] for c in cs), cases=cs)

# status tables: every open status with its case count (this scope, and all open cases in the pull) and the group it maps to
def grp(st): return GROUP.get(st, 'other') if GROUP.get(st) != 'planning' else 'other (planning, ETA none)'
all_status = collections.Counter(r.get('Status') or 'unknown' for r in recs)
status_table = [dict(status=st, group=grp(st), cases_in_scope=status_in_scope.get(st, 0),
                     accounts_in_scope=len({(r.get('Account') or {}).get('Account_ID__c') for r in recs if (r.get('Status') or 'unknown') == st and (r.get('Account') or {}).get('Account_ID__c') in scope}),
                     open_cases_all_accounts=all_status[st]) for st in sorted(all_status, key=lambda x: -status_in_scope.get(x, 0) - all_status[x] / 1e6)]
oth = collections.defaultdict(list)
for v in accounts.values():
    for c in v['cases']:
        if c['group'] in ('other', 'skip'): oth[c['status']].append(c)
other_by_status = [dict(status=st, group=grp(st), cases=len(cs), oldest_age_days=max(c['age_days'] for c in cs), youngest_age_days=min(c['age_days'] for c in cs),
                        escalated=sum(c['escalated'] for c in cs), with_ksr=sum(1 for c in cs if c['ksr'])) for st, cs in sorted(oth.items(), key=lambda kv: -len(kv[1]))]
eng_no_ksr = sum(1 for v in accounts.values() for c in v['cases'] if c['group'] == 'eng' and not c['ksr'])
case_total = sum(len(v['cases']) for v in accounts.values())
acc_by_group = {g: sum(1 for v in accounts.values() if v['groups'].get(g)) for g in ('pending', 'open', 'eng', 'review', 'skip', 'other')}
meta = dict(
    date=a.date, scope=dict(stages=sorted(stages), accounts_in_scope=len(scope),
                            definition='data/accounts.json counted_in_stage_totals true and stage in --stages'),
    source=dict(object='SFDC Case', filter='IsClosed = false, Account.Account_ID__c not null', fields='CaseNumber, Status, CreatedDate, Jira__c, Type, IsEscalated, Account.Account_ID__c',
                raw_file=a.raw, raw_sha256=hashlib.sha256(raw_bytes).hexdigest(), raw_rows=len(recs), totalSize=raw.get('totalSize')),
    groups=dict(pending='Pending', open='Open, New', eng='On-Hold Bug Report, On-Hold (Bug Report), On-Hold Collaboration, On-Hold (Dev is Verifying)',
                planning='On-hold (Bug-fix-planning): engineering topic only with a KSR ETA, else other',
                review='On-Hold (User Request): needs Linh review', skip='Pending Internal: no topic, no hint', other='any other open status: not a topic'),
    stored_fields='case number (Katalon support case id, so Linh can open the case), status group, raw status label, age in days, IsEscalated, KSR key (regex KSR-<number> from Jira__c, notes dropped), Case Type, eta, may_block. No case text.',
    may_block_rule='definitions/issues.md: open case with status Open, New, Pending, On-Hold Bug Report or On-Hold (Bug Report) (both labels exist) that has been open from min_age_days (5) to max_age_days (180) days; older than 180 days is stale_review, needs Linh review, not may_block; an account is may_block_issue if any case qualifies; data/support_impact.json (Linh) beats it',
    hold='none: support status is an email topic for Linh, never a hold (Linh, 3 Dec 2026)',
    ksr_status='unknown: Jira is not connected here. ETA would be the KSR duedate or fixVersions field; not read, so eta is "none" and is never inferred from Jira__c notes.',
    status_table=status_table, other_by_status=other_by_status,
    counts=dict(open_cases_in_scope=case_total, cases_by_group=dict(group_in_scope), cases_by_status=dict(status_in_scope),
                accounts_with_open_case=len(accounts), accounts_by_group=acc_by_group, accounts_with_topic=sum(1 for v in accounts.values() if v['topic']),
                accounts_review_only=sum(1 for v in accounts.values() if v['groups'].get('review') and not v['topic']),
                eng_cases_without_ksr=eng_no_ksr,
                cases_may_block=sum(1 for v in accounts.values() for c in v['cases'] if c['may_block']),
                min_age_days=a.min_age_days, max_age_days=a.max_age_days,
                cases_may_block_before_age_cap=sum(1 for v in accounts.values() for c in v['cases'] if c['may_block_before_cap']),
                accounts_may_block_before_age_cap=sum(1 for v in accounts.values() if v['may_block_before_cap']),
                cases_stale_review=sum(1 for v in accounts.values() for c in v['cases'] if c['stale_review']),
                accounts_with_stale_review=sum(1 for v in accounts.values() if v['stale_review']),
                accounts_lost_may_block_to_cap=sum(1 for v in accounts.values() if v['may_block_before_cap'] and not v['may_block_auto']),
                oldest_stale_ages_days=sorted((c['age_days'] for v in accounts.values() for c in v['cases'] if c['stale_review']), reverse=True)[:5],
                cases_may_block_before_age_rule=sum(1 for v in accounts.values() for c in v['cases'] if c['status_may_block']),
                accounts_may_block_before_age_rule=sum(1 for v in accounts.values() if v['status_only_may_block']),
                accounts_may_block_auto=sum(1 for v in accounts.values() if v['may_block_auto']),
                accounts_may_block_issue=sum(1 for v in accounts.values() if v['may_block_issue']),
                accounts_override=dict(collections.Counter(override.values())),
                may_block_cases_status_new=sum(1 for v in accounts.values() for c in v['cases'] if c['may_block'] and c['status'] == 'New')))
json.dump(dict(_meta=meta, accounts=accounts), open(os.path.join(R, 'out', 'latest', 'support_issues.json'), 'w'), indent=1)
md = ['# Support case statuses (%s)' % a.date, '',
      'Result: %d open cases in scope (%d accounts); all %d open cases in the pull mapped below.' % (case_total, len(scope), len(recs)), '',
      'Evidence: SFDC Case, IsClosed = false, Account_ID__c not null (raw sha256 %s). Scope: %s accounts counted in stage totals.' % (meta['source']['raw_sha256'][:12], ', '.join(sorted(stages))), '',
      '## All statuses', '', '| Status | Group | Cases in scope | Accounts in scope | Open cases, all accounts |', '|---|---|---|---|---|']
md += ['| %s | %s | %d | %d | %d |' % (t['status'], t['group'], t['cases_in_scope'], t['accounts_in_scope'], t['open_cases_all_accounts']) for t in status_table]
md += ['', '## Cases in scope that are not an email topic (grouped by status name)', '', '| Status | Group | Cases | Oldest days | Youngest days | Escalated | With KSR key |', '|---|---|---|---|---|---|---|']
md += ['| %s | %s | %d | %d | %d | %d | %d |' % (t['status'], t['group'], t['cases'], t['oldest_age_days'], t['youngest_age_days'], t['escalated'], t['with_ksr']) for t in other_by_status]
md += ['', 'Next steps: Linh confirms the On-Hold (User Request) meaning; Jira ETA (duedate, fixVersions) is read once Jira is connected. No account is held.']
open(os.path.join(R, 'out', 'latest', 'support_issues_status_table.md'), 'w').write('\n'.join(md) + '\n')
print(json.dumps(meta['counts'], indent=1))
