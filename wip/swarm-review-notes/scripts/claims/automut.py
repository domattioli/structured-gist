"""drop each alternative of each qualifier pattern; count test survivors"""
import re,subprocess,sys,pathlib
f=pathlib.Path('render/claim_list.py'); o=f.read_text(encoding='utf-8'); a=o.index('# Cue-word boundaries'); b=o.index('def _claim_clauses'); e=o.index('def _has_verb_predicate')
muts=[]
for m in re.finditer(r"(?<=\|)((?:[^\W\d_]|\\s\+|\\w\+|n?\['’\]t| )+)(?=\||\))|(?<=\(\?:)((?:[^\W\d_]|\\s\+| )+)(?=\|)",o[a:b]):
    w=m.group(0)
    if not re.search('[a-z]{2}',w): continue
    s,t=a+m.start(),a+m.end()
    ln=o.rfind('\n',0,s)+1
    if o[ln:s].lstrip().startswith('#'): continue
    muts.append((o.count('\n',0,s)+1,w,o[:s]+'zqzq'+o[t:]))
for m in re.finditer(r"(\(\?[=!]|\(\?<[=!])",o[a:b]):
    s=a+m.start(); ln=o.rfind('\n',0,s)+1
    if o[ln:s].lstrip().startswith('#'): continue
    k=m.group(0); muts.append((o.count('\n',0,s)+1,'flip '+k+o[s+len(k):s+len(k)+25],o[:s]+k.replace('=','#').replace('!','=').replace('#','!')+o[s+len(k):]))
for i in range(o.count('\n',0,b),o.count('\n',0,e)):
    L=o.split('\n'); 
    if re.match(r"    t = _\w+\.sub",L[i]): muts.append((i+1,'drop '+L[i].strip()[:40],'\n'.join(L[:i]+['    pass']+L[i+1:])))
if len(sys.argv)>1 and sys.argv[1]=='count': print(len(muts)); sys.exit()
n=0
try:
    for ln,w,t in muts:
        f.write_text(t,encoding='utf-8'); r=subprocess.run([sys.executable,'-m','pytest','-q','-x','-p','no:cacheprovider','render/test_claim_qualifiers.py'],capture_output=True)
        if r.returncode==0: n+=1; print('SURVIVED',ln,w)
finally: f.write_text(o,encoding='utf-8')
print(len(muts),'mutants',n,'survive')
