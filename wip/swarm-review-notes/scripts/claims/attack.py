"""Attack kg.py / kg_render.py with hand-made graphs. Args: skill root."""
import json,subprocess,sys,os,pathlib
root=sys.argv[1]; tmp=pathlib.Path(sys.argv[0]).parent/'kg'
def G(nodes,edges,**k): return dict({'schema':'nested-notes-kg/v1','source_id':'s','nodes':nodes,'edges':edges},**k)
def n(i,t,x,**k): return dict({'id':i,'type':t,'text':x},**k)
def e(a,b,t): return {'from':a,'to':b,'type':t}
C=n('c','concept','Cache')
def parts(k,ordered,p='c'):
    ty='ordered-part' if ordered else 'unordered-part'
    return [n(f'{p}p{i}',ty,f'item {i}',**({'rank':i} if ordered else {})) for i in range(1,k+1)],[e(p,f'{p}p{i}','composed-of') for i in range(1,k+1)]
cases={}
cases['null']='null'; cases['list']='[]'; cases['str']='"x"'; cases['empty file']=''; cases['bad json']='{'; cases['BOM']='\ufeff'+json.dumps(G([C],[]))
cases['nodes null']=G(None,[]); cases['nodes dict']=G({'a':1},[]); cases['node str']=G(['x'],[]); cases['edges null']=G([C],None); cases['edge str']=G([C],['x'])
cases['missing nodes key']={'schema':'nested-notes-kg/v1','source_id':'s'}
cases['no source_id']={'schema':'nested-notes-kg/v1','nodes':[C],'edges':[]}
cases['text int']=G([n('c','concept',5)],[]); cases['text null']=G([n('c','concept',None)],[]); cases['id missing']=G([{'type':'concept','text':'A'}],[]); cases['id list']=G([n(['a'],'concept','A')],[]); cases['type list']=G([n('c',['concept'],'A')],[])
cases['id int']=G([n(1,'concept','A')],[])
cases['edge ref list']=G([C],[e(['c'],'c','explains')]); cases['edge type list']=G([C,n('a','attribute','Aa')],[e('c','a',['x'])])
cases['empty nodes']=G([],[]); cases['only concept']=G([C],[])
P,E=parts(11,True); cases['11 ordered']=G([C]+P,E)
for k in (9,10,22,26,27): 
    P,E=parts(k,False); cases[f'{k} unordered']=G([C]+P,E)
P,E=parts(9,False,'a'); cases['9 unordered under attr']=G([C,n('a','attribute','Limits')]+P,[e('c','a','has-attribute')]+E)
P,E=parts(10,True,'a'); cases['10 ordered under attr']=G([C,n('a','attribute','Limits')]+P,[e('c','a','has-attribute')]+E)
P,E=parts(2,True); P[0]['rank']='1'; cases['mixed ranks']=G([C]+P,E)
P,E=parts(2,True); P[0]['rank']=[1]; cases['list rank']=G([C]+P,E)
P,E=parts(2,True); P[0]['rank']=True;P[1]['rank']=1; cases['bool rank']=G([C]+P,E)
P,E=parts(2,True); P[0]['rank']=float('nan'); P[1]['rank']=float('nan'); cases['nan rank']=G([C]+P,E)
cases['newline text']=G([n('c','concept','A\n- B')],[]); cases['tab text']=G([n('c','concept','A\tB')],[]); cases['padded text']=G([n('c','concept','  A  ')],[])
cases['double space']=G([n('c','concept','A  B')],[]); cases['fence text']=G([C,n('a','attribute','Aa'),n('x','explanation','```\nx')],[e('c','a','has-attribute'),e('a','x','explains')])
cases['nbsp/u2028']=G([n('c','concept','A\u2028B')],[]); cases['emoji']=G([n('c','concept','Caf\u00e9 \U0001f600')],[]); cases['surrogate']='{"schema":"nested-notes-kg/v1","source_id":"s","edges":[],"nodes":[{"id":"c","type":"concept","text":"A \\ud800"}]}'
def ex(t,**k): return G([C,n('a','attribute','Limits'),n('x','explanation',t)],[e('c','a','has-attribute'),e('a','x','explains')])
cases['r9 semicolon expl']=ex('one thing; two things; three things'); cases['r12']=ex('runs late because the queue is full'); cases['r15 count']=G([n('c','concept','Four stages')],[]); cases['r14']=G([C,n('a','attribute','Why it fails')],[e('c','a','has-attribute')]); cases['r13']=G([C,n('a','attribute','Cache')],[e('c','a','has-attribute')])
cases['r16']=G([C,n('a','attribute','Limits'),n('x','explanation','cache fact')],[e('c','a','has-attribute'),e('c','x','explains')])
cases['parts+expl']=G([C]+parts(2,False)[0]+[n('x','explanation','cache fact')],parts(2,False)[1]+[e('c','x','explains')])
cases['64 token']=ex('x'*60); cases['62 fits']=ex('x'*54); cases['wrap marker']=ex('w'*50+' - tail and more'); cases['word a.']=ex('this limit was set by the platform team for every tier as class a. storage only')
cases['wide CJK']=ex('\u6f22'*50); cases['md marker 1.']=ex('1. first'); cases['**bold**']=G([n('c','concept','**Cache**')],[])
N=[C]; E=[]; prev='c'
for i in range(1500):
    N.append(n(f'x{i}','explanation','e')); E.append(e(prev,f'x{i}','explains')); prev=f'x{i}'
cases['deep chain 1500']=G(N,E)
cases['self loop']=G([C,n('x','explanation','x')],[e('x','x','explains')]); cases['dup edge']=G([C,n('a','attribute','Aa')],[e('c','a','has-attribute')]*2)
if __name__=='__main__':
    env=dict(os.environ)
    for k,g in cases.items():
        p=tmp/'g.json'; p.write_bytes((g if isinstance(g,str) else json.dumps(g)).encode('utf-8','surrogatepass'))
        r=[subprocess.run([sys.executable,root+'/scripts/kg_render.py',str(p)]+a,capture_output=True,text=True) for a in (['--validate-only'],['--level','deep'])]
        o=' | '.join(f"rc{x.returncode} "+(x.stdout if x.returncode==0 and x.stdout!='OK\n' and len(x.stdout)<90 else x.stdout[:3] if x.returncode==0 else x.stderr.strip().splitlines()[-1][:120]).replace('\n','\\n') for x in r)
        print(f"{k:24s} {o}")
    p=tmp/'bad.json'; p.write_bytes(b'{"a":"\xff"}')
    for a in ([str(p)],['/nonexistent'],[str(tmp)],[str(p),'--level','x']):
        x=subprocess.run([sys.executable,root+'/scripts/kg_render.py']+a,capture_output=True,text=True); print(a[0][-12:],x.returncode,x.stderr.strip().splitlines()[-1][:130])
