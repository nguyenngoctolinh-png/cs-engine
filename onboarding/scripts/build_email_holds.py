#!/usr/bin/env python3
"""Email holds for rule (e) accounts (Linh, 2 Dec 2026).
Reads data/accounts.json (and out/latest/scan_start.json for uploaded runs) and writes:
  data/email_holds.json                          {holds: {account_id: {reason, ...}}} read by assemble_board_data.py
  out/latest/licence_mismatch_hold_<date>.md     the list Linh confirms on the admin page
Hold = program true_automation with rule (e) in program_rules, counted, stage NOT_STARTED or ONBOARDING (the Onboarding list).
Run from onboarding/: python3 scripts/build_email_holds.py --date 2026-12-02. Nothing is sent."""
import argparse, json, os, re
ap = argparse.ArgumentParser(); ap.add_argument('--date', required=True); a = ap.parse_args()
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
acc = json.load(open(os.path.join(R, 'data', 'accounts.json')))
ss = os.path.join(R, 'out', 'latest', 'scan_start.json')
scan = json.load(open(ss)) if os.path.exists(ss) else {}
sa = scan.get('accounts', scan)
def tup(i):
    v = sa.get(i) if isinstance(sa, dict) else None
    if not isinstance(v, dict): return 'unknown'
    for k in ('uploaded_runs_28d', 'tup', 'uploaded_runs'):
        if k in v: return v[k]
    s = v.get('signals') or {}
    for k in ('uploaded_runs_28d', 'tup', 'uploaded_runs'):
        if k in s: return s[k]
    return 'unknown'
holds = {}; rows = []
for i, v in acc.items():
    if i == '_meta': continue
    if v.get('program') != 'true_automation' or 'e' not in (v.get('program_rules') or []): continue
    if not v.get('licence_mismatch'): continue   # Linh confirmed Studio (or overrode the program): no hold (2 Dec 2026)
    if not v.get('counted_in_stage_totals') or v.get('stage') not in ('NOT_STARTED', 'ONBOARDING'): continue
    line = next((l for l in (v.get('sku') or '').split(' | ') if 'Katalon Studio Enterprise' in l), 'unknown')
    kre = 'Runtime Engine' in (v.get('sku') or '')
    up = tup(i)
    holds[i] = dict(reason='licence mismatch: SKU lists Katalon Studio Enterprise, no live KSE in dim_license_source; confirm on the admin page',
                    studio_sku_line=line, runtime_engine_in_sku=kre, stage=v.get('stage'), uploaded_runs_28d=up, since=a.date)
    rows.append((i, v['name'], v['stage'], line, 'yes' if kre else 'no', up))
json.dump(dict(_meta=dict(date=a.date, rule='definitions/program.md rule (e)', count=len(holds),
                          note='Email held until Linh confirms the Studio licence on the admin page. Read by assemble_board_data.py.'), holds=holds),
          open(os.path.join(R, 'data', 'email_holds.json'), 'w'), indent=1)
up_rows = [r for r in rows if isinstance(r[5], (int, float)) and r[5] > 0]
unk = [r for r in rows if not isinstance(r[5], (int, float))]
def tbl(rs):
    return '\n'.join('| %s | %s | %s | %s | %s | %s |' % r for r in sorted(rs, key=lambda x: (-(x[5] if isinstance(x[5], (int, float)) else -1), x[0])))
md = f'''# Licence mismatch: accounts to confirm on the admin page ({a.date})

Result: {len(rows)} Onboarding accounts have Katalon Studio Enterprise in the SKU but no live Studio licence in the warehouse. Their email is on hold.
Rule: `definitions/program.md` rule (e), Linh 2 Dec 2026. They are classified true_automation with the internal flag licence_mismatch.

Evidence: `data/accounts.json` (`sku`, `program_rules`, `stage`); uploaded runs from `out/latest/scan_start.json` (28 days).
Counts: {len(rows)} accounts (Not started {sum(1 for r in rows if r[2]=='NOT_STARTED')}, Onboarding {sum(1 for r in rows if r[2]=='ONBOARDING')}); {len(up_rows)} with uploaded runs; {len(unk)} with uploaded runs unknown.

Next steps for Linh: open the admin page of each account, check whether Katalon Studio is licensed, then tell me: licensed (keep true_automation and release the hold), not licensed (back to true_manual through `data/program_overrides.json`), or unknown (hold stays). Nothing was sent.

## With uploaded runs ({len(up_rows)}): check these first
| Account ID | Name | Stage | Studio SKU line | Runtime Engine in SKU | Uploaded runs, 28 days |
|---|---|---|---|---|---|
{tbl(up_rows)}

## All other held accounts ({len(rows)-len(up_rows)})
| Account ID | Name | Stage | Studio SKU line | Runtime Engine in SKU | Uploaded runs, 28 days |
|---|---|---|---|---|---|
{tbl([r for r in rows if r not in up_rows])}
'''
if holds: open(os.path.join(R, 'out', 'latest', 'licence_mismatch_hold_%s.md' % a.date), 'w').write(md)   # no hold left: keep the earlier list file as history
print('holds', len(holds), '| with uploaded runs', len(up_rows), '| unknown uploaded runs', len(unk))
