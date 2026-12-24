import sys, io, urllib.error, contextlib; from unittest import mock
sys.path.insert(0, sys.argv[1]); sys.path.insert(0, sys.argv[1]+"/tests")
import test_zenodo_deposit as t; from tools import check_zenodo_concept as z, zenodo_deposit as zd
rec=lambda n:{"id":n,"metadata":{"version":f"1.{n}.0"},"conceptrecid":z.CONCEPT_RECID,"conceptdoi":z.CONCEPT_DOI}
class Loop(Exception): pass
def ignoring(n):
    c=[0]
    def f(p):
        if not p["q"].startswith("conceptrecid:"): return []
        c[0]+=1
        if c[0]>500: raise Loop("500 requests")
        return [rec(i) for i in range(n)]
    return f
def capped(cap,total):
    def f(p):
        if not p["q"].startswith("conceptrecid:"): return []
        s=min(cap,p["size"]); k=p.get("page",1); return [rec(i) for i in range(total)][(k-1)*s:k*s]
    return f
def tryit(name,fn):
    try: print(name,"->",fn())
    except Exception as e: print(name,"->",type(e).__name__,str(e)[:160])
tryit("ignores page, 25 hits",lambda:z.check_once("9.9.9",ignoring(25)))
tryit("cap 10, version on page 3",lambda:z.check_once("1.25.0",capped(10,30)))
tok="ABCDEFGHIJKLMNOP1234567890"
def urlopen(req,timeout): raise urllib.error.HTTPError(req.full_url,401,"x",{},io.BytesIO(("e"*(300-len(tok)//2)+tok).encode()))
ws=t.Workspace(); e=io.StringIO()
with mock.patch("urllib.request.urlopen",urlopen), contextlib.redirect_stderr(e), contextlib.redirect_stdout(io.StringIO()): zd.main(ws.argv(),fetch=t.fetch_for([t.PARENT]),env={"ZENODO_TOKEN":tok})
print("token across cut ->",e.getvalue()[-60:].strip())
class NoLinks(t.FakeApi):
    def call(self,m,u,body=None,raw=False): return {} if u.endswith("newversion") else super().call(m,u,body,raw)
class Slow(t.FakeApi):
    def call(self,m,u,body=None,raw=False): raise TimeoutError("timed out")
for A in (NoLinks,Slow):
    e=io.StringIO()
    with contextlib.redirect_stderr(e), contextlib.redirect_stdout(io.StringIO()): zd.main(ws.argv(),api_factory=A,fetch=t.fetch_for([t.PARENT]),env={"ZENODO_TOKEN":tok})
    print(A.__name__,"->",e.getvalue().strip())
for tag,built in (("0.13.0-beta","0.13.0b0"),("0.12.0-post1","0.12.0.post1"),("0.12.0-1","0.12.0.post1"),("0.13.0.dev2","0.13.0.dev2"),("0.13.0-rc.1","0.13.0rc1")):
    w=t.Workspace(files=(f"structured_gist-{built}.tar.gz",f"structured_gist-{built}-py3-none-any.whl")); tryit(tag,lambda:len(zd.release_files(w.dist,tag)))
