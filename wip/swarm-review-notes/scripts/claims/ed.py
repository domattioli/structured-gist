import sys
class F:
    def __init__(s,p): s.p=p; s.s=open(p,encoding='utf-8').read()
    def r(s,a,b,n=1):
        assert s.s.count(a)==n,(s.s.count(a),a); s.s=s.s.replace(a,b)
    def w(s): open(s.p,'w',encoding='utf-8').write(s.s)
bar='# '+'='*76+'\n'
R='skills/structured-gist/scripts/kg_render.py'; T='skills/structured-gist/tests/test_kg.py'; M='skills/structured-gist/reference/kg-mode.md'
