import json,subprocess,sys
S="/tmp/claude-0/s/571407015101/scratchpad/harness/"
def G(nodes,edges,**k): return {"schema":"nested-notes-kg/v1","source_id":"s","nodes":nodes,"edges":edges,**k}
def n(i,t,x,**k): return dict(id=i,type=t,text=x,**k)
def star(t,c,rank=lambda i:i+1): 
    return G([n("c","concept","Queue")]+[n(f"p{i}",t,f"step w{chr(97+i)}",**({"rank":rank(i)} if t=="ordered-part" else {})) for i in range(c)],[{"type":"composed-of","from":"c","to":f"p{i}"} for i in range(c)])
E=lambda t,a,b:{"type":t,"from":a,"to":b}
P={}
for c in (8,9,10,26): P[f"unordered {c}"]=star("unordered-part",c)
for c in (10,11,12): P[f"ordered {c}"]=star("ordered-part",c)
P["string ranks 1..3"]=star("ordered-part",3,lambda i:str(i+1))
P["float ranks"]=star("ordered-part",3,lambda i:i+.5)
P["NaN rank"]=star("ordered-part",2,lambda i:float("nan"))
P["no id, one node"]=G([dict(type="concept",text="Queue")],[])
P["float id"]=G([n(1.5,"concept","Queue")],[])
P["no source_id"]={"schema":"nested-notes-kg/v1","nodes":[n("c","concept","Queue")],"edges":[]}
P["double space in code"]=G([n("c","concept","Queue"),n("a","attribute","Command"),n("e","explanation","run `grep -F  x`")],[E("has-attribute","c","a"),E("explains","a","e")])
P["nbsp"]=G([n("c","concept","Queue"),n("a","attribute","10\u00a0MB limit")],[E("has-attribute","c","a")])
P["newline marker"]=G([n("c","concept","Queue"),n("a","attribute","Size\n- limit")],[E("has-attribute","c","a")])
P["newline then rule hit"]=G([n("c","concept","Queue"),n("a","attribute","Size\n▸ Why bad")],[E("has-attribute","c","a")])
P["because in attribute"]=G([n("c","concept","Queue"),n("a","attribute","slow because full")],[E("has-attribute","c","a")])
P["wrap then because"]=G([n("c","concept","Queue"),n("a","attribute","Size"),n("e","explanation","word "*30),n("b","attribute","slow because full")],[E("has-attribute","c","a"),E("explains","a","e"),E("has-attribute","c","b")])
P["expl+attr"]=G([n("c","concept","Queue"),n("a","attribute","Size"),n("e","explanation","holds the jobs")],[E("has-attribute","c","a"),E("explains","c","e")])
P["deep-only text rule"]=G([n("c","concept","Queue"),n("a","attribute","Size"),n("e","explanation","sum"),n("e2","explanation","a b; c d; e f"),n("p","unordered-part","one"),],[E("has-attribute","c","a"),E("composed-of","a","p"),E("explains","p","e"),E("explains","e","e2")])
P["edges null"]=G([n("c","concept","Queue")],None)
P["bool id"]=G([n(True,"concept","Queue")],[])
P["1 and '1' ids"]=G([n(1,"concept","Queue"),n("1","concept","Lease")],[])
P["empty"]=G([],[])
P["top list"]=[]
chain=1200; P["chain 1200"]=G([n("c","concept","Q")]+[n(f"e{i}","explanation","x") for i in range(chain)],[E("explains","c" if i==0 else f"e{i-1}",f"e{i}") for i in range(chain)])
import os
for name,g in P.items():
    json.dump(g,open(S+"k/x.json","w")); r=[]
    for t in ("dev","merge"):
        for a in (["--level","deep"],["--validate-only"]):
            p=subprocess.run([sys.executable,S+t+"/skills/structured-gist/scripts/kg_render.py",S+"k/x.json",*a],capture_output=True,text=True)
            r.append((p.returncode,(p.stderr or p.stdout).strip()))
    print("##",name)
    for lab,(rc,o) in zip(("dev render","dev valid","new render","new valid"),r): print("  ",lab,rc,repr(o[-150:] if rc==0 else o[:170]))
open(S+"k/bad.json","wb").write(b"\xff"); 
for t in ("dev","merge"): p=subprocess.run([sys.executable,S+t+"/skills/structured-gist/scripts/kg_render.py",S+"k/bad.json"],capture_output=True,text=True); print("bad utf8",t,p.returncode,p.stderr.strip()[:120])
