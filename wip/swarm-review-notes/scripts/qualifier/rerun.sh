#!/usr/bin/env bash
# rerun.sh TREE : rebuild every lint-dependent published file inside a scratch tree
cd "$1/skills/structured-gist" || exit 1
export PYTHONDONTWRITEBYTECODE=1
python3 benchmarks/compare_corpus.py --out-json benchmarks/reports/comparison-v0.5.0b1.json --out-md benchmarks/reports/comparison-v0.5.0b1.md >/dev/null 2>"$1/err1"; echo "compare rc=$?"
( cd benchmarks/semantic-compression && python3 run.py --lane deterministic >/dev/null 2>"$1/err2"; echo "deterministic rc=$?"; python3 scoring/combine.py >/dev/null 2>"$1/err3"; echo "combine rc=$?" )
( cd benchmarks/semantic-compression/external-validation/evaluation && python3 score_deterministic.py >/dev/null 2>"$1/err4"; echo "external rc=$?"; python3 replication/analyze.py >/dev/null 2>"$1/err5"; echo "analyze rc=$?" )
