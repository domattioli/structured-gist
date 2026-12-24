import sys,io,json; sys.path.insert(0,sys.argv[1])
import tools.check_zenodo_concept as c, tools.zenodo_deposit as z
def rec(i,v,con=c.CONCEPT_RECID): return {"id":i,"conceptrecid":con,"conceptdoi":"10.5281/zenodo."+con,"metadata":{"version":v}}
def server(rs,cap=25,ignore=False,none_id=False):
    def f(p):
        if "title" in p["q"]: return []
        s=min(cap,p["size"]); a=0 if ignore else (p["page"]-1)*s
        return rs[a:a+s]
    return f
def t(name,ver,f):
    try: r=c.check_once(ver,f)
    except Exception as e: r=f"{type(e).__name__}: {e}"
    print(f"{name:34}",r)
R=[rec(i,f"0.{i}.0") for i in range(1,61)]
t("60 records, find last","0.60.0",server(R)); t("cap 10","0.60.0",server(R,cap=10)); t("exact 25, missing","9.0",server(R[:25]))
t("ignores page, version on it","0.3.0",server(R[:5],ignore=True)); t("ignores page, missing","9.0",server(R[:5],ignore=True))
t("empty concept","9.0",server([]))
t("ids missing","9.0",server([{**r,"id":None} for r in R[:5]]))
t("beta spelled two ways","v0.13.0-beta",server([rec(1,"0.13.0b0")]))
t("overlap page (record added)","0.30.0",lambda p: [] if "title" in p["q"] else (R[:25] if p["page"]==1 else R[24:49] if p["page"]==2 else []))
class A:
    def __init__(s,fail): s.fail=fail; s.calls=[]
    def call(s,m,u,body=None,raw=False):
        s.calls.append((m,u)); 
        if s.fail=="timeout" and u.endswith("newversion"): raise TimeoutError("timed out")
        if s.fail=="nolinks" and u.endswith("newversion"): return {}
        raise RuntimeError("x")
