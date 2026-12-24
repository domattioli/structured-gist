import sys
root=sys.argv[1]; sys.path.insert(0,root+'/render'); sys.path.insert(0,root+'/tests')
import claim_list as c
A,E,D='assertion','epistemic_hedge','deontic_hedge'; P,N='affirmative','negative'
T=[
("Registrar is likely Squarespace",E,P),("Deploys must not run on Friday",D,N),
("The cache isn't warm",A,N),("The cache isn’t warm",A,N),("It never ran",A,N),("The tool cannot fail",A,N),
("The tool can scan files",A,P),("Neither job ran",A,N),("No tests ran",A,N),("The script has no tests",A,N),
("Released in May 2026",A,P),("May 2026 release",A,P),("Ships 5 May",A,P),("May asks for a buyback",A,P),("Peaked at No. 3 on the chart",A,P),
("Not only faster but smaller",A,P),("It is not only fast",A,P),("Set `not null` on the column",A,P),
('The label "must not deploy" was removed',A,P),("Deploys **must not** run",D,N),("Deploys **must** _not_ run",D,N),
("Deploys without approval are blocked",A,P),("Runs without a lockfile",A,P),("Without approval",A,N),("The host is without power",A,N),
("Without the index, the query slowed",A,P),
("If the token is not set, the job fails",A,P),("The job fails if the token is not set",A,P),("Uses a flag that must be set",A,P),
("Logs show that the cache was not warm",A,N),("Uses the API, not the CLI",A,P),("Column is not-null",A,P),("Answers yes or no",A,P),
("Takes no more than 5 seconds",A,P),("Runs no longer than 5 minutes",A,P),("The tool no longer runs",A,N),
("Should the job fail, retry it",A,P),("The job should retry",D,P),("The fix required two commits",A,P),("Node 18 is required",D,P),("API key required",D,P),
("All required fields are present",A,P),("Redis is optional",D,P),("cache (optional)",D,P),("Complex examples MAY remain in prose",D,P),
("The cache may be stale",E,P),("Users may skip the survey",D,P),("Timeout errors may spike",E,P),("May run twice",E,P),("The field may be omitted",D,P),
("Deploys should probably wait",E,P),("Registrar is unconfirmed",E,P),("The job appears to hang",E,P),("The logo appears in the header",A,P),
("Could not reproduce the crash",A,N),("It could be a DNS issue",E,P),("All outcomes are equally likely",A,P),
("Cause not yet confirmed",E,N),("The team must decide whether the cache might be stale",D,P),('"Deploys must not run on Friday"',D,N),
("The job won't stop",A,N),("Runs on Linux; does not run on Windows",A,N),("auth-service — not migrating",A,N),
("the users' data isn't 'ready'",A,N),
]
bad=0
for t,m,p in T:
    g=(c.detect_modality(t),c.detect_polarity(t))
    if g!=(m,p): bad+=1; print('X',t,g,'want',(m,p),'|',c._claim_clauses(t))
print(len(T),'cases',bad,'bad')
