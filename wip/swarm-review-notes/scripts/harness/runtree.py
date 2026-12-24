import sys,json; tree,out,dirty,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
sys.path.insert(0,tree+"/skills/structured-gist/scripts"); sys.path.append("/tmp/claude-0/s/571407015101/scratchpad/harness")
import kg, kg_render as K, gen, lint_outline as L
cap=[None]; orig=K.lint_text
def spy(o,**k): cap[0]=o; return orig(o,**k)
K.lint_text=spy; norm=lambda s:" ".join(s.split())
res={}
for s in range(n):
    g=gen.gen(s,dirty); txt={x["id"]:norm(x["text"]) for x in g["nodes"]}
    for lv in ("skim","standard","deep"):
        cap[0]=None
        try: r=["ok",K.render(g,lv)]; r.append(len(orig(r[1])))
        except kg.GraphError as e:
            r=["err",e.err,str(e)]
            if e.err=="ERR_TEXT_RULE":
                p=L._parse_outline(cap[0])[0]; v=next(v for v in orig(cap[0]) if v[1] in K.TEXT_RULES); true=norm(p[v[0]-1][3]); r.append(true==txt[e.node]); 
        except Exception as e: r=["crash",type(e).__name__,str(e)]
        res[f"{s}/{lv}"]=r
json.dump(res,open(out,"w"))
