import sys,pathlib; sys.argv=['x']; import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): exec(open('/tmp/claude-0/s/571407015101/scratchpad/claims/qr/ll.py').read())
root=pathlib.Path('/tmp/claude-0/s/571407015101/scratchpad/claims/qr/ll'); n=d=0
for p in sorted(root.rglob('*.md')):
    try: t=p.read_text(encoding='utf-8')
    except Exception: continue
    n+=1; a,b=O.lint_text(t),N.lint_text(t)
    aa,bb=O.lint_advisories(t),N.lint_advisories(t)
    if a!=b or aa!=bb: d+=1; print(p.relative_to(root),[x for x in a if x not in b][:2],'->',[x for x in b if x not in a][:2])
print(n,'md files',d,'differ')
