import sys,time,importlib.util,random,re,unicodedata
def load(n,p):
    s=importlib.util.spec_from_file_location(n,p); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
O=load("o",sys.argv[1]); N=load("n",sys.argv[2])
print("== timing (s): size, old, new")
gens={"unclosed **a":lambda n:"**a "*n,"stars run":lambda n:"*"*n,"** only spaced":lambda n:"** "*n,"*a no close":lambda n:"*a "*n,"one ** then text":lambda n:"**"+"a "*n,"x**x":lambda n:"x**x"*n,"backticks":lambda n:"`"*n+"a","`a":lambda n:"`a "*n,"~~a":lambda n:"~~a "*n,"~~ many single":lambda n:"~~a~"*n,"* a":lambda n:"* a "*n,"(*a ":lambda n:"(*a "*n,"spaces":lambda n:" "*n,"**a **":lambda n:"**a **"*n, "\\*":lambda n:"\\*"*n,"***a ":lambda n:"***a "*n,"* + spaces":lambda n:"*a"+" "*n}
for k,g in gens.items():
    row=[]
    for n in (5000,20000):
        t=g(n); r=[]
        for m in(O,N):
            a=time.time(); m.normalize(t); r.append(round(time.time()-a,2))
        row.append((len(t),*r))
        if max(r)>4: break
    print(f"{k:18}",row)
print("== cases: input | old | new")
for t in ["**bold","*it","**a** b**","**a *b** c*","*a **b** c*","***x***","**a*b**","**a***","`a*b` and *c*","`**x**`","``a`b``","`a` * `b`","*`code`*","**`code`**","*a*b","a*b*","pre*fix*ed","**pre**fix","*a*,*b*","_x_ *y*_","2**3 and 4**5","2 ** 3 ** 4","a **b ** c** d","**a**b**c**","*a\n\nb*","**a\n\nb**","- **A:** x\n- **B:** y","**Note:**text","*“q”*","cafe\u0301","e\u0301*x*","*x*\u0301","\u0301*x*","ﬁ ½ ①","\u212b","\x02 raw","a\x02b\x03c",r"\**a**",r"\\*a*",r"*a\*b*",r"**a\*\*b**","~~a~b~~","`~~`x~~y~~","*a* *b* **c**","****","** **","* *","**a**.","*\u00e9t\u00e9*","\u4e2d*\u6587*\u4e2d","\u4e2d\u6587**\u7c97**\u5b57","word*emph*","f(*a*)","*a*s","**bold**s","* a\n* *b*\n* c","a*b and c*d","*b and c*d","5*3*2 (*x*)"]:
    o,n=O.normalize(t),N.normalize(t)
    print(("!= " if o!=n else "   ")+ascii(t),"|",ascii(o),"|",ascii(n), "" if N.normalize(n)==n else "| NOT IDEMPOTENT "+ascii(N.normalize(n)))
