"""Recorded quote/text pairs: which ones match only with the new normaliser?"""
import sys,json,importlib.util
from pathlib import Path
Z=Path(sys.argv[1]); R=Path(".")
def L(v):
    s=importlib.util.spec_from_file_location(v,Z/f"tn_{v}.py"); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
O,N=L("a765e16"),L("f9b08d5"); pairs=[]
def add(kind,q,t):
    if isinstance(q,str) and q.strip(): pairs.append((kind,q,t))
def judged(kind,j,text):
    for k in ("facts","relations"):
        for i in (j.get(k) or {}).values():
            if isinstance(i,dict): add(kind,i.get("evidence"),text)
for tc in ("regression","pressure-tests"):
    for d in sorted((R/tc).iterdir()):
        if not (d/"gold.json").exists(): continue
        src=(d/"source.md").read_text(); g=json.loads((d/"gold.json").read_text())
        for k in ("facts","relations"):
            for i in g.get(k,[]): add("gold quote",i.get("source_quote"),src)
        for p in sorted((d/"judged").glob("*.json")) if (d/"judged").exists() else []:
            r=[x for x in d.rglob("*.md") if x.stem==p.stem and x.name!="source.md"]
            j=json.loads(p.read_text())
            for lv,b in j.items():
                if not isinstance(b,dict): continue
                for x in d.rglob(f"{lv}.md"):
                    if p.stem in x.parts: judged("evidence",b,x.read_text())
            for x in r: judged("evidence",j,x.read_text())
for ds in ("qmsum","qasper","hotpotqa"):
    E=R/"external-validation"
    for d in sorted((E/ds/"cases").iterdir()):
        src=(d/"source.md").read_text(); g=json.loads((d/"derived_gold.json").read_text())
        for k in ("facts","relations"):
            for i in g[k]: add("ext gold quote",i.get("source_quote"),src)
        p=E/"evaluation"/ds/"judgments"/f"{d.name}.json"
        if p.exists():
            j=json.loads(p.read_text())
            for lv in ("skim","standard","deep"):
                b=j.get(lv) or (j.get("levels") or {}).get(lv); f=E/"evaluation"/ds/"renderings"/d.name/f"{lv}.md"
                if isinstance(b,dict) and f.exists(): judged("ext evidence",b,f.read_text())
from collections import Counter
c=Counter(k for k,_,_ in pairs); print("pairs",dict(c)); cache={}
def tok(m,t):
    k=(m.__name__,t)
    if k not in cache: cache[k]=m.tokenize(t)
    return cache[k]
gain=lost=star=0
for k,q,t in pairs:
    o=O.contains_contiguous(tok(O,q),tok(O,t)); n=N.contains_contiguous(tok(N,q),tok(N,t)); star+="*" in q
    if n and not o: gain+=1; print("GAIN",k,repr(q[:150]))
    if o and not n: lost+=1; print("LOST",k,repr(q[:150]))
print("quotes with an asterisk",star,"gained",gain,"lost",lost)
