import sys,json,random,collections,re
import diffgraph as D
r=random.Random(int(sys.argv[1])); N=int(sys.argv[2]); mode=sys.argv[3]
ts=[D.T('dev'),D.T('stack')]; C=collections.Counter(); ex={}
code=lambda x: x[1].split(' node=')[0].replace('KG-REJECT ','') if x[0]!='ok' else 'ok'
N_=['a.','I.','i.','-','▸','↪','•','1.','v.','`x  y`','10\u00a0ms','(maybe)','a → b','why','two','because','so','that','/usr/local/share/very/long/path/name','``` ','e.g.','A.','x;','y:','—','\u200b','é','*bold*','"quoted']
def nasty(g):
    for n in g['nodes']:
        if r.random()<.25:
            w=n['text'].split(' '); w[r.randrange(len(w))]=r.choice(N_); n['text']=' '.join(w)
        if r.random()<.04: n['text']=n['text'].replace(' ',r.choice(['  ','\t','\n','\u00a0','\r\n']),1)
    return g
for i in range(N):
    g=D.gen(r)
    if mode=='nasty': g=nasty(g)
    [t(g) for t in ts]; a,b=[t.get() for t in ts]
    mx=collections.Counter((e['from'],next(n['type'] for n in g['nodes'] if n['id']==e['to'])) for e in g['edges'] if e['type']=='composed-of')
    big=max([v for (p,t),v in mx.items() if t=='ordered-part'] or [0]),max([v for (p,t),v in mx.items() if t=='unordered-part'] or [0])
    ws=any(' '.join(n['text'].split())!=n['text'] for n in g['nodes'])
    for lv in a:
        if a[lv]==b[lv]: C['identical',code(a[lv])]+=1; continue
        k=(code(a[lv]),code(b[lv]),f'ws={ws}' if a[lv][0]=='ok'==b[lv][0] else '', f'ordered>10={big[0]>10} unordered>8={big[1]>8}' if 'COUNT' in code(b[lv]) else '')
        C[k]+=1; ex.setdefault(k,(json.dumps(g),lv,a[lv][1],b[lv][1]))
for k,v in C.most_common(): print(v,k)
json.dump([[list(map(str,k)),*v] for k,v in ex.items()],open(f'ex-{mode}.json','w'))
