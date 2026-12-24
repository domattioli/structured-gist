"""claim list + kg render outputs: dev vs ll tree, every md/kg.json"""
import subprocess,sys,json,pathlib,hashlib
d=sys.argv[1]; R=pathlib.Path(f'/tmp/claude-0/s/571407015101/scratchpad/claims/qr/{d}/skills/structured-gist')
sys.path[:0]=[str(R/'scripts'),str(R/'render'),str(R/'tests')]
import claim_list as c, kg_render as K
out={}
for p in sorted(R.rglob('*.md')):
    if 'letter_list' in p.name: continue
    try: out[str(p.relative_to(R))]=hashlib.md5(c.render_claim_list(p.read_text(encoding='utf-8')).encode()).hexdigest()
    except Exception as e: out[str(p.relative_to(R))]=repr(e)
for p in sorted(R.rglob('*.json')):
    if p.name!='kg.json' and 'fixtures/kg' not in str(p): continue
    for l in('skim','standard','deep'):
        try: out[f'{p.relative_to(R)}:{l}']=K.render(K.load_graph(str(p)),l)
        except Exception as e: out[f'{p.relative_to(R)}:{l}']=str(e)
json.dump(out,open(f'/tmp/claude-0/s/571407015101/scratchpad/claims/qr/out_{d}.json','w'),sort_keys=True); print(d,len(out))
