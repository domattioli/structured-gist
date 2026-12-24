import sys,re,collections
from recall import M,W,wrap,q
def why(claim,node,plain):
    """first reason the mutated node is not reported"""
    if not node.states: return 'A1 node is an attribute label'
    if len(set(claim.scope)|set(claim.subject))<2: return 'A2 one-word claim'
    label=node.clauses[0][1] if len(node.clauses[0][1])<=q._MAX_LABEL else frozenset()
    above=label|node.above; r=[]
    for k,(_,st) in enumerate(node.clauses):
        scope=set(claim.scope); wanted=scope|set(claim.subject)
        if not q._speaks(claim,st,above):
            head=st|above if claim.qualifier in('no','neither','nor') else st
            if len(st&scope)<q._MIN_SCOPE[claim.family]*len(scope): r.append((1,'A3 too few governed words in clause'))
            elif claim.family in('negation','possibility') and claim.scope[0] not in head: r.append((2,'A4 first governed word not in clause'))
            else: r.append((3,'A5 echo/short-claim guard'))
            continue
        around=[t for j,(t,_) in enumerate(node.clauses) if j==0 or abs(j-k)<=1]
        if q._carries(claim,' | '.join(around),node.here|node.above): r.append((5,'B1 class word elsewhere in same node')); continue
        if q._carries(claim,node.beside,node.here|node.above): r.append((5,'B2 class word in ancestor/child')); continue
        said=st|above; sh=said&wanted
        if any(f==claim.family and sh<said&o for f,o in plain): r.append((4,'D unqualified sibling clause explains it')); continue
        c=q._coverage(claim,said); r.append((6,'C other node carries it') if c>=q._MIN_COVERAGE else (3.5,'A6 coverage below .66'))
    return max(r)[1] if r else 'A0 empty'
if __name__=='__main__':
    C=collections.Counter(); ex=collections.defaultdict(list); tot=0; O=collections.Counter()
    for i,src,rows in M:
        claims,plain=q._read_source(src); base=q.check_text(src,wrap(rows))
        for k,f in enumerate(base):
            if f.outcome!='kept': continue
            idx=[j for j,l in enumerate(rows) if l.rstrip().endswith(f.node)]
            if not idx: continue
            j=idx[0]; mut=re.sub(W[f.family],'',rows[j],flags=re.I)
            if mut==rows[j]: continue
            mut=re.sub(r'(?<=\S) +',' ',mut); out=wrap(rows[:j]+[mut]+rows[j+1:]); g=q.check_text(src,out)[k]; tot+=1
            if g.outcome=='dropped': continue
            nodes=q._nodes(out)
            nd=nodes[j] if len(nodes)==len(rows) else None
            w=why(claims[k],nd,plain) if nd else 'X alignment'
            C[(w,f.family)]+=1; O[(w[:1],g.outcome)]+=1; ex[w].append((i,f.family,f.qualifier,f.clause[:170],mut.strip()[:170],g.outcome,nd and nd.beside[:90]))
    print(tot,sum(C.values())); T=collections.Counter()
    for (w,f),n in C.items(): T[w]+=n
    for w,n in T.most_common(): print(n,w,{f:m for (x,f),m in C.items() if x==w})
    print(O)
    for w in ex:
        print('==',w)
        for e in ex[w][:int(sys.argv[1]) if len(sys.argv)>1 else 4]: print('  ',*e[:3],e[5],'\n     S:',e[3],'\n     O:',e[4],'\n     B:',e[6])
