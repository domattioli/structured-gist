import sys,json,re,time
from pathlib import Path
S=Path(sys.argv[1]); sys.path.insert(0,str(S/"q/skills/structured-gist/render")); import claim_list as C
sys.path.insert(0,str(S/"q/skills/structured-gist/tests"))
import importlib.util; sp=importlib.util.spec_from_file_location("bare",S/"bare/skills/structured-gist/render/claim_list.py"); B=importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
R=S/"dev/skills/structured-gist"; pool=set()
for p in R.rglob("*.md"):
    if p.name=="source.md": continue
    try: o=B.render_claim_list(p.read_text("utf-8"))
    except Exception: continue
    pool|={json.loads(l)["claim"] for l in o.splitlines()}
print("pool",len(pool))
def show(name,rx,flt=lambda c:True,n=14):
    r=re.compile(rx); h=sorted(c for c in pool if r.search(c)); print(f"== {name}: {len(h)}")
    for c in h[:n]:
        m=r.search(c); print("  ",C.detect_polarity(c)[:3],C.detect_modality(c)[:4],"|",c[max(0,m.start()-60):m.end()+60])
show("no + digit",r"(?i)\bno\.?\s*#?\d")
show("n't modal",r"(?i)\b(should|must|need|might)n['’]t\b")
show("may",r"\bmay\b",n=40)
show("(not one/two words)",r"\(\s*not\s+\S+(?:\s+\S+)?\s*\)")
show(", not Xed",r",\s*not\s+\w+(?:ed|able|ible)\b",n=20)
lex=json.loads(Path("/home/user/structured-gist/.claude/worktrees/agent-af65aa181cc01372d/skills/structured-gist/benchmarks/semantic-compression/scoring/hedge_lexicon.json").read_text()) if len(sys.argv)<3 else json.loads(Path(sys.argv[2]).read_text())
miss=[]
def terms(o):
    if isinstance(o,dict):
        for k,v in o.items():
            if k.startswith("_") : continue
            if isinstance(v,dict) and isinstance(v.get("terms"),list): yield k,v.get("axis"),v["terms"]
            else: yield from terms(v)
for k,ax,ts in terms(lex):
    ms=[]
    for t in ts:
        frames=[f"It is {t} that the cache leaks",f"{t} a leak",f"The cache {t} leak",f"The leak is {t}",f"The cache {t} leaks"]
        if not any(C.detect_modality(f)==("epistemic_hedge" if ax=="epistemic" else "deontic_hedge") for f in frames): ms.append(t)
    print(k,ax,len(ts),"never detected:",ms)
for n in(1000,3000,9000):
    s=time.time(); C.detect_polarity("`"*n); print("backticks",n,round(time.time()-s,2))
