"""Mutation recall: delete the qualifier from the outline node that keeps it; is the drop then reported?"""
import sys, re, collections
S='/tmp/claude-0/s/571407015101/scratchpad/claims/qr/a'
sys.path.insert(0,S); sys.path.insert(0,'/home/user/structured-gist/.claude/worktrees/agent-a53ef4c02e424451a/skills/structured-gist/tests')
verbose='-v' in sys.argv; sweep='-s' in sys.argv; sys.argv=sys.argv[:1]
from pairs import pairs
import qualifier_check as q
from lint_outline import _parse_outline
W={'negation':r"\b(?:does|do|did|is|are|was|were|has|have) not\b|\bdo not\b|\bnot\b|\bnever\b|\bno longer\b|\bno\b|\bwithout\b|\bneither\b|\bnor\b|n't\b",'restriction':r'\b(?:only|solely|exclusively)\b','possibility':r'\b(?:may|might)\b',
 'exception':r'(?:,\s*)?\b(?:unless|except|excluding|other than)\b[^;:.]*'}
P=[(i,s.read_text(encoding='utf-8'),r.read_text(encoding='utf-8')) for i,s,r in pairs() if not i.startswith('qmsum')]
def merged(out):
    out=q._normalize(out)
    f=re.findall(r'^```[^\n]*\n.*?^```',out,re.M|re.S)
    rows=[]
    for part in f or [out]:
        x=_parse_outline(part)
        if x: rows+=[row[4] for row in x[0]]
    return rows
M=[(i,s,merged(r)) for i,s,r in P]
wrap=lambda rows:'```text\n'+'\n'.join(rows)+'\n```'
def run(verbose=False):
    tot=collections.Counter(); hit=collections.Counter(); nat=0
    for i,src,rows in M:
        base=q.check_text(src,wrap(rows))
        nat+=sum(f.outcome=='dropped' for f in base)
        for k,f in enumerate(base):
            if f.outcome!='kept': continue
            idx=[j for j,l in enumerate(rows) if l.rstrip().endswith(f.node)]
            if not idx: continue
            j=idx[0]; mut=re.sub(W[f.family],'',rows[j],flags=re.I)
            if mut==rows[j]: continue
            mut=re.sub(r'(?<=\S) +',' ',mut)
            g=q.check_text(src,wrap(rows[:j]+[mut]+rows[j+1:]))[k]
            tot[f.family]+=1
            if g.outcome=='dropped': hit[f.family]+=1
            elif verbose: print(i,g.outcome,f.family,f.qualifier,'\n  S:',f.clause[:200],'\n  O:',mut.strip()[:200])
    return nat,dict(tot),dict(hit)
if __name__!="__main__": pass
elif sweep:
    for c in (.6,.67,.75):
        for e in (.3,.4,.5,.6):
            q._MIN_COVERAGE,q._MIN_ECHO=c,e
            print(c,e,run())
elif sys.argv[0].endswith('recall.py'): print(run(verbose))
