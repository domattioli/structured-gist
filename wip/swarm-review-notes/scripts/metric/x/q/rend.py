import sys,glob,hashlib,subprocess,os
t=sys.argv[1]; sys.path[:0]=[t+'/skills/structured-gist/tests',t+'/skills/structured-gist/render']
from claim_list import render_claim_list
from lint_outline import lint_text
h=hashlib.sha256(); n=0
for f in subprocess.check_output(['git','-C','batch','ls-files','*.md'],text=True).split():
    try: o=render_claim_list(open('both/'+f,encoding='utf-8').read())
    except Exception as e: o=type(e).__name__
    h.update((f+o).encode()); n+=1
print(t,'claim list',n,h.hexdigest()[:12])
h=hashlib.sha256(); n=0
for f in sorted(subprocess.check_output(['git','-C','batch','ls-files','*kg*.json'],text=True).split()):
    r=subprocess.run([sys.executable,t+'/skills/structured-gist/scripts/kg_render.py','both/'+f],capture_output=True,text=True)
    h.update((f+str(r.returncode)+r.stdout+r.stderr).encode()); n+=r.returncode==0
print(t,'kg rendered',n,h.hexdigest()[:12])
d='- One\n    A. a\n'+''.join(f'        {c}. x\n' for c in 'abcdefgh')+''.join(f'            {c}. x\n' for c in ('i','ii'))+'        i. x\n'
print([v[:2] for v in lint_text(d) if v[1]=='R6'][:3])
