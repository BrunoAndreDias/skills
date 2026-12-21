#!/usr/bin/env python3
"""merge.py <D>   Collect the hunters' reports, number them and write one verifier file per batch."""
import sys,json,glob,os,re
KIT=os.path.dirname(os.path.abspath(__file__))
D=sys.argv[1]; force='--force' in sys.argv
meta=json.load(open(D+'/meta.json'))
spec,diff,where=meta.get('spec',''),meta.get('diff',''),meta.get('where','')
def toint(x):
    if isinstance(x,bool): return 0
    if isinstance(x,int): return x
    m=re.match(r'\s*(\d+)',str(x or ''))
    return int(m.group(1)) if m else 0
def fill(tpl,vals):
    return re.sub(r'\{\{(\w+)\}\}',lambda m:vals.get(m.group(1),m.group(0)),tpl)
reps=[];missing=[]
for k in sorted(os.path.basename(f)[5:-3] for f in glob.glob(D+'/hunt-*.md')):
    f=f'{D}/h-{k}.json'
    if not os.path.exists(f):
        missing.append(f'hunt-{k}.md (h-{k}.json missing)'); continue
    try:
        t=open(f).read()
    except OSError as e:
        missing.append(f'hunt-{k}.md (h-{k}.json unreadable: {e})'); continue
    m=re.search(r'\{.*\}',t,re.S)
    if not m:
        missing.append(f'hunt-{k}.md (h-{k}.json has no JSON object)'); continue
    try:
        j=json.loads(m.group(0))
    except Exception as e:
        missing.append(f'hunt-{k}.md (h-{k}.json invalid JSON: {e})'); continue
    if not isinstance(j,dict) or not isinstance(j.get('findings',[]),list):
        missing.append(f'hunt-{k}.md (h-{k}.json has no findings list)'); continue
    for x in j.get('findings',[]):
        if isinstance(x,dict) and x.get('file') and x.get('summary'): reps.append(x)
if missing:
    if not force:
        print('MISSING reports from: '+', '.join(missing)+'. Start those hunters once more, then run this again. (Run again with --force to go on without them.)')
        sys.exit(0)
reps.sort(key=lambda x:(str(x.get('file') or ''),toint(x.get('line'))))
for i,x in enumerate(reps): x['id']=i+1
json.dump(reps,open(D+'/reports.json','w'),indent=1,ensure_ascii=False)
if not reps: print('reports: 0'); sys.exit(0)
MAXB=15
nb=(len(reps)+MAXB-1)//MAXB; size=(len(reps)+nb-1)//nb
tpl=open(KIT+'/verifier.md').read()
batches={}
for b in range(nb):
    chunk=[{k:x.get(k) for k in ('id','file','line','summary','failure_scenario')} for x in reps[b*size:(b+1)*size]]
    name=f'verify-{b+1}.md'
    vals={'REPORTS':json.dumps(chunk,indent=1,ensure_ascii=False),'D':D,'SPEC':spec,'WHERE':where,'OUT':f'{D}/verdicts-{b+1}.json'}
    open(f'{D}/{name}','w').write(fill(tpl,vals))
    batches[name]=[x['id'] for x in chunk]
json.dump(batches,open(D+'/batches.json','w'),indent=1)
print(f'reports: {len(reps)}'); print('verifier batches: '+', '.join(batches))
