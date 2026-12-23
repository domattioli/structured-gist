#!/usr/bin/env bash
# Deterministic (model-free) semantic-compression scoring lane.
# Runs suite.json cases, produces results/deterministic.json.
# Does NOT call any model. Requires source.md + gold.json only.
#
# Exit code: 0 = success, 1 = failure (broken suite, missing case or source.md).

set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cd "$SCRIPT_DIR" || exit 1

python3 run.py --lane deterministic
exit $?
