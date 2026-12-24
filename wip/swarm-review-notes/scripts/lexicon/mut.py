import subprocess,shutil,os
S="/tmp/claude-0/s/571407015101/scratchpad/lexicon/"
src=open(S+"R/sc/scoring/hedge_survival.py",encoding="utf-8").read()
M={
"last occurrence instead of first":("spans[fact[\"id\"]] = found[0].span()","spans[fact[\"id\"]] = found[-1].span()"),
"partial overlap binds":("if a <= hit.start and hit.end <= b]","if a < hit.end and hit.start < b]"),
"off by one end":("hit.end <= b]","hit.end < b]"),
"rate over all statuses":("kept = by_status[\"retained\"]","kept = {k: sum(v[k] for v in by_status.values()) for k in ('hits','survived')}"),
"same_term all statuses":("same_term += status == \"retained\" and survivor","same_term += survivor"),
"status order":("CLAIM_STATUSES = (\"retained\", \"partial\", \"mutated\", \"omitted\")","CLAIM_STATUSES = (\"omitted\", \"mutated\", \"partial\", \"retained\")"),
"survivor in plain not prose":("m = _term_pattern(term).search(outline.prose)","m = _term_pattern(term).search(outline.plain)"),
"find in plain":("find_hedges(source.prose, categories)","find_hedges(source.plain, categories)"),
"only first category fallback":("for c in hit.categories for t in categories[c]","for c in hit.categories[:1] for t in categories[c]"),
"shortest wins":("key=lambda h: (h.start - h.end, h.start)","key=lambda h: (h.end - h.start, h.start)"),
"check ignores attached":("status == \"omitted\" and \"retained\" in attached.values()","status == \"omitted\""),
"gate substring":("not self.status.startswith(\"REVIEWED\")","\"REVIEWED\" not in self.status"),
"draft --out allowed":("if lexicon.draft and args.out:","if False:"),
"no hyphen guard":("(?<!\\w[-\\u2010\\u2011])",""),
"no month mask":("r\"|\\bMay(?=\\s+\\d)|(?<=\\d\\s)May\\b\"","r\"\""),
"no url mask":("r\"|https?://\\S+\"","r\"\""),
"unjudged as omitted":("s in statuses), \"unjudged\")","s in statuses), \"omitted\")"),
"axis default deontic":("entry.get(\"axis\", \"epistemic\")","entry.get(\"axis\", \"deontic\")"),
"unknown case exit 0":("file=sys.stderr)\n        return 1","file=sys.stderr)\n        return 0"),
"level mixup":("get(level) if judged","get(\"deep\") if judged"),
"no draft marker":("if lexicon.draft:\n        results","if False:\n        results"),
"rate rounding 1":("kept[\"hits\"], 4)","kept[\"hits\"], 1)"),
"occurrence off by one":("sum(m.start() <= hit.start","sum(m.start() < hit.start"),
}
w=S+"M"; shutil.rmtree(w,ignore_errors=True); shutil.copytree(S+"R/sc",w)
shutil.copy("/home/user/structured-gist/.claude/worktrees/agent-af65aa181cc01372d/skills/structured-gist/benchmarks/semantic-compression/scoring/test_hedge_survival.py",w+"/scoring/")
for n,(a,b) in M.items():
    if src.count(a)!=1: print("NOT APPLIED",src.count(a),n); continue
    open(w+"/scoring/hedge_survival.py","w",encoding="utf-8").write(src.replace(a,b))
    r=subprocess.run(["python3","-m","pytest","-q","-x","-p","no:cacheprovider",w+"/scoring/test_hedge_survival.py"],capture_output=True,text=True,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
    print("SURVIVED" if r.returncode==0 else "killed  ",n)
