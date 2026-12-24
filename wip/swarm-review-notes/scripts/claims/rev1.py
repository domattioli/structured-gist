import sys,time
root=sys.argv[1]; sys.path.insert(0,root+'/render'); sys.path.insert(0,root+'/tests')
import claim_list as c
A,E,D='assertion','epistemic_hedge','deontic_hedge'; P,N='affirmative','negative'
T=[("No 401 errors in the logs",A,N),("There are no 5xx errors",A,N),("Has no 2 of the 3 keys",A,N),("Peaked at No. 3 on the chart",A,P),("Ranked no. 3",A,P),("Issue No. 12 is open",A,P),("Issue no. #12 is open",A,P),("There were no 3 a.m. pages",A,N),
("Deploys shouldn't run on Friday",D,N),("Deploys shouldn’t run on Friday",D,N),("Users mustn't share keys",D,N),("Users mustn’t share keys",D,N),("You needn't restart",D,N),("You needn’t restart",D,N),("Deploys mayn't run",A,N),
("Shouldn't the job retry?",A,N),
("The agent may crash",E,P),("Clients may time out",E,P),("The client may hang",E,P),("Users may skip the survey",D,P),("Agents may stall",E,P),("Users may edit the file",D,P),("The admin may not notice",E,N),("Authors may merge their own work",D,P),
("added (not concatenated)",A,P),("Scaled per layer (not per-weight)",A,P),("Runs on Linux (not Windows)",A,P),("Cache (not warm)",A,N),("Logs are rotated, not deleted",A,P),("embeddings are summed, not concatenated",A,P),
("drift-detection follow-up, not scheduled",A,N),("auth-service — not migrating",A,N),
("The fix is not necessarily complete",E,N),
("merged, not deployed",A,N),("Implemented (not tested)",A,N),("Users may forget the password",E,P),("The need is not covered, not started",A,N),("Use ``a ` not b`` here",A,P),]
bad=0
for t,m,p in T:
    g=(c.detect_modality(t),c.detect_polarity(t))
    if g!=(m,p): bad+=1; print('X',t,g,'want',(m,p))
print(len(T),'cases',bad,'bad')
for n in(5001,20001):
    t0=time.time(); c.detect_polarity('`'*n); print(n,round(time.time()-t0,2))
