#!/usr/bin/env python3
"""Tests for scoring/deterministic.py: result bytes must not depend on the machine."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import deterministic  # noqa: E402

SKILL = Path(__file__).resolve().parents[3]


def test_missing_rendering_path_is_relative_to_the_suite():
    path = deterministic.ROOT / "regression" / "some-case" / "renderings" / "tier" / "deep.md"
    result = deterministic.score_case_tier_level(path, "Some source text.")
    assert result == {"status": "missing", "path": "regression/some-case/renderings/tier/deep.md"}


def _checkout_with_one_missing_rendering(root: Path) -> Path:
    """Copy the harness plus one small case, without its deep.md, to `root`."""
    suite = root / "benchmarks" / "semantic-compression"
    (root / "tests").mkdir(parents=True)
    for module in (SKILL / "tests").glob("*.py"):
        shutil.copy(module, root / "tests")
    (suite / "scoring").mkdir(parents=True)
    for name in ("run.py", "cache_key.py", "scoring/deterministic.py"):
        shutil.copy(deterministic.ROOT / name, suite / name)
    tier = suite / "regression" / "case-a" / "renderings" / "tier-x"
    tier.mkdir(parents=True)
    (tier.parent.parent / "source.md").write_text("The cat sat on the mat.\n", encoding="utf-8")
    for level in ("skim", "standard"):
        (tier / f"{level}.md").write_text("```text\n- The cat sat\n```\n", encoding="utf-8")
    (suite / "suite.json").write_text(
        json.dumps({"cases": [{"id": "case-a", "lane": "deterministic"}]}), encoding="utf-8")
    return suite


def test_results_are_byte_identical_in_two_checkouts(tmp_path):
    outputs = []
    for name in ("machine-one", "another/machine-two"):
        suite = _checkout_with_one_missing_rendering(tmp_path / name)
        for script in (["run.py", "--lane", "deterministic"], ["scoring/deterministic.py"]):
            subprocess.run([sys.executable, *script], cwd=suite, check=True, capture_output=True)
            outputs.append((suite / "results" / "deterministic.json").read_bytes())
    assert b'"status": "missing"' in outputs[0]
    assert len(set(outputs)) == 1
