import sys; sys.path[:0]=[sys.argv[1],'/tmp/claude-0/s/571407015101/scratchpad/claims/qr']
from pairs import *; import qualifier_check as Q
from lint_outline import lint_text
for nm,P in(('FAITHFUL',FAITHFUL),('DROPPED',DROPPED)):
    n=0
    for i,w,s,ol in P:
        assert not [v for v in lint_text(ol)] or print(i,lint_text(ol))
        F=Q.check_text(s,ol); d=[f for f in F if f.outcome=='dropped']; n+=bool(d)
        flag='' if bool(d)==(nm=='DROPPED') else ('  <-- FALSE' if d else '  <-- MISS')
        print(i,w,[(f.outcome,f.qualifier,f.node[:50]) for f in F],flag)
    print(nm,'flagged',n,'of',len(P))
