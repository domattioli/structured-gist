import sys
S='/tmp/claude-0/s/571407015101/scratchpad/qualifier'; sys.path.insert(0,S)
import recall as R
q=R.q
from pairs import pairs
P=[(i,s.read_text(encoding='utf-8'),r.read_text(encoding='utf-8')) for i,s,r in pairs()]
def drops():
    out={}
    for i,s,r in P:
        for f in q.check_text(s,r):
            if f.outcome=='dropped': out[(i.split('/')[1] if i.startswith('q') and 0 else i,f.lineno,f.family,f.qualifier,f.clause)]=f.node
    return out
base=None
nodes0=q._nodes
def noleaf(o): return [n._replace(states=True) for n in nodes0(o)]
for name,c,e,nl in [("base",.66,.5,0),("cov.6",.6,.5,0),("echo.4",.66,.4,0),("cov.75",.75,.5,0),("loose",.6,.4,0)]:
    q._MIN_COVERAGE,q._MIN_ECHO=c,e; q._nodes=noleaf if nl else nodes0
    d=drops(); print('#####',name,len(d),sum(k[0].startswith('qmsum') for k in d),R.run()[1:])
    if base is None: base=d; show=d
    else: show={k:v for k,v in d.items() if k not in base}
    for k,v in show.items(): print(k[0],k[1],k[2]+'/'+k[3],'\n   S:',k[4][:220],'\n   O:',v[:260])
