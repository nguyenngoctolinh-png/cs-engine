#!/usr/bin/env python3
"""Build onboarding/out/latest/schedule_issues.json from saved Genie results (Source 2 of definitions/issues.md).

Run from the repo root:
  python3 onboarding/scripts/build_schedule_issues.py [--stages NOT_STARTED,ONBOARDING]
      [--main onboarding/out/scratch/schedule_issues_genie_main_2026-12-03.json]
      [--features onboarding/out/scratch/schedule_issues_genie_features_2026-12-03.json]

Inputs are Genie tool results saved verbatim (genie_get_query_result). No row is typed by hand.
Scope = onboarding/data/accounts.json accounts with counted_in_stage_totals true and stage in --stages.
Read-only apart from the output file. Email topic only, never a hold. Never in the publish-safe board.
Stores only: account id, project count, cause, label, last_ping date, non_scheduled_runs_proxy.
"""
import argparse, json, os, re, shutil, sys
from collections import Counter, defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OB = os.path.join(ROOT, 'onboarding')
SCR = os.path.join(OB, 'out', 'scratch')
OUT = os.path.join(OB, 'out', 'latest', 'schedule_issues.json')
TODAY = '2026-12-03'

CAUSES = {  # query code -> (cause text, label, order)
    'no_suite_or_repository': ('no suite or repository attached', 'setup fix', 1),
    'local_agent_offline': ('Local Agent offline', 'setup fix', 2),
    'testcloud_no_environment': ('TestCloud chosen with no environment: needs Linh to confirm on the account admin page', 'setup fix', 3),
    'all_present_support': ('all present, 0 tests: Support', 'Katalon issue', 4),
    'unknown_run_configuration_not_found': ('unknown: run configuration row not found in stg_testops__run_configuration', 'unknown', 5),
    'unknown_local_agent_last_ping_not_found': ('unknown: Local Agent chosen but no last_ping found in stg_testops__job (cloud_type 1)', 'unknown', 5),
}

COLUMNS_USED = {
    'gold_stg.stg_testops__execution': ['id', 'project_id', 'run_configuration_id', 'scheduler_id', 'status_name (error status = ERROR; decode list from gold_obj.fct_execution.status)', 'trigger_time', 'estimated_triggered_time', 'start_time'],
    'gold_stg.stg_testops__execution_test_result': ['execution_id (= stg_testops__execution.id)'],
    'gold_stg.stg_testops__run_configuration': ['id', 'test_project_id', 'test_suite_id', 'cloud_type (1 Local Agent, 4 TestCloud, as in fct_execution.cloud_type_service and execution_engine)', 'aut_environment_id'],
    'gold_stg.stg_testops__job': ['run_configuration_id', 'cloud_type (1 = Local Agent)', 'last_ping'],
    'gold_obj.dim_testops_project': ['project_id', 'account_id', 'is_sample_project', 'is_deleted'],
    'gold_obj.dim_account': ['account_id', 'is_test_account (non-test accounts only)'],
    'gold_obj.fct_execution': ['execution_id (string, cast to bigint)', 'execution_place (TRUE_PLATFORM)', 'table_source (testops.execution)', 'date_id'],
    'gold_obj.dim_license_source': ['feature', 'account_id', 'is_live (counts-only feature hint; is_root not used, ownership never asserted)'],
}
NOT_USED = 'trigger_mode (undocumented), any schedule-definition table (none readable), run_configuration.test_suite_collection_id, _deleted_at filters'


def load(p):
    with open(p) as f:
        return json.load(f)


