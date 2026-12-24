cd /home/user/structured-gist/.claude/worktrees/agent-a53ef4c02e424451a
git checkout -q --detach origin/development
for b in "$@"; do git merge -q --no-edit origin/fix/$b 2>&1 | grep -v Auto; u=$(git diff --name-only --diff-filter=U | tr '\n' ' '); echo "merged $b ${u:+CONFLICT $u}"; [ -n "$u" ] && { git diff | head -60; git merge --abort; exit 1; }; done; exit 0
