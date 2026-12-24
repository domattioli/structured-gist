import importlib.util, subprocess, json, re, collections, sys
def load(p,n):
    s=importlib.util.spec_from_file_location(n,p); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
T='skills/structured-gist/tests/lint_outline.py'
old=load(f'dev/{T}','old'); new=load(f'letter/{T}','new')
files=subprocess.check_output(['git','-C','both','ls-files'],text=True).splitlines()
files_letter=set(subprocess.check_output(['git','-C','letter','ls-files'],text=True).splitlines())
n=c=0; strs=0; sc=0; fam=0
def cmp(t):
    a=old.lint_text(t); b=new.lint_text(t)
    a2=old.lint_advisories(t); b2=new.lint_advisories(t)
    pa=old._parse_outline(t); pb=new._parse_outline(t)
    return a,b,a2,b2,(pa!=pb)
def strings(o):
    if isinstance(o,str): yield o
    elif isinstance(o,dict):
        for v in o.values(): yield from strings(v)
    elif isinstance(o,list):
        for v in o: yield from strings(v)
kinds=collections.Counter()
for f in files:
    try: t=open('both/'+f,encoding='utf-8').read()
    except Exception: continue
    n+=1
    if f.endswith('.md') or f.endswith('.txt'):
        kinds['md']+=1
        a,b,a2,b2,d=cmp(t)
        if a!=b or a2!=b2 or d:
            c+=1; print('FILE',f,len(a),'->',len(b),'adv',a2!=b2,'parse',d, [x for x in b if x not in a][:3])
        for k,m in enumerate(re.findall(r'^```[^\n]*\n.*?^```',t,re.M|re.S),1):
            a,b,a2,b2,d=cmp(m)
            kinds['fence']+=1
            if a!=b or d: print('  FENCE',f,k,len(a),'->',len(b))
    elif f.endswith(('.json','.jsonl')):
        objs=[]
        try: objs=[json.loads(t)]
        except Exception:
            for l in t.splitlines():
                try: objs.append(json.loads(l))
                except Exception: pass
        for o in objs:
            for s in strings(o):
                if '\n' in s:
                    strs+=1
                    a,b,a2,b2,d=cmp(s)
                    if a!=b or d: sc+=1; print('STR',f,len(a),'->',len(b),repr(s[:80]))
    elif f.endswith(('.py','.sh','.html','.yml')):
        pass
print(n,'files',kinds,'changed',c,'json strings',strs,'changed',sc)
