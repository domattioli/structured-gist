import sys, collections, time
sys.path.insert(0,'/tmp/claude-0/s/571407015101/scratchpad/claims/qr/a')
sys.path.insert(0,'/home/user/structured-gist/.claude/worktrees/agent-a53ef4c02e424451a/skills/structured-gist/tests')
sys.argv=[sys.argv[0]]+sys.argv[1:]
flt=sys.argv[1] if len(sys.argv)>1 else ''
sys.argv=sys.argv[:1]
from pairs import pairs
import qualifier_check as q
tot=collections.Counter(); t=time.time(); n=0
for i,s,r in pairs():
    if flt and flt not in i: continue
    n+=1
    for f in q.check_text(s.read_text(encoding='utf-8'), r.read_text(encoding='utf-8')):
        tot[(f.family,f.outcome)]+=1
        if f.outcome=='dropped':
            print(f'[{i}:{f.lineno}] {f.family}/{f.qualifier}\n   S: {f.clause}\n   O: {f.node}')
print(n,'pairs',round(time.time()-t,1),'s'); 
for k,v in sorted(tot.items()): print(k,v)
