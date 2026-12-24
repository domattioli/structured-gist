import sys,json
sys.path.insert(0,'/tmp/claude-0/s/571407015101/scratchpad/claims')
root=sys.argv[1]
sys.path.insert(0,root+'/render'); sys.path.insert(0,root+'/tests')
from corpus import outlines
import claim_list as c
for n,b in outlines(root):
    for l in c.render_claim_list(b).splitlines():
        r=json.loads(l); r['file']=n; print(json.dumps(r,ensure_ascii=False))
