import sys,importlib.util,glob,re
p='linkage/skills/structured-gist/benchmarks/semantic-compression/scoring/structural_linkage.py'
s=importlib.util.spec_from_file_location('n',p); m=importlib.util.module_from_spec(s); sys.modules['n']=m; s.loader.exec_module(m)
R='I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI XVII XVIII XIX XX'.split()
bad=0;tot=0
for f in sorted(glob.glob('linkage/skills/structured-gist/benchmarks/**/*.md',recursive=True)):
    if 'renderings' not in f: continue
    lines=open(f,encoding='utf-8').read().splitlines(); st={}
    for i,l in enumerate(lines):
        t=l.strip(); d=(len(l)-len(l.lstrip()))//4
        if not m.marker_and_label(t): continue
        k=t.split()[0].rstrip('.')
        for x in [x for x in st if x>d]: del st[x]
        if t[0] in '-▸↪': 
            if t[0]!='↪': st.pop(d,None)
            continue
        tot+=1; n=st.get(d,0)
        ok = k.upper()==R[n] if n<len(R) else False
        ok = ok or k.upper()==chr(65+n)
        if not ok and k.upper() not in('I','A'):
            bad+=1; print(f.split('benchmarks/')[1][-90:],i+1,'n=',n,repr(lines[i-1].strip()[-40:]),'|',repr(t[:50]))
        st[d]= 1 if k.upper() in('I','A') and n!=8 else n+1
print('enumerators',tot,'out of sequence',bad)
