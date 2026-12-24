import subprocess, sys, json
from pathlib import Path
root=Path(sys.argv[1]); out=[]
for d in sorted((root/'benchmarks/renderings').iterdir()):
    g=d/'kg.json'
    if not g.exists(): continue
    m=d/'kg.md'; res=[]
    for lv in ('skim','standard','deep'):
        r=subprocess.run([sys.executable,str(root/'scripts/kg_render.py'),str(g),'--level',lv],capture_output=True)
        res.append(f"{lv}:{'SAME' if m.exists() and r.stdout==m.read_bytes() else 'diff'}/rc{r.returncode}")
    print(d.name,*res)
