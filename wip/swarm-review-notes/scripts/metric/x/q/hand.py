import importlib.util
def load(p,n):
    s=importlib.util.spec_from_file_location(n,p); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
T='skills/structured-gist/tests/lint_outline.py'
old=load(f'dev/{T}','old'); new=load(f'letter/{T}','new')
import string
U=string.ascii_uppercase; L=string.ascii_lowercase
R=['I','II','III','IV','V','VI','VII','VIII','IX','X']; r=[x.lower() for x in R]
def l1(ms,ind=4,t='item'): return ''.join(' '*ind+f'{m}. {t}\n' for m in ms)
C={}
C['A-Z']='- Top\n'+l1(U)
C['a-z d2']='- Top\n    ▸ M\n'+l1(L,8)
C['a-j d2']='- Top\n    ▸ M\n'+l1(L[:10],8)
C['H-start']='- Top\n'+l1(U[7:12])
C['I-start H missing, I J K']='- Top\n'+l1('IJK')
C['V W X']='- Top\n'+l1('VWX')
C['X Y Z']='- Top\n'+l1('XYZ')
C['U V']='- Top\n'+l1('UV')
C['A-H then I-X other parent']='- One\n'+l1(U[:8])+'- Two\n'+l1(R)
C['A-H, I-X same parent']='- One\n'+l1(list(U[:8])+R)
C['A-H then I-X nested other depth1 parent d2']='- One\n    A. a\n'+l1(L[:8],8)+'    B. b\n'+l1(r,8)
C['roman nested under H']='- One\n'+l1(U[:8])+l1(r[:4],8)+l1('IJ')
C['letters nested under H']='- One\n'+l1(U[:8])+l1(L[:9],8)+l1('IJ')
C['arrow under H']='- One\n'+l1(U[:8])+'        ↪ why it is\n'+l1('IJ')
C['leaf arrow sibling between H and I']='- One\n'+l1(U[:8])+'    ↪ why\n'+l1('IJ')
C['wrapped H']='```\n- One\n'+l1(U[:7])+'    H. a rather long hotel text\n    goes on here\n'+l1('IJ')+'```\n'
C['wrapped H ending I.']='```\n- One\n'+l1(U[:7])+'    H. see part\n    I. of it\n    J. jay\n```\n'
C['H then roman I list (attr sibling between)']='- One\n'+l1(U[:8])+'    ▸ Attr\n'+l1(R[:3])
C['H only then I II III']='- One\n    H. x\n'+l1(R[:3])
C['h i ii iii']='- One\n    ▸ M\n'+l1(['h','i','ii','iii'],8)
C['A..H I. only (2 lists)']='- One\n'+l1(U[:8])+l1(['I'])
C['u v vi']='- One\n    ▸ M\n'+l1(['u','v','vi'],8)
C['I II .. X roman']='- One\n'+l1(R)
C['two fences']='```\n- One\n'+l1(U[:8])+'```\n\n```\n- Two\n'+l1(R[:3])+'```\n'
C['two outlines, one text']='- One\n'+l1(U[:8])+'\n- Two\n'+l1(R[:3])
C['responsive A-J']='- **One**\n'+''.join(f'  - {m}. item\n' for m in U[:10])
C['responsive a-j d2']='- **One**\n  - **Members**\n'+''.join(f'    - {m}. item\n' for m in L[:10])
C['responsive A-H, then I. new parent']='- **One**\n'+''.join(f'  - {m}. item\n' for m in U[:8])+'- **Two**\n'+''.join(f'  - {m}. item\n' for m in R[:3])
C['h.. i. upper-lower mix: H then i']='- One\n'+l1(U[:8])+l1(['i'])
C['2sp unit']='- One\n'+l1(U[:10],2)
C['depth0 letters']=l1(U[:10],0)
C['tab indent']='- One\n'+''.join(f'\t{m}. item\n' for m in U[:10])
C['bold text']='- One\n'+''.join(f'    {m}. **item**\n' for m in U[:10])
C['A B skip C.. H I']='- One\n'+l1('ABHI')
C['H then skipped-depth']='- One\n'+l1(U[:8])+l1(['i','ii'],12)+l1('I')
C['bullet between']='- One\n'+l1(U[:8])+'    • x\n'+l1('IJ')
C['descending']='- One\n'+l1('JIH')
C['empty first I']='I. x\nA. y\n'
for k,t in C.items():
    a=old.lint_text(t); b=new.lint_text(t)
    f=[x[2] for x in new._parse_outline(t)[0]]
    s=lambda v:{q:sum(1 for x in v if x[1]==q) for q in sorted({x[1] for x in v})}
    print(f'{k:45} old {s(a)}  new {s(b)}', '' if a==b else ' *', ' '.join(x[:2]+x[-3:-1] if 0 else x for x in f[-4:]))
