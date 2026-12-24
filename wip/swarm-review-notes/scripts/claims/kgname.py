"""every recorded graph, break one node at a time, compare named node"""
import sys,json,copy,pathlib,random
R=pathlib.Path(sys.argv[1]); sys.path[:0]=[str(R/'scripts'),str(R/'tests')]
import kg_render as K
ok=bad=0; other={}
for p in sorted(R.rglob('kg.json'))+sorted((R/'tests/fixtures/kg').glob('*.json')):
    try: g=K.load_graph(str(p)); K.render(g,'deep')
    except Exception: continue
    for i,n in enumerate(g['nodes']):
        for t in ({'explanation':['one; two; three']}.get(n['type']) or ({'attribute':['Why it fails'],'concept':['Four stages']}.get(n['type']) or [])):
            h=copy.deepcopy(g); h['nodes'][i]['text']=t
            try: K.render(h,'deep')
            except K.GraphError as e:
                s=str(e)
                if 'ERR_TEXT_RULE' in s or 'INTERNAL' in s:
                    if f'node={n["id"]} ' in s: ok+=1
                    else: bad+=1; bad<6 and print(p.parent.name,'want',n['id'],s[:100])
                else: other[s[:30]]=other.get(s[:30],0)+1
print('right',ok,'wrong',bad,other)
