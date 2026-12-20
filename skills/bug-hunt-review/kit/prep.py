#!/usr/bin/env python3
"""prep.py <spec-path> <diff command...>   Run from the repo root.
Splits the diff into source code and the rest, and writes one instruction file per hunter."""
import sys,subprocess,tempfile,os,re,shlex
KIT=os.path.dirname(os.path.abspath(__file__))
spec=sys.argv[1]; cmd=sys.argv[2:]
if len(cmd)==1: cmd=shlex.split(cmd[0])
def sh(a):
    return subprocess.run(a,capture_output=True,text=True).stdout
num=[l.split('\t') for l in sh(cmd+['--numstat']).splitlines() if l.strip()]
if not num: print('EMPTY'); sys.exit(0)
D=tempfile.mkdtemp(prefix='bughunt-')
OTHER=re.compile(r'(\.(md|mdx|txt|rst|json|jsonl|lock|snap|svg|png|jpg|csv|map)$)|((^|/)(docs?|e2e|tests?|__tests__|__snapshots__|fixtures|perf)/)|(\.(test|spec)\.[a-z]+$)|((^|/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml)$)',re.I)
code=[];other=[]
for a,d,p in num:
    p=p.split(' => ')[-1].rstrip('}') if '=>' in p and '{' not in p else p
    (other if OTHER.search(p) or a=='-' else code).append((a,d,p))
names=[l for l in sh(cmd+['--name-only']).splitlines() if l.strip()]
codep=[n for n in names if not OTHER.search(n)]
otherp=[n for n in names if OTHER.search(n)]
if not codep: codep,otherp=names,[]
patch=sh(cmd+['--']+codep)
open(D+'/code.patch','w').write(patch)
q=' '.join(shlex.quote(c) for c in cmd)
stat=sh(cmd+['--stat','--']+otherp) if otherp else ''
open(D+'/other.txt','w').write((f"Docs, tests and data files the change also touches. Print one with: {q} -- <path>\n\n{stat}") if otherp else "The change touches no docs, tests or data files.\n")
# which side is on disk
rng=next((c for c in cmd if '..' in c),None)
base='HEAD'; tree=True; right=None
if rng:
    l,r=re.split(r'\.\.\.?',rng,1); right=r or 'HEAD'; base=l or 'HEAD'
    if '...' in rng: base=sh(['git','merge-base',l or 'HEAD',right]).strip() or base
    tree=sh(['git','rev-parse',right]).strip()==sh(['git','rev-parse','HEAD']).strip()
else:
    revs=[c for c in cmd[2:] if not c.startswith('-')]
    if revs: base=revs[0]
where=("The working tree holds the changed code: read files straight from disk." if tree else
       f"The working tree is on another version. Read the changed code with `git show {right}:<path>` and leave the tree as it is.")
where+=f" The version before the change: `git show {base[:12]}:<path>`."
ANG={
'state':('state lifecycle',"List every piece of state the change adds, moves or reads: component and module state, refs, caches, stored records, ids kept for later, flags such as open, adding or editing, subscriptions, timers, async work in flight. Walk each one through the whole life of the thing it describes: created, changed, removed, removed and then added back with the same identity, reset, opened a second time, hidden while still mounted, unmounted or closed while work is still running. Hunt for state that outlives its owner, points at something that is gone, returns stale, is reset by one screen and left set by another, and for results that arrive after their consumer has left."),
'steps':('skipped steps and lost guarantees',"First, list every action the change touches: each save, delete, toggle, tick, submit, start, navigation or state transition. For each one, find every entry point that performs it: each button, shortcut, handler, screen, route and caller, and each one the change adds or relocates. Compare every entry point with the main one step by step: validation, side effects, follow-up steps, resets, cleanup. Hunt for the entry point that skips a step the main one runs.\n\nSecond, list every piece of work the change moved, wrapped, deferred, batched or deleted. For each one, name what its old place and time guaranteed: it ran before the next line, inside its caller's error handling, before anything else read or wrote the same data, while its component stayed mounted, before the page could go away, at every screen size. Then find the code outside the diff that leaned on that guarantee: error boundaries and catch blocks, other readers and writers of the same storage or state, the code that runs right after the caller returns, unload and visibility handlers. Hunt for the failure that no longer reaches its handler, the reader or writer that now runs in the wrong order, and the work that is dropped when its host goes away."),
'values':('values at the edges',"List every condition, guard, comparison and calculation the change adds or alters. Put concrete values through each one: zero, one, the smallest step, an empty collection, a missing value, a value the app filled in by itself, the exact boundary, the maximum, a duplicate. Follow each value into the code downstream and compare what the guard lets through with what that code accepts. Hunt for an option offered that the code behind it refuses, a check that passes vacuously on nothing, a check that counts defaults as the user's own input, two sites that disagree on units or rounding, and plain slips: an inverted condition, the wrong variable, an off-by-one."),
}
places={}
cur=None
for l in patch.splitlines():
    if l.startswith('+++ b/'): cur=l[6:]; places.setdefault(cur,[])
    elif l.startswith('@@') and cur:
        ctx=l.split('@@',2)[2].strip()[:70]
        if ctx and ctx not in places[cur]: places[cur].append(ctx)
ground='\n'.join(f"- {f}"+(': '+' | '.join(c[:6]) if c else '') for f,c in list(places.items())[:60])
big=len(patch)>=50000
if big:   # a large diff: each hunter's context is the cost, so two hunters share the three leads
    ANG={'state':ANG['state'],'steps':('skipped steps, lost guarantees and values at the edges',ANG['steps'][1]+"\n\nThird, the values. "+ANG['values'][1])}
turns=14 if len(patch)<20000 else 12 if not big else 10
tpl=open(KIT+'/hunter.md').read().replace('{{GROUND}}',ground).replace('{{TURNS}}',str(turns))
for k,(name,lead) in ANG.items():
    open(f'{D}/hunt-{k}.md','w').write(tpl.replace('{{ANGLE}}',name).replace('{{LEADS}}',lead).replace('{{D}}',D).replace('{{SPEC}}',spec).replace('{{WHERE}}',where).replace('{{OUT}}',f'{D}/h-{k}.json').replace('{{DIFF}}',q))
open(D+'/meta.txt','w').write('\n'.join([spec,q,where]))
print(f"D={D}")
print(f"changed files: {len(names)} ({len(codep)} source, {len(otherp)} docs/tests/data); source diff {len(patch)//1000} KB")
print("hunters: "+', '.join(f"{k} = {v[0]}" for k,v in ANG.items()))
