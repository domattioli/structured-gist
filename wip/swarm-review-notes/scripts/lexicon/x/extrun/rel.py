import sys,os,io,contextlib,socket
def nonet(*a,**k): raise OSError("blocked")
socket.create_connection=nonet; socket.socket.connect=nonet
S=sys.argv[1]; os.chdir(S+"/build"); sys.path.insert(0,S+"/build")
import tools.zenodo_deposit as zd, tools.check_zenodo_concept as zc
P={"id":1,"conceptrecid":zc.CONCEPT_RECID,"conceptdoi":zc.CONCEPT_DOI,"metadata":{"version":"0.11.0"}}
calls=[]
class A:
    def __init__(s,t):pass
    def call(s,m,u,body=None,raw=False):
        calls.append(m); 
        if u.endswith("newversion"): return {"links":{"latest_draft":"D"}}
        if m=="GET": return {"id":9,"conceptrecid":int(zc.CONCEPT_RECID),"files":[],"links":{"bucket":"B"}}
        return {"id":9,"conceptdoi":zc.CONCEPT_DOI,"links":{}} 
print("deposit as release.yml calls it:",zd.main(["v0.12.0","--dist",S+"/dist-0.12.0"],api_factory=A,fetch=lambda p:[P] if p["q"].startswith("c") else [],env={"ZENODO_TOKEN":"abcdefghijk"}),calls)
N={**P,"metadata":{"version":"0.12.0"}}; sl=[]
import inspect; print(inspect.signature(zc.main))
for f,n in((lambda p:[N],"found"),(lambda p:[],"missing")):
    print("check",n,zc.main(["v0.12.0","--attempts","10","--interval","30"],fetch=f,sleep=sl.append),len(sl))
