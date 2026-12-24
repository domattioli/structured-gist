import sys,random,json,hashlib; sys.path.insert(0,sys.argv[1]+'/skills/structured-gist/scripts'); import kg,kg_render as K
r=random.Random(1); out=[]
for i in range(1500):
    n=r.randint(3,9); ty=['concept','attribute','explanation','unordered-part','ordered-part']
    nodes=[dict(id=f'k{j}',type=r.choice(ty) if j else 'concept',text='word',rank=r.randint(1,4)) for j in range(n)]
    e={'attribute':'has-attribute','explanation':'explains','unordered-part':'composed-of','ordered-part':'composed-of'}
    tos=[x for x in nodes if x['type']!='concept' and r.random()<.8]; edges=[{'from':r.choice(nodes)['id'],'to':x['id'],'type':e[x['type']]} for x in tos]
    try: out.append(K.render(dict(schema='nested-notes-kg/v1',source_id='s',nodes=nodes,edges=edges)))
    except Exception as x: out.append(str(x))
print(hashlib.md5(json.dumps(out).encode()).hexdigest()[:8], len({o.split(' node')[0] for o in out if o.startswith('KG')}))
