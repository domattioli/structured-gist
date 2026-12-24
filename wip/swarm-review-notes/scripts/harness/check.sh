#!/bin/bash
# check.sh : overlay the worktree's benchmarks/*.py + scoring/*.py on ref and rerun all scorers; list result files that differ from the origin/development recompute
S=/tmp/claude-0/s/571407015101/scratchpad/harness; W=/home/user/structured-gist/.claude/worktrees/agent-acb3365c22b1898f4
cd $S/ref; git checkout -q -- . ; git clean -fdq
for f in $(cd $W; git ls-files -co --exclude-standard 'skills/structured-gist/benchmarks/*.py'); do cp $W/$f $S/ref/$f 2>/dev/null; done
$S/numdiff.sh $S/ref
git diff -- ':!*.py' | grep '^[-+]' | grep -v '"path"' | grep -v '^+++\|^---' | head -${1:-40}
