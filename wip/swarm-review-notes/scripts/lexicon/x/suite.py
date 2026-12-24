import json,subprocess,sys,shutil
from pathlib import Path
S=Path(sys.argv[1]); SRC=S/"b2/skills/structured-gist"; R=S/"suitebox"
def fresh():
    shutil.rmtree(R,ignore_errors=True); r=R/"benchmarks/semantic-compression"; (r/"scoring").mkdir(parents=True); shutil.copytree(SRC/"tests",R/"tests",ignore=shutil.ignore_patterns("fixtures","__pycache__"))
    for n in("run.py","cache_key.py","run_deterministic.sh","run_judged.sh","scoring/deterministic.py"): shutil.copy(SRC/"benchmarks/semantic-compression"/n,r/n)
    for c in("a","b"):
        for t in("tier-x",):
            d=r/"regression"/c/"renderings"/t; d.mkdir(parents=True)
            for l in("skim","standard","deep"): (d/f"{l}.md").write_text("```text\n- The cat sat\n```\n")
        (r/"regression"/c/"source.md").write_text("The cat sat.\n"); (r/"regression"/c/"gold.json").write_text("{}")
    (r/"results").mkdir(); (r/"results/deterministic.json").write_text("OLD"); (r/"results/judged.json").write_text("OLD"); return r
def go(name,lane,cases,mod=None,raw=None):
    r=fresh(); (r/"suite.json").write_text(raw if raw is not None else json.dumps({"cases":cases})); mod and mod(r)
    p=subprocess.run([sys.executable,"run.py","--lane",lane],cwd=r,capture_output=True,text=True); f=(r/"results"/f"{lane}.json"); k=f.read_text()=="OLD"
    print(f"{name:42} exit {p.returncode} {'kept' if k else 'OVERWRITTEN '+' '.join(f.read_text().split())[:80]} | {(p.stderr.strip().splitlines() or p.stdout.strip().splitlines() or [''])[-1][:120]}{' TRACEBACK' if 'Traceback' in p.stderr else ''}")
D=lambda i:{"id":i,"lane":"deterministic"}; J=lambda i:{"id":i,"lane":"judged"}
go("good","deterministic",[D("a"),D("b")])
go("bad json","deterministic",0,raw="{")
go("no suite.json","deterministic",[D("a")],lambda r:(r/"suite.json").unlink())
go("id is int","deterministic",[{"id":5,"lane":"deterministic"}])
go("id is list","deterministic",[{"id":["a"],"lane":"deterministic"}])
go("lane list","deterministic",[D("a"),{"id":"b","lane":["judged"]}])
go("id '.'","deterministic",[D("a"),D(".")])
go("id 'a/'","deterministic",[D("a"),D("a/")])
go("one case lost renderings","deterministic",[D("a"),D("b")],lambda r:shutil.rmtree(r/"regression/b/renderings"))
go("one case empty renderings","deterministic",[D("a"),D("b")],lambda r:shutil.rmtree(r/"regression/b/renderings/tier-x"))
go("all renderings dirs empty","deterministic",[D("a")],lambda r:shutil.rmtree(r/"regression/a/renderings/tier-x"))
go("tier has no files","deterministic",[D("a")],lambda r:[f.unlink() for f in (r/"regression/a/renderings/tier-x").iterdir()])
go("case in both classes","deterministic",[D("a")],lambda r:shutil.copytree(r/"regression/a",r/"pressure-tests/a"))
go("case dir not in suite","deterministic",[D("a")])
go("bad utf8 rendering","deterministic",[D("a"),D("b")],lambda r:(r/"regression/b/renderings/tier-x/deep.md").write_bytes(b"\xff\xfe"))
go("no deterministic case, one judged","deterministic",[J("a")])
go("broken judged case, det lane","deterministic",[D("a"),J("gone")])
go("judged uncached","judged",[J("a")])
go("judged no renderings","judged",[J("a")],lambda r:shutil.rmtree(r/"regression/a/renderings"))
go("judged none in lane","judged",[D("a")])
go("judged missing gold","judged",[J("a")],lambda r:(r/"regression/a/gold.json").unlink())
go("source empty","deterministic",[D("a")],lambda r:(r/"regression/a/source.md").write_text(""))
