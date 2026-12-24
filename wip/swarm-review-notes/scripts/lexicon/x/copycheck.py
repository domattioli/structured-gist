import sys,importlib.util,re,random,unicodedata,collections
from pathlib import Path
def load(n,p):
    s=importlib.util.spec_from_file_location(n,p); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
O=load("o",sys.argv[1]); N=load("n",sys.argv[2]); root=Path(sys.argv[3])
files=[p for p in root.rglob("*.md") if p.stat().st_size<400000]
print("files",len(files)); c=collections.Counter(); ex=[]; diff=0; idem=[]
for p in files:
    t=p.read_text("utf-8",errors="replace")
    if "*" not in t and "~" not in t and unicodedata.is_normalized("NFC",t): continue
    c["files with markers"]+=1
    so,sn=O.tokenize(t),N.tokenize(t); diff+=so!=sn
    for line in t.splitlines():
        if not line.strip(): continue
        for cl in ([line] + [x for x in re.split(r"(?<=[.;:])\s+",line) if x!=line]):
            if "*" not in cl and "~" not in cl: continue
            a=O.contains_contiguous(O.tokenize(cl),so); b=N.contains_contiguous(N.tokenize(cl),sn); c[(a,b)]+=1
            if a and not b: ex.append((p.name,cl[:150]))
            n=N.normalize(cl)
            if N.normalize(n)!=n and len(idem)<6: idem.append(cl[:110])
print(dict(c),"files whose tokens changed",diff); print("OLD MATCH, NEW MISS:"); [print("  ",e) for e in ex[:25]]; print("not idempotent sample",idem)
print("== targeted: source, copy, old, new")
for s,k in [("The agents run.","The *agent*s run"),("Use LLMs here.","Use *LLM*s here"),("\u4e2d\u6587\u5b57 ok","\u4e2d*\u6587*\u5b57 ok"),("Use 2**3 and 4**5 now.","2**3"),("Call f(**kw) and g(**kw).","f(**kw)"),("Path C:\\\\*dir* here","\\dir here"),("Rate is 5*x and 6*y.","5*x"),("**Note:** keep *it*","Note: keep it"),("un*believ*able","unbelievable"),("Run `**x**` now","Run `**x**`"),("Run `a * b` and `c * d`","a * b"),("*Nature*2019 said","Nature2019 said"),("Use \u201c*x*\u201d now","\"x\" now"),("a*b","`a*b`"),("The **big**-ish *one*.","big-ish one"),("*a*\u2014*b*","a\u2014b"),("~~old~~ and ~5","old and ~5"),("```\nx = a * b\ny = c * d\n```","x = a * b"),("5\\*3 and 2\\*4","5*3")]:
    print(ascii(s)[:44].ljust(44),ascii(k)[:26].ljust(26),O.contains_contiguous(O.tokenize(k),O.tokenize(s)),N.contains_contiguous(N.tokenize(k),N.tokenize(s)))
