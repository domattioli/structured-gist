import sys,importlib.util,pathlib,tempfile
def load(d):
    p=f'{d}/skills/structured-gist/benchmarks/semantic-compression/scoring/structural_linkage.py'
    s=importlib.util.spec_from_file_location('m'+d,p); m=importlib.util.module_from_spec(s); sys.modules['m'+d]=m; s.loader.exec_module(m); return m
O,N=load('dev'),load('linkage')
def t(name,body):
    f=pathlib.Path(tempfile.mkdtemp())/'a.md'; f.write_text('```text\n'+body+'\n```\n',encoding='utf-8')
    for l,m in (('old',O),('new',N)):
        try: r=[(k[-1],[(x.marker_family,x.sibling_index) for x in v]) for k,v in m.parse_outline(f).items()]
        except Exception as e: r=f'{type(e).__name__}: {e}'
        print(name,l,r)
t('wrap I.','- Plan\n    a. Choose plan A or plan\n    I. Then go')
t('wrap J. Smith','- Paper\n    ↪ written by\n    J. Smith in 2020')
t('wrap vitamin C.','- Diet\n    I. Take vitamin\n    C. Then rest\n    II. Sleep')
t('wrap grade D.','- Exam\n    ▸ got a\n    D. Retake it')
t('roman to C at top','- X\n    A. a\n    B. b\n    C. c\n    D. d')
t('starts with C','- X\n    C. c\n    D. d')
t('lower nominal c d','- X\n    ▸ y\n        a. a\n        b. b\n        c. c\n        d. d\n        i. nine')
t('nested XL','- X\n    XL. forty')
t('CI', '- X\n    ↪ runs in\n    CI. Then stops')
