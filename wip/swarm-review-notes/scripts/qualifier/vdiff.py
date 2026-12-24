"""Verdict diff old vs new linter over every tracked .md/.txt: whole file, each fence, lint_file, advisories."""
import re, subprocess, sys
S='/tmp/claude-0/s/571407015101/scratchpad/qualifier'
W='/home/user/structured-gist/.claude/worktrees/agent-a479550f4c83916f3'
sys.path[:0]=[S+'/old', W+'/skills/structured-gist/tests']
import lint_old as o, lint_outline as n
files=subprocess.run(['git','-C',W,'ls-files','*.md','*.txt'],capture_output=True,text=True).stdout.split('\n')
nf=nt=0; diff=[]; ren=0
for f in filter(None,files):
    try: t=open(f'{W}/{f}',encoding='utf-8',newline='').read()
    except Exception as e: print('skip',f,e); continue
    nf+=1; ren+='rendering' in f
    texts=[t]+[m for m in re.findall(r'^```[^\n]*\n.*?^```',t,re.M|re.S)]
    a=[]
    for i,x in enumerate(texts):
        nt+=1
        for fn in ('lint_text','lint_advisories'):
            p,q=getattr(o,fn)(x),getattr(n,fn)(x)
            if p!=q: a.append((i,fn,[v for v in p if v not in q],[v for v in q if v not in p]))
    p,q=o.lint_file(f'{W}/{f}'),n.lint_file(f'{W}/{f}')
    if p!=q: a.append(('lint_file',len(p),len(q)))
    if a: diff.append((f,a))
print(nf,'files,',ren,'under a renderings path,',nt,'texts,',len(diff),'files with a changed verdict')
for f,a in diff: print(' ',f); [print('     ',x) for x in a]
