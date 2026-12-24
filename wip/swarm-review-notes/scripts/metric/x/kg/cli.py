import json,subprocess,sys,os
import diffgraph as D
def run(tree,g,*a,raw=None,env=None):
    p='/tmp/claude-0/s/571407015101/scratchpad/METRIC/x/kg/g.json'; open(p,'w').write(raw or json.dumps(g))
    r=subprocess.run(['python3',f'{tree}/skills/structured-gist/scripts/kg_render.py',p,*a],capture_output=True,text=True,env={**os.environ,**(env or {})}); return r.returncode,(r.stdout if r.returncode==0 else r.stderr).strip()[:130]
c={'id':'c','type':'concept','text':'Cache'}
def P(n,t): return dict(schema='nested-notes-kg/v1',source_id='s',nodes=[c]+[dict(id=f'p{i}',type=t,text='step',rank=i) for i in range(n)],edges=[{'from':'c','to':f'p{i}','type':'composed-of'} for i in range(n)])
E={'9 unordered':P(9,'unordered-part'),'11 ordered':P(11,'ordered-part'),'10 ordered':P(10,'ordered-part'),'surrogate':dict(schema='nested-notes-kg/v1',source_id='s',nodes=[{**c,'text':'a\ud800'}],edges=[]),
 'four stages':dict(schema='nested-notes-kg/v1',source_id='s',nodes=[{**c,'text':'Four stages'}],edges=[]),
 'deep-only overflow':dict(schema='nested-notes-kg/v1',source_id='s',nodes=[c,dict(id='a',type='attribute',text='A'),dict(id='x',type='explanation',text='sum'),dict(id='a2',type='attribute',text='z'*52)],edges=[{'from':'c','to':'a','type':'has-attribute'},{'from':'a','to':'x','type':'explains'},{'from':'x','to':'a2','type':'has-attribute'}])}
for k,g in E.items():
    for t in ('dev','stack'): print(k,t,'validate',run(t,g,'--validate-only'),'| standard',run(t,g),'| deep',run(t,g,'--level','deep'))
for w in ('32','40','120','auto','x',''): print('width',repr(w),[run(t,json.load(open('dev/skills/structured-gist/tests/fixtures/kg/canonical.json')),env={'STRUCTURED_GIST_WIDTH':w})[1][:60] for t in ('dev','stack')])
