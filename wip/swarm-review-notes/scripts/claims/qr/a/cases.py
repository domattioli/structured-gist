import sys
sys.path.insert(0,'/home/user/structured-gist/.claude/worktrees/agent-a53ef4c02e424451a/skills/structured-gist/tests')
import qualifier_check as q
C=[ # (expected first outcome list, source, outline)
('D','Deploys do not run on Friday.','- Deploys\n    I. run on Friday\n    II. not reviewed on Monday'),
('D','Deploys do not run on Friday.','- Deploys run on Friday\n- Rollbacks\n    a. do not need approval'),
('D','Deploys do not run on Friday.','- Schedule\n    ↪ deploys run on Friday; rollbacks do not need approval'),
('K','Deploys do not run on Friday.','- Deploys\n    ▸ Friday\n        ↪ do not run'),
('K','Deploys do not run on Friday.','- Friday\n    ▸ Deploys\n        ↪ none'),
('K','Deploys do not run on Friday.','- Deploys\n    a. run on Friday\n        ↪ not allowed'),
('K','Deploys do not run on Friday.','- Deploys\n    a. run on Friday\n    ▸ Certainty\n        ↪ not confirmed'),
('D','Deploys don’t run on Friday.','- Deploys run on Friday'),
('K','Deploys don’t run on Friday.','- Deploys don\'t run on Friday'),
('K','The API is not available.','- API unavailable'),
('K','The API is not available.','- API\n    a. unavailable'),
('D','The API is not available.','- API\n    a. available'),
('K','The outage was not unavoidable.','- Outage\n    a. avoidable'),
('D','The API is not unavailable.','- API unavailable'),
('K','The API is not unavailable.','- API available'),
('D','Only admins can delete repositories.','- Admins\n    a. can delete repositories'),
('K','Only admins can delete repositories.','- Admins only\n    a. can delete repositories'),
('D','Deletion is for admins only.','- Deletion\n    a. for admins'),
('','The tool not only lints outlines but also renders claim lists.','- Tool\n    a. lints outlines\n    b. renders claim lists'),
('D','The migration may lose rows.','- Migration\n    a. loses rows'),
('D','The migration may lose rows.','- Migration loses rows'),
('K','The migration may lose rows.','- Migration\n    a. could lose rows'),
('','The release ships in May 2026.','- Release ships in 2026'),
('','May 2026 is the release month.','- Release month is 2026'),
('','Step No. 3 restarts the server.','- Step 3 restarts server'),
('D','Deploys run nightly unless the freeze flag is set.','- Deploys\n    a. run nightly'),
('K','Deploys run nightly unless the freeze flag is set.','- Deploys\n    a. run nightly\n        ↪ unless the freeze flag is set'),
('K','Deploys run nightly unless the freeze flag is set.','- Deploys\n    a. run nightly\n    b. freeze flag skips them'),
('D','Unless the freeze flag is set, deploys run nightly.','- Deploys run nightly'),
('D','All services restart except billing.','- All services restart'),
('D','All services restart (except billing).','- Services\n    a. all restart'),
('K','All services restart except billing.','- Services restart\n    ↪ billing is exempt'),
('D','Backups are never encrypted.','- Backups\n    a. encrypted'),
('D','The job runs without network access.','- Job\n    a. runs with network access'),
('A','The job runs without network access.','- Job\n    a. runs nightly'),
('D','Do not use `--no-verify` on main.','- Commit rules\n    a. use `--no-verify` on main'),
('K','Do not use `--no-verify` on main.','- Commit rules\n    a. do not use `--no-verify` on main'),
('A','The cache is not shared.','- Deploy target\n    a. three regions'),
('D','Neither the API nor the worker retries requests.','- API retries requests'),
('K','The worker cannot read secrets.','- Worker\n    a. can\'t read secrets'),
('D','The worker cannot read secrets.','- Worker\n    a. can read secrets'),
('D','The worker can not read secrets.','- Worker reads secrets'),
('D','auth-service is explicitly not going to be migrated.','- Services\n    C. auth-service — explicitly migrating\n        ▸ Rationale\n            iii. risk not justified by benefit'),
('K','billing has not started yet.','- Billing starts next week'),
('D','The database was not the bottleneck.','- Database\n    a. the bottleneck'),
('D','The database was not the bottleneck.','- Database was the bottleneck'),
('D','Timeouts are not a cause of the outage.','- Outage\n    ▸ Causes\n        a. timeouts'),
('','Is the API not available?','- API available'),
('D','Do not cancel the subscription.','- Steps\n    I. cancel the subscription'),
('D','Never deploy on Friday.','- Deploy on Friday'),
('D','No restarts happen on Friday.','- Restarts happen on Friday'),
('D','The check covers only the first fence.','- Check\n    a. covers the first fence'),
]
bad=0
for e,s,o in C:
    fs=q.check_text(s,'```text\n'+o+'\n```')
    got=''.join({'kept':'K','dropped':'D','absent':'A'}[f.outcome] for f in fs)
    ok = got==e or (len(e)==1 and got and set(got)=={e})
    if not ok: bad+=1; print('exp',e or '-','got',got or '-','|',s,'|',o.replace('\n',' / '))
print(len(C),'cases',bad,'bad')
