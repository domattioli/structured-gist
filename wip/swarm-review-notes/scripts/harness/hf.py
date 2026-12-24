import sys, json, tempfile, os, io, contextlib, shutil
sys.path.insert(0, sys.argv[1]+"/scoring")
import hedge_survival as hs
from pathlib import Path
T=Path(tempfile.mkdtemp())
lexp=T/"l.json"; lexp.write_text(json.dumps({"_status":"REVIEWED","m":{"terms":["may","likely"]}}))
def case(name,**kw):
    r=T/"regression"/name
    f={"source.md":b"It may fail.","renderings/t/skim.md":b"- may fail","gold.json":b'{"facts":[{"id":"f1","source_quote":"It may fail."}]}',"judged/t.json":b'{"skim":{"facts":{"f1":{"status":"retained"}}}}'}
    f.update(kw)
    for k,v in f.items():
        if v is None: continue
        p=r/k; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(v)
hs.ROOT=T
def run(tag,*a):
    o,e=io.StringIO(),io.StringIO()
    try:
        with contextlib.redirect_stdout(o),contextlib.redirect_stderr(e): rc=hs.main(["--lexicon",str(lexp),*a])
    except BaseException as x: rc=f"CRASH {type(x).__name__}: {x}"
    print(tag,"| rc",rc,"| err:",e.getvalue().replace(str(T),"T").strip()[:260])
    return o.getvalue()
case("good")
run("out into missing dir","--out",str(T/"nodir"/"x.json"))
case("badsrc",**{"source.md":b"It may \xff fail."}); run("non-utf8 source"); shutil.rmtree(T/"regression/badsrc")
case("badren",**{"renderings/t/skim.md":b"- may \xff"}); run("non-utf8 rendering"); shutil.rmtree(T/"regression/badren")
case("nosrc",**{"source.md":None}); run("missing source"); shutil.rmtree(T/"regression/nosrc")
case("nojudged",**{"judged/t.json":None}); run("missing verdicts"); shutil.rmtree(T/"regression/nojudged")
lexp.write_text("{"); run("broken lexicon")
lexp.write_text('{"_status":"REVIEWED"}'); o=run("reviewed but empty lexicon"); print("  rate:",json.loads(o)["cases"]["good"]["t"]["skim"]["axes"]["epistemic"]["hedge_survival_rate"])
