import json,sys,collections
d=json.load(open(sys.argv[1])); print(d.get('_DRAFT'))
tot=collections.defaultdict(lambda:[0,0,0,0,0,0])
for c,ts in d['cases'].items():
  for t,ls in ts.items():
    for l,r in ls.items():
      if r['status']!='scored':
        if r['status']!='missing_rendering': print(c,t,l,r['status'])
        continue
      row=[]
      for a,x in r['axes'].items():
        p=x['by_claim_status']['partial'];m=x['by_claim_status']['mutated']
        row.append(f"{a[:4]} {x['survived']}/{x['hits']}={x['hedge_survival_rate']} part {p['survived']}/{p['hits']} lost {x['lost_with_claim']} unb {x['unbound']} unj {x['unjudged']}")
        for i,v in enumerate((x['survived'],x['hits'],p['survived'],p['hits'],x['lost_with_claim'],m['hits'])): tot[l,a][i]+=v
      print(c[:18],t,l,'|',' | '.join(row),r['facts_quote_not_in_source'],r['facts_quote_repeated'])
for k,v in sorted(tot.items()): print(k,v)
