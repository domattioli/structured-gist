import sys,io,json,contextlib,itertools,shutil,traceback,socket,urllib.error,http.client
from pathlib import Path
def nonet(*a,**k): raise OSError("NETWORK BLOCKED IN TEST")
socket.create_connection=nonet; socket.socket.connect=nonet
S=Path(sys.argv[1]); sys.path.insert(0,sys.argv[2]); sys.path=[p for p in sys.path if p!=""]
import tools.zenodo_deposit as zd, tools.check_zenodo_concept as zc
REC=zc.CONCEPT_RECID; DOI=zc.CONCEPT_DOI; TOK="tokTOKtok1234567890secret"
PARENT={"id":1,"conceptrecid":REC,"conceptdoi":DOI,"metadata":{"version":"0.11.0"}}
D="https://zenodo.org/api/deposit/depositions/99"
class A:
    def __init__(s,t,fail=None,mod=None): s.t=t; s.calls=[]; s.fail=fail; s.mod=mod or {}
    def call(s,m,u,body=None,raw=False):
        s.calls.append((m,u.rsplit("/",2)[-1] if "bucket" not in u else "bucket/"+u.rsplit("/",1)[-1]))
        if s.fail and s.fail[0](m,u): raise s.fail[1]
        if u.endswith("newversion"): return s.mod.get("nv",{"links":{"latest_draft":D}})
        if m=="GET": return s.mod.get("draft",{"id":99,"conceptrecid":REC,"files":[{"id":"a","filename":"old.whl"}],"links":{"bucket":"https://zenodo.org/bucket"}})
        if u.endswith("publish"): return s.mod.get("pub",{"id":99,"conceptdoi":DOI,"links":{"html":"https://zenodo.org/r/99"}})
        return {}
def run(ver,dist,zj=None,fetch=None,tok=TOK,fail=None,mod=None):
    zjp=S/"z.json"; zjp.write_text(json.dumps(zj if zj is not None else {"version":ver.lstrip("v"),"title":"t"}))
    apis=[]
    def fac(t): apis.append(A(t,fail,mod)); return apis[-1]
    fetch=fetch or (lambda p:[PARENT] if p["q"].startswith("concept") else [])
    o,e=io.StringIO(),io.StringIO(); 
    with contextlib.redirect_stdout(o),contextlib.redirect_stderr(e):
        try: rc=zd.main([ver,"--dist",str(dist),"--zenodo-json",str(zjp)],api_factory=fac,fetch=fetch,env={"ZENODO_TOKEN":tok})
        except BaseException as x: rc="EXC "+type(x).__name__; traceback.print_exc(file=e)
    calls=[c for a in apis for c in a.calls]; leak=[k for k in (TOK,tok.strip()) if len(k)>7 and k in o.getvalue()+e.getvalue()]
    return rc,calls,(e.getvalue().strip().splitlines() or [""])[-1][:260],"LEAK" if leak else ""
print("== real file names"); 
for d in sorted(S.glob("dist-*")):
    v=d.name[5:]; r=run("v"+v,d); print(v,r[0],"published" if any("publish" in c[1] for c in r[1]) else "no publish",r[2][:170])
print("== refusals: any write?"); G=S/"dist-0.12.0"
def boom(p): raise RuntimeError("x")
cases={"empty dist":dict(dist=S/"empty"),"no dist":dict(dist=S/"nope"),"zenodo version":dict(zj={"version":"9"}),"zenodo no version":dict(zj={}),"zenodo list":dict(zj=[1]),"prev version files":dict(dist=S/"dist-0.13.0b1"),
"no parent":dict(fetch=lambda p:[]),"fetch err on latest":dict(fetch=lambda p:(boom(p) if p.get("size")==1 else [])),"parent other":dict(fetch=lambda p:[{**PARENT,"conceptrecid":"5","conceptdoi":"x"}] if p.get("size")==1 else []),
"parent no ids":dict(fetch=lambda p:[{"id":3}] if p.get("size")==1 else []),"parent int recid":dict(fetch=lambda p:[{**PARENT,"conceptrecid":int(REC)}] if p["q"].startswith("c") else []),
"stray":dict(fetch=lambda p:[{**PARENT,"conceptrecid":"5","conceptdoi":"x","metadata":{"version":"0.12.0"}}] if p["q"].startswith("title") else [PARENT]),
"exists":dict(fetch=lambda p:[{**PARENT,"metadata":{"version":"v0.12.0"}}]),"html hits":dict(fetch=lambda p:None),"dict hit str":dict(fetch=lambda p:["x"])}
(S/"empty").mkdir(exist_ok=True)
for n,k in cases.items(): k={**k}; d=k.pop("dist",G); r=run("v0.12.0",d,**k); print(n,"|",r[0],r[1],r[2],r[3])
print("== only sdist / only wheel"); 
for g in("*.whl","*.gz"):
    p=S/("one"+g[2:]); shutil.rmtree(p,ignore_errors=True); p.mkdir(); [shutil.copy(f,p) for f in G.glob(g)]; print(g,run("v0.12.0",p)[:1],[c for c in run("v0.12.0",p)[1] if "bucket" in c[1]])
