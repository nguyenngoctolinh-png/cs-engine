"""Reviewer check: next.do, next.who, next.video and both options belong to the same step as next.first[0];
next.milestone == map milestone of next.first[0].step (or the no-missing-step case milestone); M3 before M4 order;
no "if owned", "(owned)" or "no AI version" in do, first, who, options text; step m text follows owns.testcloud.owned.
Run: python3 scripts/check_step_check.py   (read-only; exit 1 on any error). Copy kept in sync: out/scratch/check_next_one_step_2026-12-02.py (identical file)."""
import json,os,re,sys
B=os.path.abspath(os.path.dirname(__file__))
while not os.path.exists(B+'/programs/step_actions.json'):B=os.path.dirname(B)
B+='/'
new=json.load(open(B+'out/latest/step_check.json'))
old=json.load(open(B+'out/scratch/step_check_failed_6.json'))
SV=json.load(open(B+'programs/model.json'))['special_videos'];UQ=SV['failure_ai'];TCV=SV['testcloud_run'];L=json.load(open(B+'programs/step_actions.json'));pairs=json.load(open(B+'programs/ai_pairs.json'))['lookup']
PK={'True Automation':'true_automation','True Manual':'true_manual'}
errs=[];checked=0;checked_nm=0;ACC=json.load(open(B+'data/accounts.json'));SS=json.load(open(B+'out/latest/stage_scan.json'))
GB=set(json.load(open(B+'data/accounts.json'))['_meta']['licence_check_2026-12-02']['group_B_override_true_manual'])  # group B: True Manual again (Linh, 2 Dec licence check), compared with the before-rule (e) state like any True Manual account
RE=(set(json.load(open(B+'data/accounts.json'))['_meta']['rule_e_2026-12-02']['reclassified_ids'])-GB)|{'1449573','1618667'}  # + override accounts (Linh 2 Dec: program unknown -> true_automation)  # rule (e), 2 Dec: program changed, old entry not comparable
NM=L['no_missing_step'];ids=json.load(open(B+'out/scratch/next_no_missing_ids_2026-12-02.json'))
ids_all={k:c for c,v in ids['ids'].items() for k in v}
def nm_expected(a,k):
    c=ids_all.get(k)
    if c=='activate_users':return NM['activate_users_assign_licences'] if a['licensed']<a['need'] else NM['activate_users']
    if c=='conversation':return NM['conversation']
    if c=='weakest_activity':return {'test_cases':NM['weakest']['test_cases'],'reports':NM['weakest']['reports']}[a['next']['no_missing_step_basis'].split('weakest with approved video: ')[1].split(';')[0]]
    return None
