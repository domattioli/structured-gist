import sys,time
sys.path.insert(0,'/home/user/structured-gist/.claude/worktrees/agent-a479550f4c83916f3/skills/structured-gist/tests')
from qualifier_check import check_text
w=lambda o:'```text\n'+o+'\n```'
C=[('2a K','Do not restart the primary unless both replicas are healthy.','- Primary\n    a. restart only if both replicas are healthy'),
('2a flat K','Do not restart the primary unless both replicas are healthy.','- Restart the primary only if both replicas are healthy'),
('2b K','The job does not start until the lock is free.','- Job\n    a. starts once the lock is free'),
('2c K','The job does not start until the lock is free.','- Job starts after the lock is free'),
('2d D','The job does not start until the lock is free.','- Job\n    a. starts'),
('3 KD','Do not delete the old bucket unless the audit is finished.','- Old bucket\n    a. do not delete the old bucket'),
('3 KK','Do not delete the old bucket unless the audit is finished.','- Old bucket\n    a. do not delete the old bucket\n        ↪ unless the audit is finished'),
('3 KK','Do not delete the old bucket unless the audit is finished.','- Old bucket\n    a. do not delete the old bucket\n        ↪ finished audit lifts the ban'),
('4 D','No 401 errors appear.','- 401 errors appear'),('4 -','Step No 3 restarts the server.','- Step 3 restarts server'),('4 -','No. 3 restarts the server.','- 3 restarts server'),
('5 D','Deploys do not run on Friday.','- Policy\n    ▸ Deploys run on Friday\n        ↪ see calendar')]
for n,s,o in C: print(n.ljust(10),[f.outcome for f in check_text(s,w(o))],'|',s,'|',o.replace('\n',' / '))
