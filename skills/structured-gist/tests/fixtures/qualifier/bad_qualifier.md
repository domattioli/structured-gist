```text
- Deploy policy
    ▸ Schedule
        i. deploys run on Friday
        ii. hotfixes run on any day
    ▸ Hotfix approval
        ↪ release manager can approve a hotfix
    ▸ Database migrations
        ↪ lock orders table for a few minutes
    ▸ Service restart
        i. every service restarts after a deploy
            ↪ in rolling order
    ▸ Rollback job
        ↪ no access to production secrets
```
