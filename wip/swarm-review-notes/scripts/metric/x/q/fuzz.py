# reference model: a sibling set's enumerator markers are consistent if there is ONE reading
# (all letters or all romans) for every marker. New verdict must report every set with no such reading.
import importlib.util, random, collections, string
def load(p,n):
    s=importlib.util.spec_from_file_location(n,p); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
T='skills/structured-gist/tests/lint_outline.py'
old=load(f'dev/{T}','old'); new=load(f'letter/{T}','new')
R=['I','II','III','IV','V','VI','VII','VIII','IX','X']; U=string.ascii_uppercase
rnd=random.Random(3)
def seq(up):
    k=rnd.random()
    if k<.35: a=rnd.randrange(0,20); s=list(U[a:a+rnd.randint(1,12)])
    elif k<.6: s=R[:rnd.randint(1,10)]
    elif k<.8: a=rnd.randrange(0,20); s=list(U[a:a+rnd.randint(1,5)])+R[:rnd.randint(1,4)]
    else: s=[rnd.choice(list(U)+R) for _ in range(rnd.randint(1,6))]
    return [x if up else x.lower() for x in s]
def reading(ms):
    ms=[m.upper() for m in ms]
    L=all(len(m)==1 for m in ms); Ro=all(m in R for m in ms)
    return L or Ro
c=collections.Counter(); ex={}
for _ in range(20000):
    lines=[];sets=[]
    for _c in range(rnd.randint(1,2)):
        lines.append('- Top')
        s1=seq(True); g1=(len(lines)-1,[]); sets.append(g1)
        for m in s1:
            lines.append(f'    {m}. item'); g1[1].append((len(lines),m))
            if rnd.random()<.15:
                g2=(len(lines)-1,[]); sets.append(g2)
                for q in seq(False):
                    lines.append(f'        {q}. item'); g2[1].append((len(lines),q))
    t='\n'.join(lines)
    o={v[0] for v in old.lint_text(t) if v[1]=='R6'}; n={v[0] for v in new.lint_text(t) if v[1]=='R6'}
    for _,g in sets:
        if not g: continue
        nos={x for x,_ in g}; ms=[m for _,m in g]
        good=reading(ms); fo=bool(nos&o); fn=bool(nos&n)
        key=('consistent' if good else 'mixed', 'old R6' if fo else 'old ok','new R6' if fn else 'new ok')
        c[key]+=1; ex.setdefault(key,[]); 
        if len(ex[key])<6 or (len(ms)<len(ex[key][-1])): ex[key].append(ms)
for k,v in sorted(c.items()): print(k,v,sorted(ex[k],key=len)[:5])