for k,a in new.items():
    if k=='_meta':continue
    n=a['next']
    if a['program'] in PK and not n.get('first'):
        if k in ids['unknown']:
            if k not in RE and n!=old[k]['next']:errs.append((k,'unknown account next changed'));
            continue
        e=nm_expected(a,k);checked_nm+=1
        if e is None:errs.append((k,'no_missing_step account not classified'));continue
        if (n['do'],n['who'],n['video'])!=(e['do'],e['who'],e['video']):errs.append((k,'no_missing do/who/video not from entry'))
        if e.get('options',1) is None:
            if 'options' in n:errs.append((k,'conversation case must have no options'))
        else:
            w=n['options']['without_ai'];ai=n['options']['with_ai']
            if w['video']!=e['video'] or w['text']!=e['do']:errs.append((k,'without_ai differs from entry'))
            ps=pairs.get(a['program'],{}).get(e['video'],[]) if e['video'] else []
            if ai=='no AI version':
                if ps:errs.append((k,'AI pair exists but not shown'))
            elif ai['video'] not in ps:errs.append((k,'with_ai not paired'))
            if a['program']=='True Manual' and ai!='no AI version' and ai['video'] in SV['keep_out_true_manual']:errs.append((k,'uQbU on True Manual'))
        if n['first']!=[]:errs.append((k,'first not empty'))
        continue
    if a['program'] not in PK or not n.get('first'):continue
    checked+=1;s=n['first'][0]['step'];e=L[PK[a['program']]].get(s)
    if e is None:errs.append((k,'no lookup row',s));continue
    forms=([e['variant_testcloud_owned']] if (s=='m' and ACC[k]['owns']['testcloud']['owned'] is True) else [e])+([e['variant_stopped']] if 'variant_stopped' in e else [])
    def tmpl(x):return re.sub(r'\{\w+\}','.+',re.escape(x).replace('\\{','{').replace('\\}','}'))
    if not any(re.fullmatch(tmpl(f['first']),n['first'][0]['text']) and f['do']==n['do'] and f['who']==n['who'] and f['video']==n['video'] for f in forms):
        errs.append((k,'first/do/who/video not from the lookup row of step',s))
    w=n['options']['without_ai'];ai=n['options']['with_ai']
    if w['video']!=n['video'] or w['text']!=n['first'][0]['text']:errs.append((k,'without_ai differs from first',s))
    ps=pairs.get(a['program'],{}).get(n['video'],[]) if n['video'] else (pairs['True Manual'].get('__step_t_no_video__',[]) if (a['program']=='True Manual' and s=='t') else [])
    if ai=='no AI version':
        if ps:errs.append((k,'AI pair exists but not shown',s))
    elif ai['video'] not in ps:errs.append((k,'with_ai video not paired to step video',s))
    if a['program']=='True Manual' and (ai!='no AI version' and ai['video'] in SV['keep_out_true_manual']):errs.append((k,'uQbU on True Manual',s))
    if len({x['step'] for x in n['first']})!=len(n['first']):errs.append((k,'duplicate step in first',s))
    if k not in RE and n['first'][0]['step']!=old[k]['next']['first'][0]['step'] and not (n.get('first_rule')=='m3_before_m4' and a['program']=='True Automation' and s in 'hijk' and old[k]['next']['first'][0]['step'] in 'lmnop'):errs.append((k,'first missing step changed',s))
    if any(x['step'] for x in n['first'] if a['steps'][x['step']]['status']!='missing'):errs.append((k,'suggested step not missing',s))
# first-step exceptions (Linh, 2 Dec 2026): next.first = step entry, no no_missing fields, steps and flags unchanged vs failed_12
EXC=L['_meta'].get('first_step_exceptions',{});prev=json.load(open(B+'out/scratch/step_check_failed_13.json'))
for k,x in EXC.items():
    a=new[k];n=a['next'];e=L[PK[a['program']]][x['step']]
    if a['steps']!=prev[k]['steps'] or a['flags']!=prev[k]['flags']:errs.append((k,'exception: steps or flags changed'))
    if [i['step'] for i in n['first']]!=[x['step']] or (n['do'],n['who'],n['video'])!=(e['do'],e['who'],e['video']) or n['first'][0]['text']!=e['first'] or n['milestone']!=e['milestone']:errs.append((k,'exception: next not from step entry'))
    if 'no_missing_step_case' in n or 'no_missing_step_basis' in n:errs.append((k,'exception: no_missing fields remain'))
    if n['options']['without_ai']['video']!=e['video'] or n['options']['with_ai']!='no AI version':errs.append((k,'exception: options'))
for k in new:
    if k!='_meta' and {f:v for f,v in new[k].items() if f!='next'}!={f:v for f,v in prev[k].items() if f!='next'}:errs.append((k,'non-next field changed vs failed_13'))

# milestone, order and wording checks (Linh, 2 Dec 2026)
BAN=('if owned','(owned)','no AI version','when owned')
def texts(n):
    t=[n.get('do',''),n.get('who','')]+[i['text'] for i in n.get('first') or []]
    o=n.get('options')
    if isinstance(o,dict):
        t.append(o['without_ai'].get('text',''))
        if isinstance(o['with_ai'],dict):t+= [o['with_ai'].get('text',''),o['with_ai'].get('note','')]
    return t
