"""Print the violations behind INTERNAL_LINT_FAILURE for a graph."""
import sys
root=sys.argv[1]; sys.path[:0]=[root+'/scripts',root+'/tests']
import kg_render as K, json
real=K.lint_text
def spy(o):
    v=real(o)
    if v: print('   ',v); 
    if v and '-v' in sys.argv: print(o)
    return v
K.lint_text=spy
for p in sys.argv[2:]:
    if p=='-v': continue
    for lv in ('skim','standard','deep'):
        try: K.render(K.load_graph(p),lv); print(p.split('/')[-2],lv,'ok')
        except Exception as e: print(p.split('/')[-2],lv,e)
