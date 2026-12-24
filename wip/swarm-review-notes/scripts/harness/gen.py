import random, json, sys
W="cache queue worker token deploy index shard replica lease batch quota audit schema ledger probe rollout trace signal buffer owner".split()
def words(r,a,b): return " ".join(r.choice(W) for _ in range(r.randint(a,b)))
def gen(seed, dirty):
    r=random.Random(seed); nodes=[]; edges=[]; c=[0]
    def add(t,txt,**k):
        c[0]+=1; i=f"n{c[0]}"; nodes.append(dict(id=i,type=t,text=txt,**k)); return i
    def expl(): 
        t=words(r,4,30)
        if dirty and r.random()<.06: t=f"{words(r,2,4)}; {words(r,2,4)}; {words(r,2,4)}"
        if dirty and r.random()<.03: t=t.replace(" ","  ",1)
        return t
    def kids(p,ptype,d):
        if d>4: return
        mode=r.choice(["attr","part","none"]) if ptype!="attribute" else r.choice(["part","none"])
        if d==1 and mode=="none" : mode="attr" if ptype!="attribute" else "part"
        if ptype in("ordered-part","unordered-part") and mode=="part" and d!=2: mode="none"
        if mode=="attr":
            for _ in range(r.randint(1,4)):
                a=add("attribute",words(r,1,4)); edges.append({"type":"has-attribute","from":p,"to":a})
                if r.random()<.6: kids(a,"attribute",d+1)
        if mode=="part":
            t=r.choice(["ordered-part","unordered-part"]); n=r.choice([1,2,3,4,5]) if r.random()<.97 or not dirty else r.randint(9,12)
            for k in range(n):
                a=add(t,words(r,1,6),**({"rank":k+1} if t=="ordered-part" else {})); edges.append({"type":"composed-of","from":p,"to":a})
                if r.random()<.35: kids(a,t,d+1)
        nl=False
        for _ in range(r.choice([0,0,1,1,2])):
            a=add("explanation",expl()); edges.append({"type":"explains","from":p,"to":a})
            if not nl and r.random()<.25: nl=True; kids(a,"explanation",d+1)
    for _ in range(r.randint(1,3)):
        t=words(r,1,3)
        if dirty and r.random()<.04: t="Four "+words(r,1,1)
        p=add("concept",t); kids(p,"concept",1)
    if r.random()<.3: r.shuffle(edges)
    return {"schema":"nested-notes-kg/v1","source_id":f"s{seed}","nodes":nodes,"edges":edges}
