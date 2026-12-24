import sys,json,random,re
from pathlib import Path
S=Path(sys.argv[1]); A=Path(sys.argv[2])
def strs(o):
    if isinstance(o,str): yield o
    elif isinstance(o,dict):
        for v in o.values(): yield from strs(v)
    elif isinstance(o,list):
        for v in o: yield from strs(v)
seen=set()
for f in("sample.json","sample2.json"):
    d=json.loads((A/f).read_text()); s={x for x in strs(d) if len(x)>12}; print(f,type(d).__name__,len(d),"strings",len(s)); seen|=s
sys.path.insert(0,str(S/"bare/skills/structured-gist/render")); import claim_list as C
R=S/"dev/skills/structured-gist"; pool={}; nfiles=0
for p in sorted(R.rglob("*.md")):
    if p.name in("source.md",): continue
    try: out=C.render_claim_list(p.read_text("utf-8"))
    except Exception as e: continue
    if not out: continue
    nfiles+=1
    for l in out.splitlines(): pool.setdefault(json.loads(l)["claim"],str(p.relative_to(R)))
# docs that are not outlines yield table rows etc.; keep recorded renderings, fixtures, examples
keep={c:f for c,f in pool.items() if re.match(r"benchmarks/.*/renderings/|tests/fixtures/|examples/",f)}
fresh=sorted(c for c in keep if c not in seen and len(c.split())>=3)
print("files",nfiles,"unique",len(pool),"in scope",len(keep),"fresh",len(fresh))
rng=random.Random(90817264); a=rng.sample(fresh,80)
cue=re.compile(r"\b(no|not|never|none|nothing|without|neither|nor|cannot|\w+n['’]t|must|shall|should|may|might|could|can|need\w*|required?|optional\w*|likely|unlikely|possibl\w+|probabl\w+|perhaps|unconfirmed|uncertain|unclear|unknown|appears?|seems?|suggests?|allowed|recommend\w*|have to|has to|presumabl\w+|believed?|only|unless|unverified|assum\w+|expect\w*|fails?|lacks?|ought|permitted|forbidden|mandatory)\b",re.I)
rest=[c for c in fresh if c not in a and cue.search(c)]; b=rng.sample(rest,70)
(S/"sample.json").write_text(json.dumps([[c,keep[c]] for c in a+b],ensure_ascii=False)); print("cue pool",len(rest))
for i,c in enumerate(a+b): print(i,"|",c)
