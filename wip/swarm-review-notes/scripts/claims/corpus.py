"""List outline texts: whole files from examples, fixtures, recorded renderings."""
import re,sys
from pathlib import Path
def outlines(root):
    root=Path(root)
    files=[]
    for pat in ('examples/*.md','tests/fixtures/*.md','tests/fixtures/drilldown/**/*.md','tests/fixtures/fidelity/**/*.md','tests/fixtures/bench/**/*.md','tests/fixtures/kg/golden/*.md','benchmarks/**/*.md'):
        files+=sorted(root.glob(pat))
    seen=set()
    for f in files:
        t=f.read_text(encoding='utf-8')
        fences=[m.group(0) for m in re.finditer(r'^```[^\n]*\n.*?^```',t,re.M|re.S)]
        cands=[(f'{f.relative_to(root)}#{i}',b) for i,b in enumerate(fences)] or [(str(f.relative_to(root)),t)]
        for n,b in cands:
            if not re.search(r'^\s*(-\s+)?(▸|↪|[IVX]+\.|[A-Z]\.|[ivx]+\.|[a-z]\.)\s|^\s+- \*\*',b,re.M): continue
            if b in seen: continue
            seen.add(b); yield n,b
