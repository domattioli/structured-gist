import json,sys
from pathlib import Path
S=Path(sys.argv[1]); P="skills/structured-gist/benchmarks/semantic-compression/external-validation/evaluation"
rec={d:json.loads((S/"before"/P/d/"deterministic_scores.json").read_text()) for d in("hotpotqa","qasper","qmsum")}; n=0; bad=[]; ba=0
for f in sorted((S/"ext-out").glob("before--*.json")):
    _,d,c=f.stem.split("--"); a=S/"ext-out"/f"after--{d}--{c}.json"
    if not a.exists(): continue
    b,aa=json.loads(f.read_text()),json.loads(a.read_text()); n+=1; ba+=b!=aa
    if aa!=rec[d][c]: bad.append((d,c))
print("cases compared",n,"before!=after",ba,"after!=recorded",bad)
