import json,sys
d=json.load(open('scoring/hedge_lexicon.json'))
prune={'can','about','around','some','many','quite','rather','question','doubt'}
for k,v in d.items():
    if not k.startswith('_'): v['terms']=[t for t in dict.fromkeys(v['terms']) if t not in prune]
d['deontic_modals']={'axis':'deontic','terms':['must','shall','should','may','required','optional']}
json.dump(d,open(sys.argv[1],'w'),indent=1)
