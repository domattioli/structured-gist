#!/bin/bash
# failbefore.sh <base-ref> <source path> <pytest args...>: run tests with the source file from base-ref
cd /home/user/structured-gist/.claude/worktrees/agent-a53ef4c02e424451a
ref=$1; src=$2; shift 2
cp "$src" /tmp/claude-0/s/571407015101/scratchpad/claims/keep.tmp
git show "$ref:$src" > "$src"
python3 -m pytest "$@" -q 2>&1 | grep -E "^FAILED|passed|failed" | cut -c1-170
cp /tmp/claude-0/s/571407015101/scratchpad/claims/keep.tmp "$src"
