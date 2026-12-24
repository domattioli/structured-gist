import sys,json,collections; sys.path.insert(0,sys.argv[1]+'/skills/structured-gist/scripts')
import kg,kg_render as K,random,diffgraph as D,lint_outline as L
g={'schema':'nested-notes-kg/v1','source_id':'s','nodes':[
 {'id':'c1','type':'concept','text':'Cache'},{'id':'a1','type':'attribute','text':'Use'},{'id':'x1','type':'explanation','text':'long lead text '*14},
 {'id':'c2','type':'concept','text':'Four stages'},{'id':'c3','type':'concept','text':'Disk'},{'id':'c4','type':'concept','text':'Queue'}],
 'edges':[{'from':'c1','to':'a1','type':'has-attribute'},{'from':'a1','to':'x1','type':'explains'}]}
try: K.render(g)
except kg.GraphError as e: print('want c2:',e)
# random: exactly one bad node, is it the named one?
r=random.Random(3); C=collections.Counter(); bad=None
for i in range(1500):
    g=D.gen(r)
    for n in g['nodes']: n['text']=n['text'].replace(';',',').replace('Why','alpha')
    try: K.render(g,'deep')
    except kg.GraphError: C['skip']+=1; continue
    cand=[n for n in g['nodes'] if n['type'] in('concept','attribute','explanation')]; v=r.choice(cand)
    v['text']={'concept':'Four stages','attribute':'Why it fails','explanation':v['text']+'; two facts here; three facts here'}[v['type']]
    try: K.render(g,'deep'); C['no error']+=1
    except kg.GraphError as e:
        k='right' if e.node==v['id'] and e.err=='ERR_TEXT_RULE' else f'wrong {e.err}'
        C[k]+=1
        if 'wrong' in k and not bad: bad=(v,str(e))
print(C,bad)
