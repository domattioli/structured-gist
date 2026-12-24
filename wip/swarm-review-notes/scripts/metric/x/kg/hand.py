import json,random,collections,copy
import diffgraph as D
ts=[D.T('dev'),D.T('stack')]
def both(g): [t(g) for t in ts]; return [t.get() for t in ts]
sh=lambda x: ('ok ' + repr(x[1][8:-4])[:150]) if x[0]=='ok' else x[1][:150]
def G(nodes,edges,**k): return {**dict(schema='nested-notes-kg/v1',source_id='s',nodes=nodes,edges=[dict(zip(('from','to','type'),e)) for e in edges]),**k}
c=dict(id='c',type='concept',text='Cache')
def P(ranks): return G([c]+[dict(id=f'p{i}',type='ordered-part',text=f'step {i}',rank=r) for i,r in enumerate(ranks)],[('c',f'p{i}','composed-of') for i in range(len(ranks))])
cases={
 'text ranks 1..3':P(['1','2','3']),'bool ranks':P([False,True]),'float ranks':P([1.5,0.5]),'neg':P([-1,-2]),'NaN':P([float('nan'),1,float('nan')]),'rank 1 and 1.0':P([1,1.0]),'big':P([10**400,1]),'1e999':P([float('inf'),1]),
 'no id single concept':G([dict(type='concept',text='Cache')],[]),'float id':G([dict(id=1.5,type='concept',text='Cache')],[]),'int id':G([dict(id=1,type='concept',text='Cache')],[]),'bool id+1':G([dict(id=1,type='concept',text='A'),dict(id=True,type='concept',text='B')],[]),'empty id':G([dict(id='',type='concept',text='Cache')],[]),
 'null text':G([dict(id='c',type='concept',text=None)],[]),'source_id null':G([c],[],source_id=None),'edge from null':G([c],[(None,'c','explains')]),'type null':G([dict(id='c',type=None,text='x')],[]),
 'surrogate':G([dict(id='c',type='concept',text='a\ud800')],[]),
 'fence text':G([c,dict(id='x',type='explanation',text='``` code'),dict(id='a',type='attribute',text='Use')],[('c','a','has-attribute'),('a','x','explains')]),
 'fence newline':G([c,dict(id='x',type='explanation',text='a\n```\nb'),dict(id='a',type='attribute',text='Use')],[('c','a','has-attribute'),('a','x','explains')]),
 'nonleaf+leaf+attr':G([c,dict(id='x1',type='explanation',text='leaf one'),dict(id='x2',type='explanation',text='summary here'),dict(id='q',type='attribute',text='Under'),dict(id='a1',type='attribute',text='One'),dict(id='a2',type='attribute',text='Two'),dict(id='a3',type='attribute',text='Three')],[('c','x1','explains'),('c','x2','explains'),('x2','q','has-attribute'),('c','a1','has-attribute'),('c','a2','has-attribute'),('c','a3','has-attribute')]),
 'expl under part w/ attr':G([c,dict(id='p',type='unordered-part',text='part'),dict(id='p2',type='unordered-part',text='part two'),dict(id='a',type='attribute',text='Prop'),dict(id='x',type='explanation',text='why it is')],[('c','p','composed-of'),('c','p2','composed-of'),('p','a','has-attribute'),('p','x','explains')]),
}
n=1200; deep=G([c]+[dict(id=f'x{i}',type='explanation',text='t') for i in range(n)],[('c','x0','explains')]+[(f'x{i}',f'x{i+1}','explains') for i in range(n-1)]); cases['1200 deep chain']=deep
for k,g in cases.items():
    a,b=both(g)
    print(f'[{k}]'); 
    for lv in (('deep','standard') if 'nonleaf' in k or 'part w' in k else ('deep',)): print('   ',lv,'dev  ',sh(a[lv])); print('   ',lv,'stack',sh(b[lv]))
# short-text fuzz
r=random.Random(5); T=['a.','I.','i.','-','▸','•','1.','v.','`x`','(maybe)','→','why','two','because','so','that','```','e.g.','x;','y:','—','–','\u200b','é','*b*','"q"','word','Why','How','and','2','#','>','|','…','\u2192','<b>','&amp;','since','three','(a','b)','[1]','?','fine?','Cache']
C=collections.Counter(); ex={}
code=lambda x: x[1].split(' node=')[0].replace('KG-REJECT ','') if x[0]!='ok' else x[0]
for i in range(6000):
    t=lambda m:' '.join(r.choice(T) for _ in range(r.randint(1,m)))
    g=G([dict(id='c',type='concept',text=t(2)),dict(id='a',type='attribute',text=t(3)),dict(id='x',type='explanation',text=t(16)),dict(id='p',type=r.choice(['ordered-part','unordered-part']),rank=1,text=t(5))],[('c','a','has-attribute'),('a','x','explains'),('a','p','composed-of')])
    for q in r.sample([0,1,3],r.choice([1,2,2])): g['nodes'][q]['text']='plain text'
    a,b=both(g); k=(code(a['deep']),code(b['deep']),a['deep']==b['deep']); C[k]+=1; ex.setdefault(k,(a['deep'][1],b['deep'][1]))
for k,v in C.most_common(): print(v,k)
for k,v in ex.items():
    if 'INTERNAL' in k[1] or 'crash' in k or (k[0]=='ok' and not k[2]): print(k,v)
