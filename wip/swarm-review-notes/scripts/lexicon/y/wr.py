import sys,re,collections
sys.argv=[sys.argv[0],sys.argv[1]]
src=open(sys.argv[1]+"/stack.py").read().split("steps=[")[0]; exec(src)
from pathlib import Path
extra=collections.Counter(); ex=[]; spans=0; badspan=[]; lonely=[]; longest=[]
for p in files:
    t=p.read_text("utf-8",errors="replace"); x=recs(V["span"],t); y=recs(V["wrap"],t); z=recs(V["bare"],t)
    cx=collections.Counter(norm(r["claim"]) for r in x); pre=[c for c in cx]
    for r in y:
        c=norm(r["claim"])
        if cx[c]>0: cx[c]-=1; continue
        h=next((q for q in pre if c.startswith(q) and cx[q]>0),None)
        if h: cx[h]-=1; extra["joined"]+=1; 
        else: extra["other",cat(p)]+=1; ex.append((cat(p),str(p.relative_to(R))[-60:],c[:130]))
    for r in z:
        sp=r["source_span"]; spans+=1
        if t[sp["start"]:sp["end"]]!=sp["text"] or norm(re.sub(r"[*`]","",sp["text"]))!=norm(re.sub(r"[*`]","",r["claim"])): badspan.append((str(p.relative_to(R))[-60:],r["claim"][:60],sp["text"][:60]))
    # one word attributes that vanish and have no child at all
    nodes=V["bare"]._parse_nodes(t)
    for i,(d,f,tx,a,b) in enumerate(nodes):
        w=tx.strip("* ")
        if f=="attr" and len(w.split())<2 and (i+1==len(nodes) or nodes[i+1][0]<=d): lonely.append((cat(p),str(p.relative_to(R))[-70:],tx))
    for r in z:
        if len(r["claim"])>1200: longest.append((str(p.relative_to(R))[-70:],len(r["claim"]),r["claim"][:80]))
print(extra); print("other new, distinct",len({e[2] for e in ex})); 
import random; random.Random(3).shuffle(ex)
for e in ex[:22]: print("  ",e)
print("spans",spans,"bad",len(badspan),badspan[:5]); print("childless one-word attributes",len(lonely),collections.Counter((l[0],l[2]) for l in lonely).most_common(15)); print("very long",len(longest),longest[:5])