z=S/"zero"; shutil.rmtree(z,ignore_errors=True); z.mkdir(); (z/"structured_gist-0.12.0.tar.gz").write_bytes(b""); print("zero byte file",run("v0.12.0",z)[0])
o=S/"other"; shutil.rmtree(o,ignore_errors=True); o.mkdir(); (o/"evil-0.12.0.tar.gz").write_bytes(b"x"); (o/"structured_gist-0.12.0.whl").mkdir(); print("other project same version",run("v0.12.0",o)[0])
print("== failure at each call"); 
steps={"newversion":lambda m,u:u.endswith("newversion"),"get":lambda m,u:m=="GET","delete":lambda m,u:m=="DELETE","upload":lambda m,u:"bucket" in u,"meta":lambda m,u:m=="PUT" and u==D,"publish":lambda m,u:u.endswith("publish")}
chain=RuntimeError("outer "+TOK); chain.__cause__=ValueError(TOK); chain.__context__=ValueError(TOK)
for n,f in steps.items():
    for x in (TimeoutError("timed out"),chain,urllib.error.URLError("bad "+TOK),KeyError(TOK)):
        r=run("v0.12.0",G,fail=(f,x)); print(n,type(x).__name__,r[0],r[2][:230],r[3])
print("KeyboardInterrupt",run("v0.12.0",G,fail=(steps["publish"],KeyboardInterrupt()))[0::2])
print("== odd replies"); 
for n,m in {"nv no links":{"nv":{}},"nv list":{"nv":[]},"draft other concept":{"draft":{"id":99,"conceptrecid":"7","files":[],"links":{}}},"draft no bucket":{"draft":{"files":[]}},"pub no doi":{"pub":{}},"pub other doi":{"pub":{"id":99,"conceptdoi":"10.5281/zenodo.1"}}}.items():
    r=run("v0.12.0",G,mod=m); print(n,r[0],[c[1] for c in r[1]][-2:],r[2],r[3])
print("== tokens")
for t in ["\u201c"+TOK+"\u201d",TOK+"\r\n","Bearer "+TOK,TOK[:10]+"\x1f"+TOK[10:],TOK[:10]+"\x00"+TOK[10:],"\ufeff"+TOK,"ab"]:
    api_used=[]
    zjp=S/"z.json"; zjp.write_text(json.dumps({"version":"0.12.0"})); o,e=io.StringIO(),io.StringIO()
    def uo(req,timeout=None):
        c=http.client.HTTPConnection("localhost"); c.putrequest("GET","/",skip_host=True); c.putheader("Authorization",req.get_header("Authorization")); raise urllib.error.HTTPError(req.full_url,401,"no",{},io.BytesIO(("denied "+req.get_header("Authorization")).encode()))
    import urllib.request; old=urllib.request.urlopen; urllib.request.urlopen=uo
    with contextlib.redirect_stdout(o),contextlib.redirect_stderr(e): rc=zd.main(["v0.12.0","--dist",str(G),"--zenodo-json",str(zjp)],fetch=lambda p:[PARENT] if p["q"].startswith("c") else [],env={"ZENODO_TOKEN":t})
    urllib.request.urlopen=old; txt=o.getvalue()+e.getvalue(); print(repr(t)[:22],rc,"LEAK" if TOK[:10] in txt or TOK[10:] in txt else "clean",txt.strip().splitlines()[-1][:120])
print("== paging")
class Stop(BaseException): pass
def ignores_page(n):
    c=itertools.count()
    def f(p):
        if next(c)>200: raise Stop("still paging after 200 requests")
        return [{**PARENT,"id":i,"metadata":{"version":f"1.{i}"}} for i in range(n)] if p["q"].startswith("concept") else []
    return f
for n in(24,25): 
    try: print("API ignores page,",n,"per page:",zc.check_once("0.12.0",ignores_page(n)))
    except Stop as x: print("API ignores page,",n,"per page: ENDLESS:",x)
def capped(p):
    R=[{**PARENT,"id":i,"metadata":{"version":f"1.{i}"}} for i in range(30)]
    if not p["q"].startswith("concept"): return []
    s=min(p["size"],10); g=p.get("page",1); return R[(g-1)*s:g*s]
print("server caps size at 10, version on page 3:",zc.check_once("1.29",capped))
