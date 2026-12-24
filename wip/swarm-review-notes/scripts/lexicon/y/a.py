import sys,re,collections
exec(open(sys.argv[1]+"/stack.py").read().split("steps=[")[0])
t=open(sys.argv[2]).read(); print("dev",[r["claim"][:50] for r in recs(V["dev"],t)][:5]); print("wrap",[r["claim"][:50] for r in recs(V["wrap"],t)][:5])
gone=collections.Counter(); unf=[]; fl=collections.Counter(); miss=collections.Counter()
import lint_outline as L
for p in files:
    t=p.read_text("utf-8",errors="replace"); a=recs(V["wrap"],t); b=recs(V["bare"],t); keep={(r["source_span"]["start"]) for r in b}; nodes=V["bare"]._parse_nodes(t)
    st={n[3]:i for i,n in enumerate(nodes)}
    for r in a:
        s=r["source_span"]["start"]
        if s not in keep:
            i=st[s]; kid=i+1<len(nodes) and nodes[i+1][0]>nodes[i][0]; gone[cat(p),"has child" if kid else "NO CHILD"]+=1
            if not kid: print("   childless gone:",str(p.relative_to(R))[-80:],r["claim"])
    ls,blk=L.extract_outline_from_text(t)
    if not blk and cat(p)!="doc":
        for r in b:
            if "\n" in r["source_span"]["text"]: unf.append((str(p.relative_to(R))[-60:],r["source_span"]["text"][-120:]))
print(gone); print("unfenced joined claims in rec/fix:",len(unf)); [print("  ",u) for u in unf[:12]]
