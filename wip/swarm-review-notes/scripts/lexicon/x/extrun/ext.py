import sys,json,time
from pathlib import Path
from multiprocessing import Pool
S=Path(sys.argv[1]); P="skills/structured-gist/benchmarks/semantic-compression"
def job(a):
    v,ds,case=a; import importlib
    root=S/v/P/"external-validation"
    for k in list(sys.modules):
        if getattr(sys.modules[k],"__file__",None) and str(S) in str(sys.modules[k].__file__) and k!="__main__": del sys.modules[k]
    sys.path[:]=[p for p in sys.path if str(S) not in p or p==str(S)]
    sys.path.insert(0,str(root/"evaluation"))
    import score_deterministic as sd
    assert str(root) in sd.__file__ and str(S/v) in sd.wording_fidelity.__file__
    t=time.time(); src=(root/ds/"cases"/case/"source.md").read_text("utf-8"); out={}
    for l in sd.LEVELS:
        r=root/"evaluation"/ds/"renderings"/case/f"{l}.md"
        e={"input_sha256":sd.sha256_hex(src),**sd.deterministic.score_case_tier_level(r,src)}
        if r.exists():
            x=r.read_text("utf-8"); e["output_sha256"]=sd.sha256_hex(x); e["wording_fidelity"]=sd.wording_fidelity.score_rendering(x,src)
        else: e["output_sha256"]=None; e["wording_fidelity"]=None
        out[l]=e
    (S/"ext-out").mkdir(exist_ok=True); (S/"ext-out"/f"{v}--{ds}--{case}.json").write_text(json.dumps(out)); return v,ds,case,round(time.time()-t,1)
if __name__=="__main__":
    jobs=[(v,ds,c.name) for ds in("hotpotqa","qasper","qmsum") for c in sorted((S/"before"/P/"external-validation"/ds/"cases").iterdir()) if c.is_dir() for v in("before","after")]
    jobs=[j for j in jobs if not (S/"ext-out"/f"{j[0]}--{j[1]}--{j[2]}.json").exists()]; print(len(jobs),"left",flush=True)
    with Pool(2,maxtasksperchild=1) as p:
        for r in p.imap_unordered(job,jobs,chunksize=1): print(*r,flush=True)
    print("DONE",flush=True)
