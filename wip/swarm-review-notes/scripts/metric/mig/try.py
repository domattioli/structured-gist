import json,sys,os,shutil,traceback,glob
sys.path.insert(0,os.path.dirname(__file__)); import new_mig,old_mig
W=os.path.dirname(__file__)+'/w'; shutil.rmtree(W,ignore_errors=True)
def F(i,c,q,**k): return {"id":i,"text":q,"category":c,"weight":1.5,"source_quote":q,**k}
cases={
 'half-migrated':{"facts":[F("f1","epistemic","possibly X",weight=3),F("f2","descriptive","Host is probably down"),F("f3","outcome","Latency could drop"),F("f4","","It may fail")]},
 'one-null-attaches':{"facts":[F("f1","descriptive","Host is probably down"),F("f2","outcome","runs Linux",attaches_to=None)]},
 'dangling+old':{"facts":[F("f1","descriptive","Host is probably down",attaches_to="zz")]},
 'epistemic-wrong-weight':{"facts":[F("f1","epistemic","possibly X",weight=1)]},
 'no-facts-key':{"case_id":"x"},
 'facts-null':{"facts":None},'facts-dict':{"facts":{"f1":F("f1","descriptive","may")}},'facts-str':{"facts":"may"},'fact-nondict':{"facts":["may"]},
 'quote-null':{"facts":[{"id":"f1","category":"descriptive","source_quote":None}]},
 'quote-missing':{"facts":[{"id":"f1","category":"descriptive","text":"may fail"}]},
 'no-id':{"facts":[{"category":"descriptive","source_quote":"may fail"}]},
 'cat-missing':{"facts":[{"id":"f1","source_quote":"may fail"}]},
 'cat-null':{"facts":[{"id":"f1","category":None,"source_quote":"may fail"}]},
 'top-list':[F("f1","descriptive","may")],
 'w3.0':{"facts":[F("f1","descriptive","may fail",weight=3.0),F("f2","outcome","runs",weight=3.0)]},
 'no-weight':{"facts":[{"id":"f1","category":"descriptive","source_quote":"may fail"}]},
 'unicode':{"facts":[F("f1","descriptive","caf\u00e9 \U0001f600 m\u00f6glich, may \u2028 fail")]},
 'candidate-false':{"facts":[F("f1","descriptive","may fail",epistemic_candidate=False)]},
}
def run(mod,name,data=None,raw=None,ro=False):
    d=f"{W}/{mod.__name__}/{name}"; os.makedirs(d); p=d+'/gold.json'
    open(p,'wb').write(raw if raw is not None else json.dumps(data,ensure_ascii=False).encode())
    b0=open(p,'rb').read()
    if ro: os.chmod(p,0o444)
    try:
        r=mod.migrate_gold_json(p); b1=open(p,'rb').read(); r2=mod.migrate_gold_json(p); b2=open(p,'rb').read()
        facts=json.loads(b1)
        fs=facts.get('facts') if isinstance(facts,dict) else None
        short=[(f.get('id'),f.get('category'),f.get('weight'),'cand' if f.get('epistemic_candidate') else '') for f in fs] if isinstance(fs,list) and all(isinstance(f,dict) for f in fs) else ''
        return f"changed={r[0]} idem={b1==b2} untouched={b0==b1} {short} logs={r[1]}"
    except Exception as e:
        return f"{type(e).__name__}: {e} | file intact={open(p,'rb').read()==b0}"
for n,d in cases.items():
    print('##',n)
    for m in(old_mig,new_mig): print('  ',m.__name__,run(m,n,d))
base=json.dumps({"facts":[F("f1","descriptive","may fail")]},indent=2)
for n,raw in {'crlf-old':base.replace('\n','\r\n').encode(),'bom':b'\xef\xbb\xbf'+base.encode(),'crlf-new-schema':json.dumps({"facts":[F("f1","epistemic","may fail")]},indent=2).replace('\n','\r\n').encode(),'empty':b'','trunc':base[:40].encode(),'dupkeys':b'{"facts":[{"id":"f1","category":"descriptive","weight":1,"weight":2,"source_quote":"may"}]}','nan':b'{"facts":[{"id":"f1","category":"descriptive","weight":NaN,"source_quote":"may"}],"x":NaN}'}.items():
    print('##',n)
    for m in(old_mig,new_mig): print('  ',m.__name__,run(m,n,raw=raw))
print('## readonly uid',os.getuid())
for m in(old_mig,new_mig): print('  ',run(m,'ro',cases['half-migrated'] if 0 else {"facts":[F("f1","descriptive","may fail")]},ro=True))
print('## what the skip hides in the 10 real files')
for p in sorted(glob.glob(sys.argv[1]+'/*/*/gold.json')):
    g=json.load(open(p,encoding='utf-8')); fs=g['facts']
    hid=[]
    if new_mig.uses_new_schema(fs):
        for f in fs:
            f2=dict(f); c,l=new_mig.migrate_fact(f2,'',f['id'])
            if c: hid.append((f['id'],f['category'],f['weight'],'->',f2['category'],f2['weight'],f2.get('epistemic_candidate')))
    print(p.split('/')[-2],'new-schema' if new_mig.uses_new_schema(fs) else 'old',hid,[ (f['id'],f['weight']) for f in fs if f['category']=='epistemic'])
