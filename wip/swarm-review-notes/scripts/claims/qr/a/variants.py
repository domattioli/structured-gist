import sys,re,io,contextlib
sys.path[:0]=[sys.argv[1] if len(sys.argv)>1 else '.']
v=sys.argv[1]; sys.argv=['x']
import inspect,qualifier_check_loader as L
q=L.load(v)
import recall; recall.q=q
from pairs import pairs
from classify import re as _r
import runpy
sys.path.insert(0,'/tmp/claude-0/s/571407015101/scratchpad/claims/qr')
import pairs as P0
n=[];
for i,s,r in pairs():
    for f in q.check_text(s.read_text(encoding='utf-8'),r.read_text(encoding='utf-8')):
        if f.outcome=='dropped': n.append((i,f.family,f.qualifier,f.clause[:110],f.node[:110]))
_,tot,hit=recall.run()
ns={}
src=open('/tmp/claude-0/s/571407015101/scratchpad/claims/qr/pairs.py',encoding='utf-8').read(); exec(src,ns)
d=lambda s,o:any(f.outcome=='dropped' for f in q.check_text(s,o))
ff=[a[0] for a in ns['FAITHFUL'] if d(a[2],a[3])]; dd=[a[0] for a in ns['DROPPED'] if d(a[2],a[3])]
def hold(f):
    e={}
    with contextlib.redirect_stdout(io.StringIO()): exec(open(f,encoding='utf-8').read(),e)
    w=lambda o:'```text\n'+o+'\n```'
    return sum(d(s,w(o)) for s,o in e['B']),len(e['B']),sum(d(s,w(o)) for s,o in e['D']),len(e['D'])
print(f"{v:10s} recorded reports {len(n)} | planted {sum(hit.values())}/{sum(tot.values())} {hit} | mine FP {len(ff)}/15 {ff} hits {len(dd)}/15 | holdout2 {hold('holdout2.py')} holdout1 {hold('holdout.py')}")
base={('corpus/ff-release-checklist/direct','only'),('corpus/ff-team-conventions/kg','only'),('qasper/qasper-06/standard','only'),('qasper/qasper-10/standard','might'),('qmsum/qmsum-07/deep','may')}
for a in n:
    if (a[0],a[2]) not in base: print('   NEW',*a[:3],'\n      S:',a[3],'\n      O:',a[4])
