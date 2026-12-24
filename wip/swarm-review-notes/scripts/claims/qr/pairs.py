"""30 fresh pairs, written before reading the checker. (name, word, source, outline)"""
def o(s): return '```text\n'+s.strip('\n')+'\n```\n'
FAITHFUL=[
('f01','not',"The nightly export job does not copy attachments. It writes one CSV file per table and uploads the files to the archive bucket.",o("""
- Nightly export
    ▸ Output
        a. one CSV per table
        b. upload to archive bucket
    ▸ Limit
        ↪ attachments are not copied
""")),
('f02','not',"Refunds are not available for gift cards. Customers can move the remaining balance to another account by calling support.",o("""
- Gift cards
    ▸ Refunds
        ↪ unavailable
    ▸ Balance transfer
        ↪ support moves the remaining balance to another account
""")),
('f03','not',"The scheduler never retries a failed payment. A person reviews every failed payment the next morning.",o("""
- Failed payments
    ▸ Scheduler
        ↪ no retry of a failed payment
    ▸ Review
        ↪ a person checks each one the next morning
""")),
('f04','only',"Only administrators can delete a workspace. Editors can rename a workspace and invite new members.",o("""
- Workspace rights
    ▸ Administrators
        ↪ the sole role that can delete a workspace
    ▸ Editors
        a. rename a workspace
        b. invite new members
""")),
('f05','only',"The sensor reports only when the door opens. It sleeps the rest of the time to save battery power.",o("""
- Door sensor
    ▸ Reporting
        ↪ sends a report only on door opening
    ▸ Battery
        ↪ sleeps the rest of the time
""")),
('f06','only',"The free plan includes only two projects. The paid plan includes unlimited projects and daily backups.",o("""
- Plans
    ▸ Free
        ↪ two projects at most
    ▸ Paid
        a. unlimited projects
        b. daily backups
""")),
('f07','may',"The migration may lock the orders table for several minutes. We will run it on Sunday at 03:00 when traffic is lowest.",o("""
- Migration
    ▸ Risk
        ↪ the orders table may be locked for
        several minutes
    ▸ Timing
        ↪ Sunday at 03:00, lowest traffic
""")),
('f08','may',"The outage might have started in the load balancer. The team is still comparing the logs from both regions.",o("""
- Outage
    ▸ Possible origin
        ↪ load balancer
    ▸ Status
        ↪ logs from both regions still being compared
""")),
('f09','may',"Older phones may show the page more slowly. The new images are 40 percent smaller than the old ones.",o("""
- Page speed
    ▸ Older phones
        ↪ the page could load more slowly
    ▸ Images
        ↪ 40 percent smaller than before
""")),
('f10','unless',"The server deletes session files after 30 days unless the user has pinned them. Pinned files stay until the account is closed.",o("""
- Session files
    ▸ Unpinned
        ↪ the server deletes them after 30 days
    ▸ Pinned
        ↪ kept until the account is closed
""")),
('f11','unless',"Do not restart the primary node unless both replicas are healthy. The dashboard shows replica health in the top row.",o("""
- Primary restart
    ▸ Condition
        ↪ restart the primary node only if both
        replicas are healthy
    ▸ Replica health
        ↪ top row of the dashboard
""")),
('f12','unless',"Invoices are sent by email unless the client asks for paper. Paper invoices cost two euros each.",o("""
- Invoices
    ▸ Default
        ↪ sent by email unless the client asks for paper
    ▸ Paper
        ↪ two euros each
""")),
('f13','except',"All endpoints require a token except the health check. Tokens expire after one hour and must be renewed.",o("""
- API access
    ▸ Token
        ↪ required on all endpoints, except
        the health check
    ▸ Expiry
        ↪ one hour, then renew
""")),
('f14','except',"The office is open every day except Friday. Visitors must sign in at the front desk.",o("""
- Office
    ▸ Opening days
        ↪ every day but Friday
    ▸ Visitors
        ↪ sign in at the front desk
""")),
('f15','not',"The cache is not shared between regions, and the queue is shared between regions. Each region has its own database.",o("""
- Regions
    ▸ Shared
        ↪ the queue
    ▸ Separate
        a. the cache
        b. the database
""")),
]
DROPPED=[
('d01','not',"The backup script does not include the uploads folder. It runs every night at two and keeps seven copies.",o("""
- Backup script
    ▸ Scope
        ↪ includes the uploads folder
    ▸ Schedule
        ↪ every night at two, seven copies kept
""")),
('d02','not',"The patch did not fix the memory leak in the parser. The parser still grows by 5 MB per hour.",o("""
- Patch
    ▸ Memory leak
        ↪ fixed in the parser
    ▸ Growth
        ↪ parser grows by 5 MB per hour
""")),
('d03','not',"Contractors cannot approve purchase orders. Managers approve purchase orders up to 5,000 dollars.",o("""
- Purchase orders
    ▸ Contractors
        ↪ can approve purchase orders
    ▸ Managers
        ↪ approve up to 5,000 dollars
""")),
('d04','only',"The discount applies only to annual subscriptions. Monthly subscriptions renew at the full price.",o("""
- Discount
    ▸ Scope
        ↪ applies to annual subscriptions
    ▸ Monthly
        ↪ renew at the full price
""")),
('d05','only',"Only the release manager can publish to the production registry. Developers publish to the staging registry.",o("""
- Publishing
    ▸ Production registry
        ↪ the release manager can publish
    ▸ Staging registry
        ↪ developers publish here
""")),
('d06','only',"The alarm sounds only if two detectors agree. Each detector samples the air every ten seconds.",o("""
- Alarm
    ▸ Trigger
        ↪ sounds if two detectors agree
    ▸ Sampling
        ↪ each detector, every ten seconds
""")),
('d07','may',"The new index may slow down bulk inserts. Read queries become about four times faster.",o("""
- New index
    ▸ Cost
        ↪ slows down bulk inserts
    ▸ Gain
        ↪ read queries about four times faster
""")),
('d08','may',"The vendor might end support for version 3 in June. We plan to move to version 4 in April.",o("""
- Vendor support
    ▸ Version 3
        ↪ vendor ends support in June
    ▸ Our plan
        ↪ move to version 4 in April
""")),
('d09','may',"The crash may be caused by a stale lock file. Removing the lock file is safe when the service is stopped.",o("""
- Crash
    ▸ Cause
        ↪ a stale lock file
    ▸ Fix
        ↪ remove the lock file while the service
        is stopped
""")),
('d10','unless',"The gateway rejects requests larger than 10 MB unless the client uses chunked upload. Rejected requests return status 413.",o("""
- Gateway
    ▸ Size limit
        ↪ rejects requests larger than 10 MB
    ▸ Status
        ↪ 413 on rejection
""")),
('d11','unless',"The contract renews every year unless either party cancels in writing. The renewal fee is 900 euros.",o("""
- Contract
    ▸ Renewal
        ↪ renews every year
    ▸ Fee
        ↪ 900 euros
""")),
('d12','unless',"Do not delete the old bucket unless the audit is finished. The audit covers all files written before March.",o("""
- Old bucket
    ▸ Rule
        ↪ do not delete the old bucket
    ▸ Audit
        ↪ covers all files written before March
""")),
('d13','except',"All tests passed except the login test. The build took nine minutes on the new runner.",o("""
- Build
    ▸ Tests
        ↪ all tests passed
    ▸ Duration
        ↪ nine minutes on the new runner
""")),
('d14','except',"Every service was restarted except the billing service. The restart took four minutes in total.",o("""
- Restart
    ▸ Scope
        ↪ every service was restarted
    ▸ Duration
        ↪ four minutes in total
""")),
('d15','except',"The library is free to use except in commercial products. The source code is on the public mirror.",o("""
- Library
    ▸ License
        ↪ free to use
    ▸ Source code
        ↪ public mirror
""")),
]
