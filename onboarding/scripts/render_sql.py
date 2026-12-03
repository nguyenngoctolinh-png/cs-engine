"""Fill {{PARAM}} placeholders in a sql/*.sql template. Usage (from onboarding/): python3 scripts/render_sql.py sql/step_check.sql W0=20261123 ... > out/scratch/<name>.sql"""
import sys, re
t = open(sys.argv[1]).read()
p = dict(a.split('=', 1) for a in sys.argv[2:])
missing = sorted(set(re.findall(r'\{\{(\w+)\}\}', t)) - set(p))
if missing: sys.exit('missing params: ' + ', '.join(missing))
print(re.sub(r'\{\{(\w+)\}\}', lambda m: p[m.group(1)], t))
