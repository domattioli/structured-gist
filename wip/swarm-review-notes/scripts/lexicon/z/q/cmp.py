import sys,importlib.util,json
from pathlib import Path
Z=Path(sys.argv[1]); R=Path(sys.argv[2])
from collections import Counter
prev={}
for h in ["0c57f03","8be7995","8cdd564","ba065ac"]:
    s=importlib.util.spec_from_file_location("lint_"+h,Z/f"q/lint_{h}.py"); m=importlib.util.module_from_spec(s); s.loader.exec_module(m)
    for c in ("qmsum-09","qmsum-12"):
        t=(R/f"qmsum/renderings/{c}/deep.md").read_text()
        v=[str(x) for x in m.lint_text(t)]
        d=Counter(v)-Counter(prev.get(c,v)); e=Counter(prev.get(c,v))-Counter(v)
        print(h,c,len(v),"| new:",[x[:230] for x in d][:4],"| gone:",[x[:160] for x in e][:3]); prev[c]=v
rec=json.load(open(R/"qmsum/deterministic_scores.json"))
