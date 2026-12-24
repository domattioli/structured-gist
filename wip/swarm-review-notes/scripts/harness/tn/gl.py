"""Clauses copied from repo markdown: which match under old, and which under new. Two kinds of copy: as written, and as a reader sees it (marks removed)."""
import sys, re, subprocess, importlib, collections
from pathlib import Path
S="/tmp/claude-0/s/571407015101/scratchpad/harness/tn"; sys.path.insert(0,S)
W=Path("/home/user/structured-gist/.claude/worktrees/agent-acb3365c22b1898f4")
old=importlib.import_module("tn_old"); new=importlib.import_module(sys.argv[1]) if len(sys.argv)>1 else importlib.import_module("tn_cur")
files=[f for f in subprocess.run(["git","ls-files","*.md"],cwd=W,capture_output=True,text=True).stdout.split() if (W/f).is_file()]
SENT=re.compile(r"(?<=[.!?:;])\s+|\n\s*\n|\n(?=\s*(?:[-*+|>#]|\d+\.))")
def plain(c):   # what a reader sees: drop the marks of code, bold, italic
    c=re.sub(r"`([^`\n]*)`",r"\1",c); c=re.sub(r"\*\*(?=\S)(.+?)(?<=\S)\*\*",r"\1",c,flags=re.S); return re.sub(r"(?<![\w*])\*(?=[^\s*])([^*]+?)(?<=\S)\*(?![\w*])",r"\1",c)
n=0; g=[];l=[]
for f in files:
    t=(W/f).read_text(encoding="utf-8"); ho,hn=old.tokenize(t),new.tokenize(t)
    for c in SENT.split(t):
        c=c.strip()
        if len(c.split())<4: continue
        for kind,cc in (("raw",c),("plain",plain(c))):
            if kind=="plain" and cc==c: continue
            n+=1; a=old.contains_contiguous(old.tokenize(cc),ho); b=new.contains_contiguous(new.tokenize(cc),hn)
            if a and not b: l.append((kind,f,cc))
            if b and not a: g.append((kind,f,cc))
print(len(files),"files",n,"clauses gained",len(g),collections.Counter(k for k,_,_ in g),"lost",len(l),collections.Counter(k for k,_,_ in l))
for k,f,c in l[:int(sys.argv[2]) if len(sys.argv)>2 else 12]: print("LOST",k,f.split("/")[-2:],repr(c[:170]))
