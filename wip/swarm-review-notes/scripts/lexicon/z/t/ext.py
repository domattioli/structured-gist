"""Mutate a scratch copy of the corpus and see which validator checks fire."""
import json,shutil,subprocess,sys
from pathlib import Path
O=Path(sys.argv[1]); T=Path(sys.argv[2])
def run(name,f,script="adapters/validate_derived_gold.py"):
    if T.exists(): shutil.rmtree(T)
    shutil.copytree(O,T,ignore=shutil.ignore_patterns("evaluation","__pycache__")); f()
    p=subprocess.run([sys.executable,str(T/script)],capture_output=True,text=True)
    print(f"{name:42} rc={p.returncode}", (p.stdout+p.stderr).strip().splitlines()[-1][:130])
def ed(rel,fn):
    p=T/rel; d=json.loads(p.read_text()); fn(d); p.write_text(json.dumps(d,indent=2,sort_keys=True,ensure_ascii=False)+"\n")
c="qmsum/cases/qmsum-09/"; g=c+"derived_gold.json"; w=c+"derived_blind_weights.json"
run("clean",lambda:None)
run("derived case_id of another case",lambda:ed(g,lambda d:d.update(case_id="qmsum-10")))
run("weights case_id of another case",lambda:ed(w,lambda d:d.update(case_id="qmsum-10")))
def swap():
    f=sorted(T.glob("qmsum/cases/*/derived_blind_weights.json")); ids=lambda p:(set(json.loads(p.read_text())["fact_weights"]),set(json.loads(p.read_text())["relation_weights"]))
    for a in f:
        for b in f:
            if a<b and ids(a)==ids(b) and a.read_bytes()!=b.read_bytes():
                x,y=a.read_bytes(),b.read_bytes(); a.write_bytes(y); b.write_bytes(x); print("  swapped",a.parent.name,b.parent.name); return
    print("  no pair with same ids")
run("weights files of two cases swapped",swap)
run("weights file missing",lambda:(T/w).unlink())
run("weight for unknown fact",lambda:ed(w,lambda d:d["fact_weights"].update(f99=3)))
run("weight True",lambda:ed(w,lambda d:d["fact_weights"].update({next(iter(d["fact_weights"])):True})))
run("bad quote",lambda:ed(g,lambda d:d["facts"][0].update(source_quote="nope nope")))
run("fact without id in question",lambda:ed(g,lambda d:d.update(question_fact_ids=["zz"])))
run("native case removed",lambda:shutil.rmtree(T/"qmsum/cases/qmsum-09"))
def add(): shutil.copytree(T/"qmsum/cases/qmsum-09",T/"qmsum/cases/qmsum-25")
run("extra native case",add); run("extra native case (verify_corpus)",add,"scripts/verify_corpus.py")
run("gold changed (verify_corpus)",lambda:ed(c+"external_gold.json",lambda d:d.update(reference_answer="x")),"scripts/verify_corpus.py")
