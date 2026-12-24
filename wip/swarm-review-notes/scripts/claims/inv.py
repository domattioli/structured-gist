"""Invariant sweep over the whole corpus for the current claim_list."""
import sys,json,collections,re
root=sys.argv[1]; sys.path[:0]=[root+'/render',root+'/tests','/tmp/claude-0/s/571407015101/scratchpad/claims']
import claim_list as c, lint_outline as L
from corpus import outlines
from pathlib import Path
tot=bad=dup=trunc=0; docs=list(outlines(root))
docs+=[(str(p),p.read_text(encoding='utf-8')) for p in Path(root).glob('tests/fixtures/**/*.md')]+[(str(p),p.read_text(encoding='utf-8')) for p in Path(root).glob('benchmarks/**/*.md')]
for n,b in docs:
    r=[json.loads(l) for l in c.render_claim_list(b).splitlines()]
    P=L._parse_outline(b); full={t for _,_,f,t,_l in P[0]} if P else set()
    seen=set(); last=-1
    for d in r:
        s=d['source_span']; tot+=1
        ok=b[s['start']:s['end']]==s['text'] and re.sub(r'\s+',' ',s['text'])==re.sub(r'\s+',' ',d['claim'])
        if not ok: bad+=1; print('BAD',n,d) if bad<4 else None
        if s['start']<=last: dup+=1; print('ORDER',n,d) if dup<4 else None
        last=s['start']
        if P and P[2] and d['claim'] not in full: trunc+=1
print('docs',len(docs),'records',tot,'bad span',bad,'dup/out of order',dup,'block-mode truncated',trunc)
