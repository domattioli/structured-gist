"""Claim-bearing node texts with wrapped lines joined: list of (file, text)."""
import sys
sys.path.insert(0,'/tmp/claude-0/s/571407015101/scratchpad/claims')
def merged(root):
    sys.path.insert(0,root+'/tests')
    import lint_outline as L
    from corpus import outlines
    seen=set(); out=[]
    for n,b in outlines(root):
        r=L._parse_outline(b)
        if not r: continue
        for _,d,f,t,_l in r[0]:
            if f in('arrow','uroman','ualpha','lroman','lalpha','attr') and t and t not in seen:
                seen.add(t); out.append((n,t))
    return out
