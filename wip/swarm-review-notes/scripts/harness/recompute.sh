#!/bin/bash
# usage: recompute.sh <ref> <outdir>
set -e
W=/home/user/structured-gist/.claude/worktrees/agent-acb3365c22b1898f4
rm -rf "$2"; mkdir -p "$2"
git -C $W archive "$1" | tar -x -C "$2"
cd "$2"; git init -q .; git add -A -f >/dev/null; git -c user.name=x -c user.email=x@x commit -qm base
B=skills/structured-gist/benchmarks
cd $B/semantic-compression
export PYTHONDONTWRITEBYTECODE=1
for s in "run.py --lane deterministic" scoring/combine.py scoring/spr.py scoring/wording_fidelity.py scoring/findability.py scoring/structural_linkage.py; do python3 $s >/dev/null 2>$2/err.log || { echo "FAIL $s"; tail -3 $2/err.log; }; done
cd $2; git status --short; git diff --stat
