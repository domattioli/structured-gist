#!/bin/bash
# ci.sh <branch>: commit staged skill changes with message from stdin, push
cd /home/user/structured-gist/.claude/worktrees/agent-a53ef4c02e424451a
git add -A skills/structured-gist && { cat; cat /tmp/claude-0/s/571407015101/scratchpad/claims/trailer; } | git commit -q -F - && git log -1 --stat --format='%h %s' && git push -q -u origin HEAD 2>&1 | grep -v "^remote:" ; git status -sb | head -2
