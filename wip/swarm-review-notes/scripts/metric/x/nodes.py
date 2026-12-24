import sys,importlib.util,pathlib,glob
def load(p,n):
    s=importlib.util.spec_from_file_location(n,p); m=importlib.util.module_from_spec(s); sys.modules[n]=m; s.loader.exec_module(m); return m
P='skills/structured-gist/benchmarks/semantic-compression/scoring/structural_linkage.py'
old,new=load('dev/'+P,'old'),load('linkage/'+P,'new')
files=sorted(set(glob.glob('linkage/skills/structured-gist/benchmarks/**/*.md',recursive=True)))
tot=[0,0,0]; diff=[]; err=0
for f in files:
    if 'renderings' not in f and 'outline' not in f: continue
    r=[]
    for m in (old,new):
        try:
            n=m.parse_outline(pathlib.Path(f)); r.append(sorted((x.path,x.marker_family,x.sibling_index) for v in n.values() for x in v))
        except Exception as e: r.append(f'{type(e).__name__}: {e}'[:150])
    tot[0]+=1
    if all(isinstance(x,list) for x in r): tot[1]+=len(r[0]); tot[2]+=len(r[1])
    else: err+=1
    if r[0]!=r[1]: diff.append((f,r))
print(tot,'errors',err,'differ',len(diff))
for f,r in diff:
    print('##',f.split('benchmarks/')[1],[len(x) if isinstance(x,list) else x for x in r])
    if all(isinstance(x,list) for x in r):
        a={(x[0][-1],x[1]) for x in r[0]}; b={(x[0][-1],x[1]) for x in r[1]}
        for x in sorted(a-b)[:8]: print('   old only',x[1],repr(x[0][:140]))
        for x in sorted(b-a)[:8]: print('   new only',x[1],repr(x[0][:140]))
print('--- probes')
for t in ["I. x","A. x","i. x","a. x","v. x","x. x","C. x","D. x","L. x","M. x","XL. x","XXXX. x","IIII. x","IIX. x","ii. x","mix. Then","did. Then","civil. Then","I. ","e.g. foo","i.e. foo","vs. bar","J. Smith wrote","etc. and","Aa. x","aa. x","AA. x","xi. x","XL. x","xl. x","No. 5","v. 2","10. step","é. x"]:
    print(repr(t),old.marker_and_label(t),new.marker_and_label(t))
