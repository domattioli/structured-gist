import sys,json,glob,importlib,random,os,time,io,collections
import multiprocessing as mp
def worker(tree,inq,outq):
    base=f'{tree}/skills/structured-gist'
    sys.path.insert(0,base+'/scripts'); os.environ.pop('STRUCTURED_GIST_WIDTH',None)
    import kg,kg_render,lint_outline
    assert tree in kg_render.__file__ and tree in lint_outline.__file__, (kg_render.__file__,lint_outline.__file__)
    for g in iter(inq.get,None):
        o={}
        for lv in ('skim','standard','deep'):
            try:
                t=kg_render.render(json.loads(g),lv); o[lv]=('ok',t)
            except kg.GraphError as e: o[lv]=('rej',str(e))
            except Exception as e: o[lv]=('crash',f'{type(e).__name__}: {e}')
        outq.put(o)
class T:
    def __init__(s,tree):
        s.i,s.o=mp.Queue(),mp.Queue(); s.p=mp.Process(target=worker,args=(tree,s.i,s.o),daemon=True); s.p.start()
    def __call__(s,g): s.i.put(json.dumps(g)); return s
    def get(s): return s.o.get(timeout=60)
W='alpha beta gamma delta epsilon zeta theta kappa lambda sigma omega cache disk queue shard token index write read flush'.split()
def words(r,a,b): return ' '.join(r.choice(W) for _ in range(r.randint(a,b)))
def gen(r):
    """Valid by the documented schema: tree, role rules, budgets, unique numeric ranks."""
    nodes=[];edges=[];n=[0]
    def new(t,text,**k):
        n[0]+=1; i=f'n{n[0]}'; nodes.append(dict(id=i,type=t,text=text,**k)); return i
    def parts(p,d,under_part):
        o=r.random()<.5; k=r.choice([1,2,3,4,8,9,10,11] if r.random()<.25 else [1,2,3,4])
        rk=r.sample(range(1,40),k)
        for j in range(k):
            c=new('ordered-part' if o else 'unordered-part',words(r,1,6),**({'rank':rk[j]} if o else {})); edges.append(dict(type='composed-of',**{'from':p,'to':c})); kids(c,d+1,'part')
    def kids(p,d,t):
        if d>=5 or r.random()<.35: return
        x=r.random()
        ex=[]
        if r.random()<.35:
            for j in range(r.choice([1,1,1,2])):
                txt=words(r,3,8) if r.random()<.7 else words(r,12,30)
                if r.random()<.06: txt+='; '+words(r,3,4)+'; '+words(r,3,4)
                ex.append(txt)
        def emit():
            nl=False
            for txt in ex:
                c=new('explanation',txt); edges.append(dict(type='explains',**{'from':p,'to':c}))
                if not nl and r.random()<.2: nl=True; kids(c,d+1,'explanation')
        first=r.random()<.5
        if first: emit()
        if x<.5 and t!='attribute':
            for j in range(r.randint(1,4)):
                txt=words(r,1,4)
                if r.random()<.02: txt='Why '+txt.split()[0]
                c=new('attribute',txt); edges.append(dict(type='has-attribute',**{'from':p,'to':c})); kids(c,d+1,'attribute')
        elif x<.9 and (t!='part' or d==1): parts(p,d,t=='part')
        if not first: emit()
    for _ in range(r.randint(1,4)):
        c=new('concept',words(r,1,3)); kids(c,0,'concept')
    if r.random()<.3: r.shuffle(edges)
    if r.random()<.05: nodes[r.randrange(len(nodes))]['text']=words(r,1,2).replace(' ','\n')
    return dict(schema='nested-notes-kg/v1',source_id='s',nodes=nodes,edges=edges)
if __name__=='__main__':
    trees=sys.argv[2:]; N=int(sys.argv[1]); ts=[T(t) for t in trees]
    def both(g): [t(g) for t in ts]; return [t.get() for t in ts]
    code=lambda x: x[1].split(' node=')[0].replace('KG-REJECT ','') if x[0]!='ok' else 'ok'
    print('== recorded + fixtures')
    for f in sorted(glob.glob('dev/skills/structured-gist/**/*.json',recursive=True)):
        try: g=json.load(open(f))
        except Exception: continue
        if not (isinstance(g,dict) and 'edges' in g and 'nodes' in g): continue
        a,b=both(g)
        s={lv:('same' if a[lv]==b[lv] else f'{code(a[lv])} -> {code(b[lv])}') for lv in a}
        name=f.split('structured-gist/',1)[1][-60:]
        if '/fixtures/' in f: 
            if set(s.values())!={'same'}: print('  fixture',name,s,b['deep'][1][:160])
        else: print('  ',name.split('/')[-2],{k:(v if v!='same' else 'same '+code(a[k])) for k,v in s.items()},'' if b['standard'][0]=='ok' else b['standard'][1][:170])
    print('== random',N); r=random.Random(7); C=collections.Counter(); ex={}; t0=time.time(); full=0
    for i in range(N):
        g=gen(r); a,b=both(g)
        for lv in a:
            k=(code(a[lv]),code(b[lv]),'identical' if a[lv]==b[lv] else 'DIFF')
            C[k]+=1; ex.setdefault(k,(g,lv,a[lv][1],b[lv][1]))
    for k,v in C.most_common(): print('  ',v,k)
    print(f'{time.time()-t0:.0f}s'); json.dump([[list(k),*v] for k,v in ex.items()],open('examples.json','w'))
