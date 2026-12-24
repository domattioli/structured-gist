import sys,random,collections,time
root=sys.argv[1]; sys.path[:0]=[root+'/scripts',root+'/tests']
import kg, kg_render as K, lint_outline as L
W='cache read write limit queue - a. i. V. → • tail: x; (one two three) `code` why how because four 3 **b** ▸ ↪ I. not 漢字 é "q" so that since http://x.y/z ``` 1. A. — e.g.'.split()
def text(r,n): return ' '.join(r.choice(W) if r.random()<.35 else r.choice(['cache','read','limit','queue','store','row','node']) for _ in range(r.randint(1,n)))
def graph(r):
    N=[];E=[];k=[0]
    def add(t,x,**kw): k[0]+=1; i=f'n{k[0]}'; N.append(dict(id=i,type=t,text=x,**kw)); return i
    def kids(p,pt,d):
        if d>5 or r.random()<.25*d: return
        mode=r.choice(['attr','ord','un','none'])
        if mode=='attr' and pt!='attribute':
            for _ in range(r.randint(1,4)): c=add('attribute',text(r,3)); E.append({'from':p,'to':c,'type':'has-attribute'}); kids(c,'attribute',d+1)
        elif mode in('ord','un'):
            ty='ordered-part' if mode=='ord' else 'unordered-part'
            m=r.randint(1,8 if mode=='un' else 10)
            for j in range(m):
                c=add(ty,text(r,5),**({'rank':m-j} if mode=='ord' else {})); E.append({'from':p,'to':c,'type':'composed-of'}); kids(c,ty,d+1) if r.random()<.3 else None
        for _ in range(r.choice([0,0,1,1,2])):
            c=add('explanation',text(r,25)); E.append({'from':p,'to':c,'type':'explains'})
            if r.random()<.15: kids(c,'explanation',d+1)
    for _ in range(r.randint(1,3)): kids(add('concept',text(r,2)),'concept',1)
    if r.random()<.3: r.shuffle(E)
    return {'schema':'nested-notes-kg/v1','source_id':'s','nodes':N,'edges':E}
C=collections.Counter(); ex={}; t=time.time(); seed=0
while time.time()-t<float(sys.argv[2]):
    seed+=1; r=random.Random(seed); g=graph(r)
    try: kg.validate_graph(g); K.validate_renderable(g)
    except kg.GraphError as e: C['reject '+e.err]+=1; continue
    for lv in('skim','standard','deep'):
        try: o=K.render(g,lv)
        except kg.GraphError as e: C[lv+' '+e.err+(' '+e.detail[-60:] if 'INTERNAL' in e.err else '')]+=1; ex.setdefault(e.err,(seed,str(e))); continue
        except Exception as e: C[lv+' CRASH '+type(e).__name__]+=1; ex.setdefault('crash',(seed,repr(e))); continue
        pr=K.prune(g,lv); P=L._parse_outline(o); got=sorted(x[3].replace('*','').replace('`','') for x in P[0]); want=sorted(' '.join(n['text'].split()).replace('*','').replace('`','') for n in pr['nodes'])
        C[lv+(' ok' if got==want else ' ROUNDTRIP')]+=1
        if got!=want: ex.setdefault('rt',(seed,[a for a in want if a not in got][:2],[a for a in got if a not in want][:2]))
for k,v in sorted(C.items()): print(v,k)
print(ex)
