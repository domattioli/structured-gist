#!/bin/bash
cd /home/user/structured-gist/.claude/worktrees/agent-a53ef4c02e424451a
python3 -m pytest skills/structured-gist/tests skills/structured-gist/render tests -q 2>&1 | tail -4; echo "pytest rc=${PIPESTATUS[0]}"
bash skills/structured-gist/tests/smoke.sh > /tmp/claude-0/s/571407015101/scratchpad/claims/smoke.out 2>&1; echo "smoke rc=$?"; tail -2 /tmp/claude-0/s/571407015101/scratchpad/claims/smoke.out
git status --short
