#!/usr/bin/env python3
"""merge.py <D>   Collect the hunters' reports, number them and write one verifier file per batch."""
import sys,json,glob,os,re
KIT=os.path.dirname(os.path.abspath(__file__))
D=sys.argv[1]; spec,diff,where=open(D+'/meta.txt').read().split('\n')[:3]
reps=[];missing=[]
for k in sorted(os.path.basename(f)[5:-3] for f in glob.glob(D+'/hunt-*.md')):
    f=f'{D}/h-{k}.json'
    try:
        t=open(f).read(); m=re.search(r'\{.*\}',t,re.S); j=json.loads(m.group(0))
        for x in j.get('findings',[]):
            if x.get('file') and x.get('summary'): reps.append(x)
    except Exception as e: missing.append(f'hunt-{k}.md')
if missing: print('MISSING reports from: '+', '.join(missing)+'. Start those hunters once more, then run this again. (Run again with --force to go on without them.)') if '--force' not in sys.argv else None
if missing and '--force' not in sys.argv: sys.exit(0)
reps.sort(key=lambda x:(x['file'],int(x.get('line') or 0)))
for i,x in enumerate(reps): x['id']=i+1
json.dump(reps,open(D+'/reports.json','w'),indent=1,ensure_ascii=False)
if not reps: print('reports: 0'); sys.exit(0)
MAXB=15
nb=(len(reps)+MAXB-1)//MAXB; size=(len(reps)+nb-1)//nb
tpl=open(KIT+'/verifier.md').read()
for b in range(nb):
    chunk=[{k:x.get(k) for k in ('id','file','line','summary','failure_scenario')} for x in reps[b*size:(b+1)*size]]
    open(f'{D}/verify-{b+1}.md','w').write(tpl.replace('{{REPORTS}}',json.dumps(chunk,indent=1,ensure_ascii=False)).replace('{{D}}',D).replace('{{SPEC}}',spec).replace('{{WHERE}}',where).replace('{{DIFF}}',diff).replace('{{OUT}}',f'{D}/verdicts-{b+1}.json'))
print(f'reports: {len(reps)}'); print('verifier batches: '+', '.join(f'verify-{b+1}.md' for b in range(nb)))