ms_checked=0;order_changed=0
for k,a in new.items():
    if k=='_meta':continue
    n=a['next']
    for t in texts(n):
        for b in BAN:
            if b in t.lower() if b!='no AI version' else b in t:errs.append((k,'banned wording in next text',b,t))
    if a['program'] not in PK:
        if 'milestone' in n:errs.append((k,'milestone on a program without steps'))
        continue
    if n.get('first'):
        want=L[PK[a['program']]][n['first'][0]['step']]['milestone'];ms_checked+=1
        if n.get('milestone')!=want:errs.append((k,'next.milestone != milestone of next.first[0]',n.get('milestone'),want))
        steps=[i['step'] for i in n['first']]
        if a['program']=='True Automation' and SS[k]['signals']['milestones']['m3'] is not True and L[PK[a['program']]][steps[0]]['milestone']==4 and any(a['steps'][x]['status']=='missing' for x in 'hijk'):errs.append((k,'M4 first while M3 not reached and an M3 step is missing'))
        if n.get('first_rule')=='m3_before_m4':order_changed+=1
        if 'm' in steps and ACC[k]['owns']['testcloud']['owned'] is not True and 'TestCloud' in json.dumps(n):errs.append((k,'TestCloud named but not owned'))
        if 'm' in steps and ACC[k]['owns']['testcloud']['owned'] is True and 'TestCloud' not in [i['text'] for i in n['first'] if i['step']=='m'][0]:errs.append((k,'owned TestCloud missing from step m text'))
        if TCV in json.dumps(n) and ACC[k]['owns']['testcloud']['owned'] is not True:errs.append((k,'TestCloud video but not owned'))
    elif a['program'] in PK and k in ids_all:
        c=ids_all[k];ms_checked+=1
        if c=='activate_users':want=NM['activate_users']['milestone']
        elif c=='weakest_activity':want=NM['weakest'][n['no_missing_step_basis'].split('weakest with approved video: ')[1].split(';')[0]]['milestone_by_program'][a['program']]
        else:want=SS[k]['next_milestone']
        if n.get('milestone')!=want:errs.append((k,'no-missing milestone wrong',n.get('milestone'),want))
    elif 'milestone' in n:errs.append((k,'milestone on an account without next case'))
print('milestone checked',ms_checked,'m3_before_m4 accounts',order_changed)
print('first-step exceptions checked',len(EXC))
# diff: only next fields
diffs=[]
for k in set(new)|set(old):
    if k=='_meta' or k in RE:continue
    for f in set(new[k])|set(old[k]):
        if f!='next' and new[k].get(f)!=old[k].get(f):diffs.append((k,f))
    for f in set(new[k]['next'])|set(old[k]['next']):
        if f not in('first','do','who','video','options','no_missing_step_case','no_missing_step_basis','milestone','first_rule') and new[k]['next'].get(f)!=old[k]['next'].get(f):diffs.append((k,'next.'+f))
nm=[k for k in new if k!='_meta' and new[k]['next']!=old[k]['next']]
# rule (e) accounts: program True Automation, no True Manual-only field, steps a..p present
for k in RE:
    a=new[k]
    if a['program']!='True Automation' or 'automated_cases_from_studio' in a or not set('abcdefghijklmnop')<=set(a['steps']):errs.append((k,'rule (e) account not a complete True Automation entry'))
for k in GB:
    a=new[k]
    if a['program']!='True Manual' or 'automated_cases_from_studio' not in a or not set('abcqrstu')<=set(a['steps']) or any('licence_mismatch' in x for x in a['flags']):errs.append((k,'group B not a complete True Manual entry'))
    txt=json.dumps(a['next'])
    if any(v in txt for v in SV['keep_out_true_manual']):errs.append((k,'uQbU on True Manual'))
    if any(('studio_without_licence' in x)!=bool(json.load(open(B+'data/accounts.json'))[k]['studio_without_licence']) for x in [' '.join(a['flags'])]):errs.append((k,'studio_without_licence flag differs from accounts.json'))
for k in new:
    if k!='_meta' and new[k]['program']=='True Automation' and any('licence_mismatch' in x for x in new[k]['flags'])!=bool(json.load(open(B+'data/accounts.json'))[k]['licence_mismatch']):errs.append((k,'licence_mismatch flag differs from accounts.json'))
print('group B accounts',len(GB))
print('rule (e) + override accounts',len(RE))
for k in new:
    if k!='_meta' and k not in RE and k not in ids_all and new[k]['next']!=old[k]['next'] and not (new[k]['program'] in PK and new[k]['next'].get('first')):errs.append((k,'next changed outside no_missing accounts'))
print('no_missing checked',checked_nm,'unknown kept',len(ids['unknown']))
print('checked',checked,'errors',len(errs),'non-next diffs',len(diffs),'accounts with next changes',len(nm))
for x in errs[:20]+diffs[:20]:print(x)
sys.exit(1 if errs or diffs else 0)
