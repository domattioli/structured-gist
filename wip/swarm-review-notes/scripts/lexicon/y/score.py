import sys,json
from pathlib import Path
S=Path(sys.argv[1]); sample=json.loads((S/"sample.json").read_text())
# blind labels: polarity negative / unclear, modality epistemic / deontic / unclear; everything else affirmative + assertion
NEG={3,20,41,51,66,83,92,96,98,101,102,111,114,118,121,131,137,141,147}
PQ={0,37,69,70,84,90,91,117,119,122,125,126,139,145,146}
EPI={93,95,140}; DEO={31,96,124,147}
MQ={8,37,55,66,69,74,88,92,101,108,129,137,148}
sys.path.insert(0,str(S/"q/skills/structured-gist/render")); import claim_list as C
M={"assertion":"a","epistemic_hedge":"e","deontic_hedge":"d"}
import collections
for name,rng in(("random 80",range(80)),("cue-rich 70",range(80,150))):
    cp,cm=collections.Counter(),collections.Counter(); print("==",name)
    for i in rng:
        t=sample[i][0]; p="n" if C.detect_polarity(t)=="negative" else "a"; m=M[C.detect_modality(t)]
        lp="?" if i in PQ else "n" if i in NEG else "a"; lm="?" if i in MQ else "e" if i in EPI else "d" if i in DEO else "a"
        cp[lp,p]+=1; cm[lm,m]+=1
        if lp!="?" and lp!=p: print(f"  POL {i} label {lp} got {p} | {t[:200]} || {C._claim_clauses(t)[:160]}")
        if lm!="?" and lm!=m: print(f"  MOD {i} label {lm} got {m} | {t[:200]} || {C._claim_clauses(t)[:200]}")
    print("polarity (label,got)",dict(cp)); print("modality (label,got)",dict(cm))
