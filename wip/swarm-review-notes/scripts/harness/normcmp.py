# compare old and new tokenize() on every text file and on every single line of the external-validation tree and the suite
import sys,glob,os
sys.path[:0]=[sys.argv[1],"scoring"]
import text_norm_old as o, text_norm as n
files=[f for f in glob.glob("**/*",recursive=True) if f.endswith((".md",".txt",".json")) and os.path.isfile(f)]
whole=lines=0; bad=[]
for f in files:
    t=open(f,encoding="utf-8").read(); whole+=1
    if "/renderings/" in f or f.endswith((".md",".txt")):
        if o.tokenize(t)!=n.tokenize(t): bad.append(f)
    for l in t.splitlines():
        lines+=1
        if len(l)<20000 and o.tokenize(l)!=n.tokenize(l): bad.append((f,l[:160]))
print(whole,"files",lines,"lines; different:",len(bad))
for b in bad[:25]: print(b)
