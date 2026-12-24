import json,glob,collections
fs=collections.Counter(); rs=collections.Counter(); qs=collections.Counter(); hs=collections.Counter(); ell=[]
ids=collections.Counter(); w=collections.Counter()
for g in glob.glob("*/*/gold.json"):
    d=json.load(open(g))
    if "facts" not in d: print("nofacts",g); continue
    for f in d["facts"]: ids["f:"+f["id"][0]]+=1; w[f["weight"]]+=1
    for r in d["relations"]: ids["r:"+r["id"][0]]+=1
for j in glob.glob("*/*/judged/*.json"):
    d=json.load(open(j)); g=json.load(open(j.split("/judged")[0]+"/gold.json"))
    fi={f["id"] for f in g["facts"]}; ri={r["id"] for r in g["relations"]}; qi={q["id"] for q in g["questions"]}
    for l,v in d.items():
        if l not in("skim","standard","deep"): print("key",j,l); continue
        for k,x in v.get("facts",{}).items(): fs[x.get("status")]+=1; ell+= [(j,l,k)] if "…" in x.get("evidence","") else []
        for k,x in v.get("relations",{}).items(): rs[x.get("status")]+=1; ell+= [(j,l,k)] if "…" in x.get("evidence","") else []
        for k,x in v.get("questions",{}).items(): qs[x.get("verdict")]+=1
        for h in v.get("hallucinations",[]): hs[repr(h.get("source_supported","ABSENT"))]+=1
        a,b,c=fi^set(v.get("facts",{})),ri^set(v.get("relations",{})),qi^set(v.get("questions",{}))
        if a or b or c: print("id mismatch",j,l,a,b,c)
print(fs,rs,qs,hs,ids,w,ell[:5],len(ell))
