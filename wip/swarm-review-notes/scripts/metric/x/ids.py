import sys,json,glob,pathlib
R='tables/skills/structured-gist/benchmarks/semantic-compression/'
sys.path.insert(0,R+'scoring'); import findability as f
from collections import Counter
c=Counter()
for g in sorted(glob.glob(R+'*/*/gold.json')):
    gold=json.load(open(g)); F={x['id'] for x in gold['facts']}; L={x['id'] for x in gold.get('relations',[])}
    if F&L: print('COLLISION',g,F&L)
    rf=[x for x in F if x.startswith('r')]; 
    if rf or [x for x in L if not x.startswith('r')]: print(g.split('/')[-2],'r-facts',rf,'non-r relations',[x for x in L if not x.startswith('r')][:5])
    for q in gold.get('questions',[]):
        for u in q['fact_ids']:
            if u not in F|L: print('dangling',g,u)
            for j in glob.glob(g.replace('gold.json','judged/*.json')):
                d=json.load(open(j))
                for lv in f.LEVELS:
                    if lv in d:
                        k=f.resolve_kind(u,d[lv]); t='relation' if u in L else 'fact'
                        c[k==t]+=1
                        if k!=t: print('MISMATCH',j.split('semantic-compression/')[1],lv,u,k,'gold',t)
print(c)
