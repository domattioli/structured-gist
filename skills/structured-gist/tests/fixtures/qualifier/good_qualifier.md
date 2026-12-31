```text
- Deploy policy
    ▸ Schedule
        i. deploys do not run on Friday
        ii. hotfixes run on any day
    ▸ Hotfix approval
        ↪ release manager only
    ▸ Database migrations
        ↪ may lock orders table for a few minutes
    ▸ Service restart
        i. every service restarts after a deploy
            ↪ billing service excluded
    ▸ Rollback job
        ↪ no access to production secrets
```