def rows_of(res):
    names = [c['name'] for c in res['columns']]
    return [dict(zip(names, r)) for r in res['rows']]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stages', default='NOT_STARTED,ONBOARDING')
    ap.add_argument('--main', default=os.path.join(SCR, 'schedule_issues_genie_main_2026-12-03.json'))
    ap.add_argument('--features', default=os.path.join(SCR, 'schedule_issues_genie_features_2026-12-03.json'))
    ap.add_argument('--describe-extra', default=os.path.join(SCR, 'schedule_issues_describe_extra_2026-12-03.json'))
    ap.add_argument('--describe-base', default=os.path.join(SCR, 'schedule_gap_describe_2026-12-03.json'))
    ap.add_argument('--out', default=OUT)
    a = ap.parse_args()
    stages = [s.strip() for s in a.stages.split(',') if s.strip()]

    main_res, feat_res = load(a.main), load(a.features)
    for nm, r in (('main', main_res), ('features', feat_res)):
        if r.get('truncated') or r.get('statement_state') != 'SUCCEEDED' or len(r['rows']) != r['total_row_count']:
            sys.exit('STOP: %s Genie result is truncated or incomplete: truncated=%s rows=%s total=%s'
                     % (nm, r.get('truncated'), len(r['rows']), r.get('total_row_count')))
    rows = rows_of(main_res)

    accounts_json = load(os.path.join(OB, 'data', 'accounts.json'))
    scope = {k for k, v in accounts_json.items() if k != '_meta' and v.get('counted_in_stage_totals') is True and v.get('stage') in stages}
    stage_of = {k: v.get('stage') for k, v in accounts_json.items() if k != '_meta'}

    # per-account rows (all accounts)
    by_acct = defaultdict(list)
    for r in rows:
        code = r['cause']
        if code not in CAUSES:
            sys.exit('STOP: unknown cause code in Genie result: %r' % code)
        text, label, order = CAUSES[code]
        lp = r['last_ping_date']
        by_acct[str(r['account_id'])].append({
            'project_count': int(r['project_count']),
            'cause': text,
            'label': label,
            'last_ping_date': lp if lp else 'not_applicable',
            'non_scheduled_runs_proxy': int(r['non_scheduled_runs_proxy']),
            '_code': code, '_order': order,
            '_flag': (int(r['flagged_execs']), int(r['execs_zero_results']), int(r['execs_error_status']), int(r['execs_empty_trigger'])),
        })
    for k in by_acct:
        by_acct[k].sort(key=lambda x: x['_order'])

    def clean(lst):
        return [{k: v for k, v in x.items() if not k.startswith('_')} for x in lst]

    def counts(ids):
        per_cause_rows, per_cause_accts, per_label = Counter(), defaultdict(set), defaultdict(set)
        flag = [0, 0, 0, 0]
        projects = 0
        for i in ids:
            for x in by_acct[i]:
                per_cause_rows[x['cause']] += 1
                per_cause_accts[x['cause']].add(i)
                per_label[x['label']].add(i)
                projects += x['project_count']
                for n in range(4):
                    flag[n] += x['_flag'][n]
        return {
            'accounts_with_signal': len(ids),
            'rows_account_cause': sum(per_cause_rows.values()),
            'projects': projects,
            'accounts_per_cause': {k: len(v) for k, v in sorted(per_cause_accts.items())},
            'rows_per_cause': dict(sorted(per_cause_rows.items())),
            'accounts_per_label': {k: len(v) for k, v in sorted(per_label.items())},
            'note_label_counts': 'An account with two causes counts once under each label it carries, so label counts can add up to more than accounts_with_signal.',
            'flagged_scheduler_executions': {'total': flag[0], 'zero_results': flag[1], 'error_status': flag[2], 'empty_trigger_time': flag[3],
                                             'note': 'one execution can meet several tests, so the parts can add up to more than total'},
        }

    all_ids = sorted(by_acct, key=int)
    scope_ids = [i for i in all_ids if i in scope]
    out_scope_ids = [i for i in all_ids if i not in scope]
    in_accounts_json_other = [i for i in out_scope_ids if i in stage_of]
    not_in_accounts_json = [i for i in out_scope_ids if i not in stage_of]

    # support-case topics
    sup = load(os.path.join(OB, 'out', 'latest', 'support_issues.json'))['accounts']
    def has_topic(i):
        g = (sup.get(i) or {}).get('groups') or {}
        return any((g.get(k) or 0) > 0 for k in ('pending', 'open', 'eng'))
    topic_ids = [i for i in scope_ids if has_topic(i)]
    block_ids = [i for i in scope_ids if (sup.get(i) or {}).get('may_block_issue') is True]
    topic_katalon = [i for i in topic_ids if any(x['label'] == 'Katalon issue' for x in by_acct[i])]
    support_meta = {
        'source': 'out/latest/support_issues.json accounts[id].groups (pending, open, eng > 0) and may_block_issue',
        'scope_accounts_with_signal': len(scope_ids),
        'also_with_support_case_topic': len(topic_ids),
        'also_with_may_block_issue_true': len(block_ids),
        'also_with_topic_and_label_katalon_issue': len(topic_katalon),
        'account_ids_with_topic': topic_ids,
        'account_ids_with_may_block_issue': block_ids,
        'note': 'Accounts absent from support_issues.json are counted as no topic (the file lists accounts with open cases only).',
    }

    # validation
    validation = {}
    expected = {'667239': {'expect_cause': 'Local Agent offline', 'expect_last_ping': '2025-10-08'},
                '158663': {'expect_cause': 'TestCloud chosen with no environment', 'expect_last_ping': None}}
    for acct, ex in expected.items():
        rr = by_acct.get(acct)
        if not rr:
            validation[acct] = {'found': False, 'note': 'Account does not appear; definition not changed to force a match.'}
            continue
        v = {'found': True, 'in_scope': acct in scope, 'stage': stage_of.get(acct, 'not in accounts.json'),
             'rows': clean(rr),
             'matches_expected_cause': any(ex['expect_cause'].split(':')[0] in x['cause'] for x in rr)}
        if ex['expect_last_ping']:
            v['expected_last_ping'] = ex['expect_last_ping']
            v['last_ping_matches'] = any(x['last_ping_date'] == ex['expect_last_ping'] for x in rr)
            v['note'] = 'last_ping is before the 30-day window (2026-11-03 to 2026-12-02): the account is found because its scheduler executions in the window have 0 test results, not because of the ping date.'
        validation[acct] = v

    # TestCloud feature hint
    feats = rows_of(feat_res)
    tc = [f for f in feats if f['feature'].startswith('TESTCLOUD_SESSION_')]
    feature_hint = {
        'source': 'gold_obj.dim_license_source, distinct feature, counts only',
        'testcloud_like_features': [{'feature': f['feature'], 'accounts': int(f['accounts']), 'accounts_live': int(f['accounts_live'])} for f in tc],
        'other_features': [f['feature'] for f in feats if not f['feature'].startswith('TESTCLOUD_SESSION_')],
        'use': 'Hint only. Ownership is not asserted; the TestCloud cause says "needs Linh to confirm on the account admin page".',
    }

    # Genie ids
    gen = []
    def add(tag, r):
        gen.append({'part': tag, 'conversation_id': r.get('conversation_id'), 'response_id': r.get('response_id'), 'item_id': r.get('item_id')})
    add('main_account_aggregate', main_res)
    add('license_feature_hint', feat_res)
    if os.path.exists(a.describe_extra):
        for t, r in load(a.describe_extra).items():
            add('describe ' + t, r)
    if os.path.exists(a.describe_base):
        for t, r in load(a.describe_base)['tables'].items():
            add('describe ' + t.split('.')[-1], r)

    meta = {
        'date': TODAY,
        'window': {'from': '2026-11-03', 'to': '2026-12-02', 'days': 30, 'basis': 'COALESCE(stg_testops__execution.start_time, estimated_triggered_time)'},
        'scope': {'stages': stages, 'accounts_in_scope': len(scope),
                  'definition': 'data/accounts.json counted_in_stage_totals true and stage in --stages; the Genie result covers all non-test accounts and is filtered by this script'},
        'use': 'Email topic for Linh only, never a hold. Never in the publish-safe board.',
        'definition': ('Gate = condition A only, per real project (dim_testops_project is_sample_project false, not deleted), last 30 days: executions with scheduler_id not null that '
                       '(a) have 0 rows in stg_testops__execution_test_result, or (b) have status_name ERROR, or (c) have empty trigger_time with a set estimated_triggered_time. '
                       'Condition B is not a gate: it is the field non_scheduled_runs_proxy. The result is never called "A and B". '
                       'First missing link per project, in order: no suite or repository attached (run configuration test_project_id or test_suite_id null); '
                       'Local Agent offline (run configuration cloud_type 1 and latest last_ping of cloud_type 1 jobs on that run configuration before 2026-11-26, 7 days before today); '
                       'TestCloud chosen with no environment (cloud_type 4 and aut_environment_id null; ownership not asserted); otherwise all present, 0 tests: Support. '
                       'A project with several run configurations takes its lowest-order cause; a row is account plus cause and project_count counts projects.'),
        'label_map': {'no suite or repository attached': 'setup fix', 'Local Agent offline': 'setup fix',
                      'TestCloud chosen with no environment: needs Linh to confirm on the account admin page': 'setup fix',
                      'all present, 0 tests: Support': 'Katalon issue', 'unknown': 'unknown (not an issue until checked)'},
        'issue_rule': 'Only "Katalon issue" counts as an issue under definitions/issues.md.',
        'columns_used': COLUMNS_USED,
        'not_used': NOT_USED,
        'status_error_decode': 'stg_testops__execution.status_name holds the decoded text (seen: NOT_RUN); fct_execution.status lists PASSED/FAILED/ERROR/INCOMPLETE/RUNNING/SKIPPED/NOT_RUN/BLOCKED. Error status here = ERROR only; NOT_RUN is caught by the 0 test results test.',
        'last_ping_date_note': 'Date of the latest last_ping among cloud_type 1 jobs on the project run configurations of that cause, as returned; "not_applicable" when the run configuration is not Local Agent. Only Local Agent offline uses it as the cause.',
        'proxy_note': ('non_scheduled_runs_proxy = count of distinct stg_testops__execution ids that are in fct_execution with execution_place TRUE_PLATFORM (table_source testops.execution), '
                       'scheduler_id null, same project and window, summed over the projects in the row. It also includes uploaded runs, so it is evidence only, never a gate. '
                       'No column says an execution was started from True Platform. A value of 0 is a pulled count (the query ran).'),
        'testcloud_feature_hint': feature_hint,
        'known_gaps': ['A schedule that never fired cannot be detected until Emma / DA exposes the schedule definition (silver_testops not readable; Linh is asking).',
                       'The manual-run source is a proxy.',
                       'Local Agent offline uses a 7-day ping threshold chosen by this scan; job.last_ping is per job, so it is the latest ping seen, not a live agent status.',
                       'Executions marked deleted (_deleted_at) were not filtered out.',
                       'run_configuration.test_suite_collection_id was not checked; a configuration with a suite collection but no test_suite_id reads as no suite attached.'],
        'genie': gen,
        'genie_conversation_ids': sorted({g['conversation_id'] for g in gen if g['conversation_id']}),
        'counts_in_scope': counts(scope_ids),
        'counts_all_accounts': counts(all_ids),
        'accounts_with_signal_not_in_scope': {'in_accounts_json_other_stage_or_not_counted': len(in_accounts_json_other), 'not_in_accounts_json': len(not_in_accounts_json)},
        'accounts_also_with_support_case_topic': support_meta,
        'validation': validation,
        'validation_result': {k: ('found' if v.get('found') else 'not found') for k, v in validation.items()},
        'source_result_files': {'main': os.path.relpath(a.main, ROOT), 'features': os.path.relpath(a.features, ROOT),
                                'sql': 'onboarding/out/scratch/schedule_issues_sql_2026-12-03.sql',
                                'extractor': 'onboarding/out/scratch/schedule_issues_extract_2026-12-03.py'},
        'genie_rows': {'main': len(rows), 'truncated': False},
    }
    # self-check numbers
    cs = meta['counts_in_scope']
    assert cs['accounts_with_signal'] == len(scope_ids) == len({i for i in scope_ids})
    assert cs['rows_account_cause'] == sum(len(by_acct[i]) for i in scope_ids)
    ca = meta['counts_all_accounts']
    assert ca['accounts_with_signal'] == len(all_ids) == len(scope_ids) + len(out_scope_ids)

    result = {'_meta': meta, 'accounts': {i: clean(by_acct[i]) for i in scope_ids}}
    text = json.dumps(result, indent=1, ensure_ascii=False)
    if '@' in text:
        sys.exit('STOP: "@" found in output')
    for i, lst in result['accounts'].items():
        for x in lst:
            assert x['cause'] and x['label'], (i, x)
    if os.path.exists(a.out):
        n = 1
        while os.path.exists(os.path.join(SCR, 'schedule_issues_failed_%d.json' % n)):
            n += 1
        shutil.copy2(a.out, os.path.join(SCR, 'schedule_issues_failed_%d.json' % n))
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, 'w') as f:
        f.write(text)
    print('wrote', os.path.relpath(a.out, ROOT))
    print('scope accounts with signal:', len(scope_ids), 'of', len(scope), '| all accounts with signal:', len(all_ids))
    print(json.dumps({'in_scope': cs['accounts_per_cause'], 'labels': cs['accounts_per_label']}))
    print(json.dumps({'all': ca['accounts_per_cause'], 'labels': ca['accounts_per_label']}))
    print('support topic:', len(topic_ids), 'may_block:', len(block_ids), 'topic+Katalon issue:', len(topic_katalon))
    print('validation:', json.dumps(validation))


if __name__ == '__main__':
    main()
