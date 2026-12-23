# Deploy policy

Deploys do not run on Friday. Hotfixes run on any day.

Only the release manager can approve a hotfix. Database migrations may lock
the orders table for a few minutes.

- Every service restarts after a deploy, except the billing service.
- The rollback job has no access to production secrets.
