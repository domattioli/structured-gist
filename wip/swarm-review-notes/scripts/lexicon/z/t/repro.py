import json,sys,shutil,tempfile,io,contextlib
from pathlib import Path
SW=Path(sys.argv[1]); sys.path.insert(0,str(SW))
import backends,generate,judge,score,prompts
tmp=Path(tempfile.mkdtemp(prefix="sweep-")); cfg=generate.load_config(SW/"config.json"); cfg["codex_home"]=str(tmp/"cx"); (tmp/"cx").mkdir(); (tmp/"cx/auth.json").write_text("{}")
cp=tmp/"c.json"; cp.write_text(json.dumps(cfg)); C="cause-chain-reversal"
gold=json.loads(((next(c for c in generate.load_cases(cfg) if c["id"]==C))["dir"]/"gold.json").read_text())
root=tmp/"r"; root.mkdir(); base=["--config",str(cp),"--root",str(root)]
def res(t,**k): return dict({"text":t,"raw_stdout":t,"input_tokens":1,"output_tokens":2,"cost_usd":0,"duration_s":0,"exit_code":0,"stderr_tail":""},**k)
state={"out":"```text\n- Good outline\n```","st":"retained","n":0}
def fake(b,m,e,p,cwd,**k):
    state["n"]+=1
    if p.startswith(prompts.GENERATION_INSTRUCTION): return res(state["out"])
    st=state["st"] if isinstance(state["st"],str) else state["st"][m]
    return res(json.dumps({"facts":{f["id"]:{"status":st,"evidence":""} for f in gold["facts"]},"relations":{f["id"]:{"status":"retained","evidence":""} for f in gold["relations"]},"questions":{f["id"]:{"verdict":"correct"} for f in gold["questions"]},"hallucinations":[]}))
def quiet(f,*a,**k):
    b=io.StringIO()
    with contextlib.redirect_stdout(b),contextlib.redirect_stderr(b): r=f(*a,**k)
    return r,b.getvalue().strip().splitlines()[-1:]
F=["--only-case",C,"--only-model","haiku","--only-effort","low"]
print("gen",quiet(generate.main,base+F,call_fn=fake)); print("judge",quiet(judge.main,base+F,call_fn=fake)); quiet(score.main,base)
get=lambda: json.loads((root/"results/sweep.json").read_text())["resolved"].get(C,{}).get("haiku-low",{}).get("task_weighted_fact_retention")
print("A score of first outline",get())
# SKILL.md changed: operator deletes runs/ and regenerates
shutil.rmtree(root/"runs"); state.update(out="```text\n- Unrelated text\n```",st="omitted"); state["n"]=0
print("gen again",quiet(generate.main,base+F,call_fn=fake)); n=state["n"]
print("judge again",quiet(judge.main,base+F,call_fn=fake),"judge calls",state["n"]-n); quiet(score.main,base); print("A score of NEW outline",get(), "(want 0.0)")
# tiebreak template
r2=tmp/"r2"; r2.mkdir(); b2=["--config",str(cp),"--root",str(r2)]
print("B score before any judging",quiet(score.main,b2)); state["st"]={"claude-fable-5-1":"retained","astra":"partial"}
quiet(generate.main,b2+F,call_fn=fake); quiet(judge.main,b2+F,call_fn=fake); print(quiet(score.main,b2)); print("B tiebreaks.json:",(r2/"tiebreaks.json").read_text().strip()[:200])
# results wiped
before=(r2/"results/sweep.json").stat().st_size; shutil.rmtree(r2/"runs"); print("C score without runs",quiet(score.main,b2)); print("C size",before,(r2/"results/sweep.json").stat().st_size)
# negative limit
state["n"]=0; r3=tmp/"r3"; r3.mkdir()
for l in ("-1","0"):
    print("D limit",l,quiet(generate.main,["--config",str(cp),"--root",str(r3),"--limit",l,"--dry-run"])); o=io.StringIO()
    with contextlib.redirect_stdout(o): generate.main(["--config",str(cp),"--root",str(r3),"--limit",l,"--dry-run"])
    print([x for x in o.getvalue().splitlines() if x.startswith("done")])
