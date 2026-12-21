#!/usr/bin/env python3
"""final.py <D>   Join reports and verdicts into the final findings array."""
import sys,json,glob,re,os,shutil
D=sys.argv[1]; force='--force' in sys.argv
reps={x['id']:x for x in json.load(open(D+'/reports.json'))}
def toint(x):
    if isinstance(x,bool): return None
    if isinstance(x,int): return x
    try: return int(str(x).strip())
    except Exception: return None
def vfile(bf):
    stem=bf[:-3] if bf.endswith('.md') else bf
    if stem.startswith('verify-'): stem='verdicts-'+stem[7:]
    return stem+'.json'
try:
    batches=json.load(open(D+'/batches.json'))
    if not isinstance(batches,dict): batches=None
except Exception:
    batches=None
if not batches:
    allids=sorted(reps)
    batches={os.path.basename(f):allids for f in sorted(glob.glob(D+'/verify-*.md'))}
V={};probs=[]
for bf,ids in batches.items():
    vn=vfile(bf); vf=os.path.join(D,vn)
    expected=[i for i in (toint(x) for x in (ids if isinstance(ids,list) else [])) if i is not None]
    if not os.path.exists(vf):
        probs.append(f'MISSING verdicts for {bf} ({vn} missing)'); continue
    try:
        t=open(vf).read()
    except OSError as e:
        probs.append(f'UNREADABLE verdicts for {bf} ({vn}: {e})'); continue
    try:
        arr=json.loads(t.strip())
    except Exception:
        m=re.search(r'\[.*\]',t,re.S)
        if not m:
            probs.append(f'UNREADABLE verdicts for {bf} ({vn}: not a JSON array)'); continue
        try:
            arr=json.loads(m.group(0))
        except Exception as e:
            probs.append(f'UNREADABLE verdicts for {bf} ({vn}: {e})'); continue
    if not isinstance(arr,list):
        probs.append(f'UNREADABLE verdicts for {bf} ({vn}: not a JSON array)'); continue
    found=[]
    for v in arr:
        if not isinstance(v,dict): continue
        i=toint(v.get('id'))
        if i is None: continue
        vv=v.get('verdict')
        if not isinstance(vv,str) or not vv.strip(): continue
        V[i]=v; found.append(i)
    miss=sorted(set(expected)-set(found))
    if miss:
        probs.append(f'MISSING verdicts for {bf} ({vn} missing ids {miss})')
if probs:
    if not force:
        for p in probs: print(p)
        print('Start the named verifier once more, then run this again. (--force goes on without.)')
        sys.exit(0)
    for p in probs: sys.stderr.write(p+'\n')
processed={}
for i,r in reps.items():
    v=V.get(i) or {'verdict':'unsettled','severity':'nit'}
    verdict=v.get('verdict','unsettled'); sev=v.get('severity') or 'nit'
    if verdict=='refuted':
        if re.search(r'[\w./-]+:\d+',v.get('evidence') or ''): continue
        verdict='unsettled'      # a refutation with no line of code behind it does not drop a report
    if verdict not in ('confirmed','spec_conflict','unsettled'): verdict='unsettled'
    if sev not in ('important','pre_existing','nit'): sev='nit'
    if verdict=='unsettled' and sev=='important': sev='nit'   # nobody traced it: not for the fixer
    if sev=='important' and not str(v.get('goal') or '').strip() and not str(v.get('rule') or '').strip(): sev='nit'   # no user goal named: not ordinary use
    processed[i]={'r':r,'v':v,'verdict':verdict,'sev':sev}
dropped=set()
for i,p in processed.items():
    v=p['v']; d=toint(v.get('dup_of'))
    if d is None or d==i or d not in reps or d not in processed: continue
    dv=V.get(d) or {}
    mutual=toint(dv.get('dup_of'))==i
    if not mutual or i>d: dropped.add(i)
out=[]
for i,p in processed.items():
    if i in dropped: continue
    r=p['r']; v=p['v']; verdict=p['verdict']; sev=p['sev']
    item={'file':r['file'],'line':v.get('line') or r.get('line'),'summary':r['summary'],'failure_scenario':r.get('failure_scenario',''),'severity':sev,'verdict':verdict}
    if v.get('route'): item['route']=v['route']
    if v.get('evidence'): item['evidence']=v['evidence']
    if v.get('rule'): item['rule']=v['rule']
    out.append(item)
o1={'important':0,'pre_existing':1,'nit':2}; o2={'confirmed':0,'spec_conflict':1,'unsettled':2}
out.sort(key=lambda x:(o1[x['severity']],o2[x['verdict']]))
print(json.dumps(out,ensure_ascii=False))
if 'BUGHUNT_KEEP' not in os.environ:
    shutil.rmtree(D,ignore_errors=True)
