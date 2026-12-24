import sys,importlib.util,re,collections
from pathlib import Path
def load(n,p):
    s=importlib.util.spec_from_file_location(n,p); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
O=load("o",sys.argv[1]); N=load("n",sys.argv[2]); root=Path(sys.argv[3])
for s,k in [("Press the ` key.\n\n**Never** delete logs. Run `x`.","**Never** delete logs"),("Press the ` key.\n\n**Never** delete logs. Run `x`.","Never delete logs"),("Run:\n```\n**Never** delete logs\n```\n","**Never** delete logs"),("Run:\n```\n**Never** delete logs\n```\n","Never delete logs"),("Run:\n```\nx\n```\n**Never** delete logs. Use `y`.","Never delete logs"),("Rules `a`` b.\n**Never** delete logs. Use `y`.","Never delete logs")]:
    print(ascii(s)[:66].ljust(66),ascii(k).ljust(26),O.contains_contiguous(O.tokenize(k),O.tokenize(s)),N.contains_contiguous(N.tokenize(k),N.tokenize(s)))
V=load("v",sys.argv[2]); V._CODE_SPAN=re.compile(r"(?<!`)`([^`\n]+)`(?!`)")
by=collections.Counter(); bycat=collections.Counter(); g=collections.Counter(); left=[]
for p in root.rglob("*.md"):
    if p.stat().st_size>=400000: continue
    t=p.read_text("utf-8",errors="replace")
    if "*" not in t and "~" not in t: continue
    so,sn,sv=O.tokenize(t),N.tokenize(t),V.tokenize(t); fence=False
    for line in t.splitlines():
        if line.lstrip().startswith("```"): fence=not fence
        for cl in ([line]+[x for x in re.split(r"(?<=[.;:])\s+",line) if x!=line]):
            if "*" not in cl and "~" not in cl: continue
            a=O.contains_contiguous(O.tokenize(cl),so); b=N.contains_contiguous(N.tokenize(cl),sn); v=V.contains_contiguous(V.tokenize(cl),sv)
            g["old",a]+=1; g["new",b]+=1; g["bounded",v]+=1
            if a and not b:
                by[str(p.relative_to(root))]+=1; bycat["in fence" if fence else "outside fence", "cuts code span" if cl.count("`")%2 else "balanced", "fixed by bounded span" if v else "still miss"]+=1
                if not v: left.append(cl[:100])
print(g); print(by); print(bycat); print(left[:8])
