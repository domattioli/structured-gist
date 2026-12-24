import sys; sys.path.insert(0,sys.argv[1]+"/q/skills/structured-gist/render"); import claim_list as C
M={"assertion":"a","epistemic_hedge":"e","deontic_hedge":"d"}
T="""not only fast but cheap|a a
The API is not only slow, it is not safe|n a
not just the CLI fails|a a
No. 3 is broken|a a
Build no. 3 passed|a a
no 3rd party access|n a
No 5xx errors were seen|n a
no 2FA is set up|n a
Released in May 2026|a a
May 2026 release|a a
May was slow|a a
May releases are paused|a a
May be slow under load|a e
May break old clients|a e
May cause data loss|a e
May lose data|a e
May pass on retry|a e
May miss events|a e
May need a restart|a e
You may not deploy on Friday|n d
Users may see stale data|a e
The user may lose data|a e
The user may already have access|a e
The agent may crash|a e
Clients may time out|a e
Callers may receive an error|a e
Clients may get duplicate events|a e
Users may hit rate limits|a e
Members may disagree|a e
The author may be wrong|a e
Users may skip this step|a d
The key may be reused|a d
Data may be dropped during failover|a e
Messages may be dropped under load|a e
The job may be run twice by accident|a e
The two may only differ in case|a e
It cannot scale|n a
It can scale|a a
It can't scale|n a
It can\u2019t scale|n a
The host cant be reached|n a
It won\u2019t start|n a
Deploys mustn't run on Friday|n d
Deploys mustn\u2019t run on Friday|n d
Runs without root|a a
Works without network access|a a
The host is without power|n a
no longer supported|n a
The API is no longer supported|n a
nothing but noise|a a
There is nothing left to do|n a
He said "not now" twice|a a
The flag is `not null`|a a
Set `must` in the config|a a
"Deploys must not run"|n d
Deploys must not run on Friday|n d
You need not restart|n d
You don't need to restart|n d
You do not have to restart|n d
No restart is required|n d
No approval needed|n d
A restart is not required|n d
Restart required|a d
The backup never ran|n a
Never deploy on Friday|n a
Do not deploy|n a
Not yet confirmed|n e
The cause is not confirmed|n e
The cause is unknown|a e
It is unclear why it failed|a e
Unclear if this holds|a e
Whether it works is unclear|a e
Probably not the DNS|n e
The DB is likely not the cause|n e
Likely DNS|a e
Not likely to recur|n e
Backups should be tested|a d
The rollback should take 5 minutes|a e
We should be done by Friday|a e
It could be the cache|a e
It could not start|n a
It can fail|a a
Users can only read|a a
It is supposed to retry|a d
The team is not allowed to deploy|n d
Deploys are forbidden|a d
The cron job is off, not deleted|a a
Uses Redis, not Postgres|a a
The DB, not the cache, was the cause|a a
It is Redis but not Postgres that failed|a a
It runs daily but does not retry|n a
It runs, but not on Fridays|a a
It failed because the key was not set|a a
If the key is not set, it fails|a a
It fails when no key is set|a a
It does not fail when the key is set|n a
The report says the cause is not known|n e
The test shows that the cache is not used|n a
The key that must be set is X|a a
Neither job ran|n a
None of the jobs ran|n a
All but none failed|a a
Hardly any job ran|a a
no-op on restart|a a
Not-null check added|a a
non-blocking call|a a
Backups are optional|a d
Two-factor login is required|a d
The fix required two commits|a a
All required fields are set|a a
Must-have feature|a a
Likely cause: DNS|a e
It seems slow|a e
This suggests a leak|a e
Maybe a leak|a e
It is possible that it leaks|a e
A possible leak|a e
Possible cause: DNS|a e
It might not work|n e
It may not work|n e
It MAY retry|a d
It MUST NOT retry|n d
It "must" retry|a d
The \u201cnot found\u201d page works|a a
The job's not running|n a
The job isn\u2019t running|n a
the site ain't up|n a
We don't know the cause|n e
The cause is not yet known|n e
I doubt it works|a e
No doubt it works|a a
It is no worse than before|a a
It has no more than 5 users|a a
No more than 5 users can log in|a a
There is no more disk space|n a
No fewer than 3 nodes|a a
Not all jobs ran|n a
Not every job ran|n a
Nobody knows why it failed|n e
**Never** delete logs|n a
*Not* deployed|n a
Deployed? No|n a
No: the job failed|n a
Answer: no|n a
Status: not deployed|n a
Tests pass; deploy does not|n a
The server (not the client) failed|a a
The server (the one that was not patched) failed|a a
No, the cache is fine|a a
The token must be rotated, not deleted|a d
Do deploys need approval?|a a
Node.js must be 18+|a d
v2.0 is not out|n a
The cat's owner's not home|n a""".split("\n")
bad=0
for l in T:
    t,w=l.rsplit("|",1); t=t.encode().decode("unicode_escape").encode("latin-1","ignore").decode("latin-1") if False else t.replace("\\u2019","\u2019").replace("\\u201c","\u201c").replace("\\u201d","\u201d"); p,m=w.split()
    gp="n" if C.detect_polarity(t)=="negative" else "a"; gm=M[C.detect_modality(t)]
    if (gp,gm)!=(p,m): bad+=1; print(f"{t:52} want {p} {m} got {gp} {gm}")
print(len(T),"cases,",bad,"differ")
import time
for n,g in {"quotes":'"a '*20000,"parens":"(a b c "*20000,"backticks":"`a "*20000,"that":"that is "*20000,"not ,":", not x "*20000,"adv":"is "+"not "*20000,"``":"`"*20001,"underscore":"_"*20000+"a","ofs":"May "*20000,"(":"( "*20000,"be not":"is not only "*20000}.items():
    s=time.time(); C.detect_polarity(g); C.detect_modality(g); d=time.time()-s
    if d>0.3: print("SLOW",n,len(g),round(d,2))
