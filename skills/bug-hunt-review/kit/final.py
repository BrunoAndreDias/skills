#!/usr/bin/env python3
"""final.py <D>   Join reports and verdicts into the final findings array."""
import sys,json,glob,re
D=sys.argv[1]
reps={x['id']:x for x in json.load(open(D+'/reports.json'))}
V={}
for f in sorted(glob.glob(D+'/verdicts-*.json')):
    try:
        t=open(f).read(); 
        for v in json.loads(re.search(r'\[.*\]',t,re.S).group(0)): V[int(v['id'])]=v
    except Exception as e: print(f'UNREADABLE {f}: {e}',file=sys.stderr)
want=len(glob.glob(D+'/verify-*.md')); got=len(glob.glob(D+'/verdicts-*.json'))
if got<want and '--force' not in sys.argv:
    print(f'MISSING verdict files ({got} of {want}). Start the missing verifier once more, then run this again. (--force goes on without.)'); sys.exit(0)
for i,v in V.items():
    if v.get('extra') and i not in reps and v.get('file') and v.get('summary') and v.get('verdict') in ('confirmed','spec_conflict'):
        reps[i]={'id':i,'file':v['file'],'line':v.get('line'),'summary':v['summary'],'failure_scenario':v.get('failure_scenario','')}
out=[]
for i,r in reps.items():
    v=V.get(i) or {'verdict':'unsettled','severity':'nit'}
    verdict=v.get('verdict','unsettled'); sev=v.get('severity') or 'nit'
    if v.get('dup_of') and int(v['dup_of'])!=i and int(v['dup_of']) in reps: continue
    if verdict=='refuted':
        if re.search(r'[\w./-]+\.\w+:\d+',v.get('evidence') or ''): continue
        verdict='unsettled'      # a refutation with no line of code behind it does not drop a report
    if verdict not in ('confirmed','spec_conflict','unsettled'): verdict='unsettled'
    if sev not in ('important','pre_existing','nit'): sev='nit'
    if verdict=='unsettled' and sev=='important': sev='nit'   # nobody traced it: not for the fixer
    if sev=='important' and not str(v.get('goal') or '').strip(): sev='nit'   # no user goal named: not ordinary use
    out.append({'file':r['file'],'line':v.get('line') or r.get('line'),'summary':r['summary'],'failure_scenario':r.get('failure_scenario',''),'severity':sev,'verdict':verdict})
o1={'important':0,'pre_existing':1,'nit':2}; o2={'confirmed':0,'spec_conflict':1,'unsettled':2}
out.sort(key=lambda x:(o1[x['severity']],o2[x['verdict']]))
print(json.dumps(out,ensure_ascii=False))
