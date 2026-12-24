#!/bin/bash
# numdiff.sh <checkout>: run every scorer inside a scratch checkout; print FAIL or changed result files
cd $1/skills/structured-gist/benchmarks/semantic-compression
export PYTHONDONTWRITEBYTECODE=1
L=/tmp/claude-0/s/571407015101/scratchpad/harness/err.log
run(){ python3 "$@" >/dev/null 2>$L || { echo "FAIL $*"; tail -3 $L; }; }
run run.py --lane deterministic; run scoring/combine.py; run scoring/spr.py; run scoring/wording_fidelity.py; run scoring/findability.py; run scoring/structural_linkage.py
run external-validation/evaluation/score_deterministic.py --dataset hotpotqa; run external-validation/evaluation/score_semantic.py
cd ..
cd ..; echo "corpus v0.5.0b1: $(python3 benchmarks/compare_corpus.py --rescore --out-json benchmarks/reports/comparison-v0.5.0b1.json | head -1)"
python3 benchmarks/weight_sweep.py --json --report benchmarks/reports/comparison-v0.5.0b1.json | sha256sum
cd $1; git status --short | grep -v "\.py$"
