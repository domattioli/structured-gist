#!/usr/bin/env bash
# usage: integrate.sh branch...   merge reviewed branches, run the suite in parallel parts, push when green
cd /home/user/structured-gist || exit 1
L=/tmp/claude-0/s/571407015101/scratchpad/logs; mkdir -p $L; rm -f $L/*
git fetch -q origin
for b in "$@"; do git merge --no-ff -q -m "Merge $b into fix/swarm-issue-batch

<attribution lines>" "origin/$b" || { echo "CONFLICT $b"; git diff --name-only --diff-filter=U; exit 1; }; echo "merged $b $(git rev-parse --short origin/$b)"; done
export PYTHONDONTWRITEBYTECODE=1
( python3 -m pytest -q -p no:cacheprovider skills/structured-gist/tests tests skills/structured-gist/render > $L/a.log 2>&1; echo "pytest-skill rc $? | $(tail -1 $L/a.log)" ) &
( python3 -m pytest -q -p no:cacheprovider skills/structured-gist/benchmarks --ignore=skills/structured-gist/benchmarks/controlled/tests > $L/b.log 2>&1; echo "pytest-bench rc $? | $(tail -1 $L/b.log)" ) &
( bash skills/structured-gist/tests/smoke.sh > $L/smoke.log 2>&1; echo "smoke rc $? | $(tail -1 $L/smoke.log)" ) &
wait
bash skills/structured-gist/benchmarks/semantic-compression/run_deterministic.sh > $L/det.log 2>&1; echo "det lane rc $? | $(tail -1 $L/det.log)"
git checkout -q -- skills/structured-gist/benchmarks/semantic-compression/results/deterministic.json
echo "tree:"; git status --short | grep -v '^?? .claude/'
if grep -qE '[0-9]+ (failed|error)' $L/a.log $L/b.log || ! grep -q " 0 fail" $L/smoke.log; then echo NOT PUSHED; else git push -q origin fix/swarm-issue-batch; echo "push rc $? head $(git rev-parse --short HEAD)"; fi
