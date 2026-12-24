import json,sys,subprocess
def flat(o,p=""):
    if isinstance(o,dict):
        for k,v in o.items(): yield from flat(v,p+"/"+k)
    elif isinstance(o,list): yield p,json.dumps(o)
    else: yield p,o
f=sys.argv[1]; ref=sys.argv[2]
old=dict(flat(json.loads(subprocess.check_output(["git","show",f"{ref}:{f}"])))); new=dict(flat(json.load(open(f))))
ch=[(k,old.get(k),new.get(k)) for k in sorted(set(old)|set(new)) if old.get(k)!=new.get(k) and isinstance(old.get(k,new.get(k)),(int,float,type(None)))]
print(f.split("/")[-1],"numeric keys changed:",len(ch))
for c in ch[:int(sys.argv[3])]: print("  ",*c)
