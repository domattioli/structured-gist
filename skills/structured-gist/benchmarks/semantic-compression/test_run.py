#!/usr/bin/env python3
"""
Tests for run.py and its two shell entry points, run on a small copy of the
suite. A broken suite must stop the run and leave the results file alone: CI
gates on the exit code only.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SKILL = HERE.parents[1]
OUTLINE = "```text\n- The cat sat\n```\n"


@pytest.fixture
def suite(tmp_path):
    """A copy of the harness, outside any git repo, with one scorable case."""
    for module in (SKILL / "tests").glob("*.py"):
        (tmp_path / "tests").mkdir(exist_ok=True)
        shutil.copy(module, tmp_path / "tests")
    root = tmp_path / "benchmarks" / "semantic-compression"
    (root / "scoring").mkdir(parents=True)
    for name in ("run.py", "cache_key.py", "run_deterministic.sh", "run_judged.sh", "scoring/deterministic.py"):
        shutil.copy(HERE / name, root / name)
    case = root / "regression" / "case-a"
    tier = case / "renderings" / "opus-v0.5.0b1"
    tier.mkdir(parents=True)
    (case / "source.md").write_text("The cat sat on the mat.\n", encoding="utf-8")
    (case / "gold.json").write_text("{}", encoding="utf-8")
    for level in ("skim", "standard", "deep"):
        (tier / f"{level}.md").write_text(OUTLINE, encoding="utf-8")
    write_cases(root, [{"id": "case-a", "lane": "deterministic"}])
    return root


def write_cases(root, cases):
    (root / "suite.json").write_text(json.dumps({"cases": cases}), encoding="utf-8")


def run(root, *argv):
    return subprocess.run([sys.executable, "run.py", *argv], cwd=root, capture_output=True, text=True)


def test_good_suite_is_scored(suite):
    result = run(suite, "--lane", "deterministic")
    assert result.returncode == 0, result.stderr
    scores = json.loads((suite / "results" / "deterministic.json").read_text(encoding="utf-8"))
    assert scores["case-a"]["opus-v0.5.0b1"]["deep"]["status"] == "scored"


GOOD = {"id": "case-a", "lane": "deterministic"}


@pytest.mark.parametrize("suite_json, message", [
    ({}, "no cases"),
    ({"cases": []}, "no cases"),
    ([GOOD], "no cases"),
    ({"cases": [GOOD, {"id": "gone", "lane": "deterministic"}]}, "gone not found"),
    ({"cases": [GOOD, {"id": "case-b", "lane": "determinstic"}]}, "unknown lane 'determinstic'"),
    ({"cases": [GOOD, {"id": "case-b"}]}, "unknown lane None"),
    ({"cases": [GOOD, {"lane": "deterministic"}]}, "case 1 has no id"),
    ({"cases": [GOOD, GOOD]}, "lists case-a twice"),
])
def test_broken_suite_fails_and_keeps_the_old_results(suite, suite_json, message):
    results = suite / "results" / "deterministic.json"
    results.parent.mkdir()
    results.write_text("old", encoding="utf-8")
    (suite / "suite.json").write_text(json.dumps(suite_json), encoding="utf-8")
    result = run(suite, "--lane", "deterministic")
    assert result.returncode == 1
    assert message in result.stderr
    assert results.read_text(encoding="utf-8") == "old"


def test_missing_source_fails(suite):
    (suite / "regression" / "case-a" / "source.md").unlink()
    result = run(suite, "--lane", "deterministic")
    assert result.returncode == 1
    assert "case-a missing source.md" in result.stderr


def test_gold_only_case_warns_but_passes(suite):
    """deontic-modality is in the suite with a gold file and no renderings yet."""
    case = suite / "pressure-tests" / "gold-only"
    case.mkdir(parents=True)
    (case / "source.md").write_text("Source.\n", encoding="utf-8")
    write_cases(suite, [GOOD, {"id": "gold-only", "lane": "deterministic"}])
    result = run(suite, "--lane", "deterministic")
    assert result.returncode == 0
    assert "WARNING: gold-only missing renderings/" in result.stderr


def test_nothing_to_score_fails(suite):
    shutil.rmtree(suite / "regression" / "case-a" / "renderings")
    result = run(suite, "--lane", "deterministic")
    assert result.returncode == 1
    assert "nothing to score" in result.stderr


@pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")
def test_shell_entry_points_work_outside_git_and_return_the_exit_code(suite):
    def shell(name):
        return subprocess.run(["bash", str(suite / name)], cwd=suite.parents[1], capture_output=True, text=True)

    assert shell("run_deterministic.sh").returncode == 0
    write_cases(suite, [{"id": "case-a", "lane": "judged"}])
    judged = shell("run_judged.sh")
    assert judged.returncode == 2, judged.stderr  # 2 = unavailable, as the script header says
    written = json.loads((suite / "results" / "judged.json").read_text(encoding="utf-8"))
    assert written["case-a"]["opus-v0.5.0b1"]["deep"]["status"] == "unavailable"


def test_readme_example_of_another_case_makes_no_registrar_claim(suite, tmp_path):
    result = run(suite, "--emit-readme-example", "case-a", "--out-dir", str(tmp_path / "out"))
    assert result.returncode == 0, result.stderr
    text = (tmp_path / "out" / "readme_example.md").read_text(encoding="utf-8")
    assert "- Source: 6 words" in text
    assert "egistrar" not in text


def test_readme_example_with_an_empty_source_does_not_crash(suite, tmp_path):
    (suite / "regression" / "case-a" / "source.md").write_text("", encoding="utf-8")
    result = run(suite, "--emit-readme-example", "case-a", "--out-dir", str(tmp_path / "out"))
    assert result.returncode == 0, result.stderr
    text = (tmp_path / "out" / "readme_example.md").read_text(encoding="utf-8")
    assert "- Compression: n/a (empty source)" in text
