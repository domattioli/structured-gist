import json,sys; from collections import Counter
S="/tmp/claude-0/s/571407015101/scratchpad/harness/"; a=json.load(open(S+sys.argv[1]));b=json.load(open(S+sys.argv[2])); c=Counter(); ex={}
for k in a:
    x,y=a[k],b[k]
    kx=x[0] if x[0]=="ok" else x[1]; ky=y[0] if y[0]=="ok" else y[1]
    t=(kx,ky,"same" if x[:2]==y[:2] else ("text differs" if kx==ky=="ok" else "")); c[t]+=1; ex.setdefault(t,k)
for t,n in c.most_common(): print(n,t,"e.g.",ex[t])
print("lint violations in emitted:",sum(y[2] for y in b.values() if y[0]=="ok"))
w=[y[3] for y in b.values() if y[0]=="err" and y[1]=="ERR_TEXT_RULE"]; print("ERR_TEXT_RULE names right node:",sum(w),"of",len(w))
