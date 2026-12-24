import sys,collections
exec(open(sys.argv[1]+"/stack.py").read().split("steps=[")[0])
c=collections.Counter(); ex=[]
for p in files:
    t=p.read_text("utf-8",errors="replace"); em={r["source_span"]["start"] for r in recs(V["bare"],t)}; blk=V["bare"].extract_outline_from_text(t)[1]
    for d,f,tx,a,b in V["bare"]._parse_nodes(t):
        if f in("attr",) and "\n" in t[a:b] and cat(p)=="rec" and not blk:
            c["emitted" if a in em else "nothing"]+=1
            if a not in em: ex.append(tx[:130])
print(c); [print("  ",e) for e in ex[:8]]
