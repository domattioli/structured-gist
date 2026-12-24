import sys,time,random
sys.path.insert(0,'/home/user/structured-gist/.claude/worktrees/agent-a479550f4c83916f3/skills/structured-gist/tests')
from qualifier_check import check_text
random.seed(1)
V=['w'+''.join(random.choice('abcdefghij') for _ in range(5)) for _ in range(800)]
def sent(): 
    a=random.sample(V,7); return f"The {a[0]} {a[1]} does {random.choice(['not','','','only','never'])} {a[2]} the {a[3]} {a[4]} of {a[5]} {a[6]}."
src='\n\n'.join(' '.join(sent() for _ in range(5)) for _ in range(640))
rows=['- Top']
for i in range(1000): rows+=[f'    I. {random.choice(V)} {random.choice(V)}','        a. '+' '.join(random.sample(V,4)),'            ↪ '+' '.join(random.sample(V,6))]
T={'205KB x 3000 nodes':(src,'\n'.join(rows)),
 'not x 20000':('not '*20000+'end.','- not end'),
 'not word x 20000':('not alpha '*20000+'.','- alpha'),
 'commas x 20000':('a word, '*20000+'does not run.','- word runs'),
 'one paragraph 200KB':(src.replace('\n\n','\n'),'- Top\n    a. thing'),
 'backticks 40000':('`'*40000+' not run','- run'),
 'comment opens 20000':('<!-- '*20000+' does not run','- run'),
 'flat outline 20000':('The job does not run on Friday.','- Top\n'+'\n'.join(f'    a. item {i}' for i in range(20000)))}
only=sys.argv[1:] 
for n,(s,o) in T.items():
    if only and not any(x in n for x in only): continue
    t=time.time(); r=check_text(s,o); print(f'{n:24} {len(s)//1000:4} KB  {len(r):6} findings  {time.time()-t:6.1f} s',flush=True)
