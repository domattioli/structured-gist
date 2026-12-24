import sys,json,importlib.util,re,collections
from pathlib import Path
S=Path(sys.argv[1]); sys.path.insert(0,str(S/"dev/skills/structured-gist/tests"))
def load(b):
    sp=importlib.util.spec_from_file_location("cl_"+b,S/b/"skills/structured-gist/render/claim_list.py"); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
V={b:load(b) for b in("dev","dup","span","wrap","bare","sch","cli")}
R=S/"dev/skills/structured-gist"; files=[p for p in sorted(R.rglob("*.md"))]; print("files",len(files))
norm=lambda s:" ".join(s.split())
def recs(m,t): return [json.loads(l) for l in m.render_claim_list(t).splitlines()]
def cat(p):
    r=str(p.relative_to(R)); return "rec" if "/renderings/" in r else "fix" if "fixtures" in r or r.startswith("examples") else "doc"
steps=[("dev","dup"),("dup","span"),("span","wrap"),("wrap","bare"),("dev","sch"),("dev","cli")]
for a,b in steps:
    ch=collections.Counter(); gone=[]; new=[]; err=0; dupn=0
    for p in files:
        t=p.read_text("utf-8",errors="replace")
        try: x=recs(V[a],t)
        except Exception as e: x=None
        try: y=recs(V[b],t)
        except Exception as e: err+=1; print("  ERR",b,p.name,type(e).__name__,str(e)[:100]); continue
        if x is None: print("  old err",p.name); continue
        if x!=y: ch[cat(p)]+=1
        cx,cy=collections.Counter(norm(r["claim"]) for r in x),collections.Counter(norm(r["claim"]) for r in y)
        for c,n in (cx-cy).items(): gone.append((cat(p),str(p.relative_to(R)),c,n,cy[c]))
        for c,n in (cy-cx).items(): new.append((cat(p),str(p.relative_to(R)),c,n))
    print(f"== {a} -> {b}: files changed {dict(ch)} err {err}; records gone {sum(g[3] for g in gone)} {dict(collections.Counter(g[0] for g in gone))}; new {sum(n[3] for n in new)} {dict(collections.Counter(n[0] for n in new))}")
    if (a,b)==("dev","dup"): print("  gone text entirely (no copy left):",[g for g in gone if g[4]==0][:5]); print("  block-mode recorded changed:",ch.get("rec",0))
    if (a,b)==("wrap","bare"):
        print("  distinct gone:",len({g[2] for g in gone}))
        for c,n in collections.Counter((g[0],g[2]) for g in gone).most_common(80): print("   ",n,c)
        print("  new",new[:5])
(S/"stack.done").write_text("x")
# dev -> bare: everything that disappears and is not a prefix of a joined claim
g2=collections.Counter(); ex=[]
for p in files:
    t=p.read_text("utf-8",errors="replace"); x=[norm(r["claim"]) for r in recs(V["dev"],t)]; y=[norm(r["claim"]) for r in recs(V["bare"],t)]; j="\n".join(y)
    for c in set(x)-set(y):
        k="part of a joined claim" if any(z.startswith(c) for z in y) else "gone"; g2[cat(p),k]+=1
        if k=="gone": ex.append((cat(p),str(p.relative_to(R))[-70:],c[:140]))
print("== dev -> bare",dict(g2)); 
for e in collections.Counter((e[0],e[2]) for e in ex).most_common(70): print("  ",e)
