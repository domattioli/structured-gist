"""jdiff.py TREE_A TREE_B : changed leaves of every lint-dependent published file."""
import json, sys, difflib
from pathlib import Path
B='skills/structured-gist/benchmarks/'; X=B+'semantic-compression/external-validation/evaluation/'
F=[B+'reports/comparison-v0.5.0b1.json',B+'semantic-compression/results/deterministic.json',B+'semantic-compression/results/combined.json']+[X+d+'/deterministic_scores.json' for d in('qasper','qmsum','hotpotqa')]+[X+'replication/hypothesis_results.json']
M=[B+'reports/comparison-v0.5.0b1.md',B+'semantic-compression/results/SCORES.md']
def leaves(x,p=''):
    if isinstance(x,dict):
        n=x.get('source_id') and f"{x['source_id']}/{x.get('mode','')}"
        for k,v in x.items(): yield from leaves(v,p+'.'+str(k))
    elif isinstance(x,list):
        if p.endswith('violations'): yield p,f'<{len(x)} items>'; return
        for i,v in enumerate(x):
            t=(v.get('source_id') or v.get('entry_id') or v.get('case_id') or i) if isinstance(v,dict) else i
            if isinstance(v,dict): t=f"{t}/{v.get('mode') or v.get('level') or ''}#{i}"
            yield from leaves(v,f'{p}[{t}]')
    else: yield p,x
a,b=map(Path,sys.argv[1:3])
for f in F:
    p,q=(dict(leaves(json.load(open(r/f,encoding='utf-8')))) for r in (a,b))
    ch=[(k,p.get(k,'-'),q.get(k,'-')) for k in sorted(set(p)|set(q)) if p.get(k)!=q.get(k) and not k.endswith('.path')]
    print(f.replace(B,''),len(ch),'changed')
    for k,o,n in ch[:40]: print('   ',k,':',str(o)[:90],'->',str(n)[:90])
for f in M:
    d=[l for l in difflib.unified_diff((a/f).read_text().split('\n'),(b/f).read_text().split('\n'),lineterm='',n=0) if l[:1] in '+-' and l[:3] not in('+++','---')]
    print(f.replace(B,''),len(d),'lines'); [print('   ',l[:230]) for l in d[:30]]
