import subprocess,sys,json
S='/tmp/claude-0/s/571407015101/scratchpad/claims'
code="import sys,json; r=sys.argv[1]; sys.path[:0]=['%s',r+'/render',r+'/tests']; from merged import merged; import claim_list as c; json.dump([(t,c.detect_modality(t),c.detect_polarity(t)) for _,t in merged('.')],sys.stdout)"%S
a,b=[json.loads(subprocess.run([sys.executable,'-c',code,r],capture_output=True,text=True).stdout) for r in(S+'/oldq','.')]
n=0
for x,y in zip(a,b):
    if x!=y: n+=1; print(x[1][:4],x[2][:3],'->',y[1][:4],y[2][:3],'|',x[0][:300])
print(len(a),'claims',n,'changed')
