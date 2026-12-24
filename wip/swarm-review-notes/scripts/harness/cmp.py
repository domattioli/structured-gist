import json,subprocess,sys
def walk(a,b,p,out):
    if isinstance(a,dict) and isinstance(b,dict):
        for k in a.keys()|b.keys():
            if k not in a: out.append(("added",p+[k]))
            elif k not in b: out.append(("removed",p+[k]))
            else: walk(a[k],b[k],p+[k],out)
    elif a!=b: out.append(("changed",p,a,b))
for f in ["deterministic","findability","wording_fidelity","combined","spr"]:
    path=f"skills/structured-gist/benchmarks/semantic-compression/results/{f}.json"
    a=json.loads(subprocess.check_output(["git","show","HEAD:"+path])); b=json.load(open(path))
    o=[]; walk(a,b,[],o)
    print(f,len(o)); 
    from collections import Counter
    print(Counter((x[0],"/".join(x[1][:3]) if x[0]!="changed" else str(x[1][-1])) for x in o).most_common(30))
