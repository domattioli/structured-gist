import sys
sys.path.insert(0,'/home/user/structured-gist/.claude/worktrees/agent-a479550f4c83916f3/skills/structured-gist/tests')
import qualifier_check as q
# second set, written after the last tuning step; never tuned on
B=[
("The scheduler does not guarantee ordering, so consumers must sort events themselves.","- Scheduler\n    a. ordering left to consumers\n        ↪ they sort events"),
("Snapshots are kept only for paid accounts.","- Snapshots\n    a. paid accounts\n        ↪ free accounts get none"),
("The CLI may print warnings to stderr.","- CLI\n    a. occasional warnings on stderr"),
("No data was lost during the failover.","- Failover\n    a. all data intact"),
("The proxy retries unless the request is a POST.","- Proxy\n    a. retries idempotent requests\n    b. POST not retried"),
("The new index did not improve latency; it improved throughput.","- New index\n    a. throughput improved\n    b. latency flat"),
("The bot cannot merge pull requests. Maintainers merge pull requests.","- Pull requests\n    a. maintainers merge\n    b. bot has no merge rights"),
("Backups never leave the region.","- Backups\n    a. stay in region"),
("The parser reads the header without loading the body.","- Parser\n    a. reads header first\n        ↪ body stays unloaded"),
("Not every test needs a fixture.","- Tests\n    a. some need a fixture"),
("The beta excludes mobile clients. Desktop clients are in the beta.","- Beta\n    a. desktop clients\n    b. mobile clients left out"),
("We might drop Python 3.8 support in the next release.","- Python 3.8\n    a. support under review for next release"),
("The review isn't blocking; merge when CI is green.","- Review\n    a. advisory\n- Merge\n    a. when CI is green"),
("Neither replica was behind when the primary failed.","- Primary failure\n    a. both replicas current"),
("The lock is held only while the file is written.","- Lock\n    a. held during file write"),
("The worker doesn't cache tokens. The gateway caches tokens for an hour.","- Token caching\n    a. gateway\n        ↪ one hour\n    b. worker\n        ↪ no cache"),
("The audit found no critical issues but listed three minor issues.","- Audit\n    a. three minor issues\n    b. zero critical"),
("Do not delete the lock file by hand. Run the unlock command.","- Stuck lock\n    a. run the unlock command\n        ↪ manual delete is unsafe"),
("The estimate does not include taxes.","- Estimate\n    a. before taxes"),
("Everything except the docs site is behind the VPN.","- VPN\n    a. covers everything\n        ↪ docs site public"),
]
D=[
("The cache is not encrypted at rest.","- Cache\n    a. encrypted at rest"),
("The migration does not lock the users table.","- Migration\n    a. locks the users table"),
("The endpoint never returns partial results.","- Endpoint\n    a. returns partial results"),
("Only the owner can rotate the signing key.","- Signing key\n    a. owner can rotate it"),
("Reports are visible only to managers.","- Reports\n    a. visible to managers"),
("The patch may break older clients.","- Patch\n    a. breaks older clients"),
("The importer might skip empty rows.","- Importer\n    ▸ Empty rows\n        ↪ skips them"),
("Uploads are free unless they exceed one gigabyte.","- Uploads\n    a. free"),
("The tests pass on every platform except Windows.","- Tests\n    a. pass on every platform"),
("The client works without an account.","- Client\n    a. needs an account"),
("Feature flags are not evaluated on the client.","- Feature flags\n    ↪ evaluated on the client"),
("The release was not signed.","- Release\n    a. signed"),
("There is no fallback for the payment provider.","- Payment provider\n    a. fallback exists"),
("Staging cannot reach the production database.","- Staging\n    a. reaches the production database"),
("The timeout isn't configurable.","- Timeout\n    a. configurable"),
("Webhooks are not retried after a 4xx response.","- Webhooks\n    ▸ Retry policy\n        i. retried after a 4xx response"),
("Logs may contain email addresses.","- Logs\n    ▸ Content\n        ↪ email addresses"),
("The job only processes new files.","- Job\n    a. processes new files"),
("The vendor has not confirmed the fix.","- Vendor\n    a. confirmed the fix"),
("The feature is not a replacement for backups.","- Feature\n    ↪ replacement for backups"),
]
w=lambda o:'```text\n'+o+'\n```'
fp=[(s,o) for s,o in B if any(f.outcome=='dropped' for f in q.check_text(s,w(o)))]
hit=[(s,o) for s,o in D if any(f.outcome=='dropped' for f in q.check_text(s,w(o)))]
print('benign flagged',len(fp),'/',len(B)); [print('  FP',s,'|',o.replace('\n',' / ')) for s,o in fp]
print('drops caught',len(hit),'/',len(D)); [print('  MISS',s,'|',o.replace('\n',' / '),[f.outcome for f in q.check_text(s,w(o))]) for s,o in D if (s,o) not in hit]
