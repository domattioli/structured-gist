import sys,json
root=sys.argv[1]; sys.path.insert(0,root+'/render'); sys.path.insert(0,root+'/tests')
import claim_list as c
S=json.load(open('/tmp/claude-0/s/571407015101/scratchpad/claims/'+sys.argv[2]))
neg=set(map(int,sys.argv[3].split(','))); deo=set(map(int,sys.argv[4].split(','))); epi=set(map(int,sys.argv[5].split(',')))
fp=fn=me=0; hit=0; mo=0
for i,(f,t) in enumerate(S):
    p=c.detect_polarity(t)=='negative'; m=c.detect_modality(t)
    w='deontic_hedge' if i in deo else 'epistemic_hedge' if i in epi else 'assertion'
    if p and i in neg: hit+=1
    if p and i not in neg: fp+=1; print('POL-FP',i,t[:200],'|',c._claim_clauses(t)[:160])
    if not p and i in neg: fn+=1; print('POL-FN',i,t[:200],'|',c._claim_clauses(t)[:160])
    if m!=w: me+=1; print('MOD',i,m,'want',w,t[:200])
    elif w!='assertion': mo+=1
print(f'n={len(S)} polarity: {hit} true neg, {fp} false neg-label, {fn} missed; modality: {mo} hedges right, {me} wrong')
