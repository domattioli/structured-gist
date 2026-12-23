#!/usr/bin/env python3
"""Tests for the corpus report tools: compare_corpus, score_outline, weight_sweep, cost_report."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compare_corpus  # noqa: E402
import content_units  # noqa: E402
import cost_report  # noqa: E402

REPORT = HERE / "reports" / "comparison-v0.5.0b1.json"


def run(script, *argv, timeout=20):
    return subprocess.run([sys.executable, str(HERE / script), *map(str, argv)],
                          capture_output=True, text=True, timeout=timeout)


def test_markdown_report_shows_the_per_mode_means():
    output = json.loads(REPORT.read_text(encoding="utf-8"))
    markdown = compare_corpus.generate_markdown_report(output)
    table = markdown.split("### Per-Mode Statistics")[1].split("\n## ")[0]
    for mode in ("direct", "kg"):
        axes = ("retention", "brevity", "robustness", "composite", "composite_excl_conformance")
        means = " | ".join(f"{output['aggregates'][mode][axis]['mean']:.4f}" for axis in axes)
        assert f"| {mode} | {means} |" in table


@pytest.mark.parametrize("step", ["0", "-0.05", "nan", "1e-11", "1e-9"])
def test_weight_sweep_refuses_a_step_that_never_ends(step):
    result = run("weight_sweep.py", "--report", REPORT, f"--step={step}", timeout=5)
    assert result.returncode == 2
    assert "--step" in result.stderr.splitlines()[-1]


def test_failed_render_is_not_counted_as_zero_ms(tmp_path):
    broken = tmp_path / "kg.json"
    broken.write_text("not json", encoding="utf-8")
    assert cost_report.time_render(str(broken), str(HERE)) is None

    records = [{"overhead_ratio": 1.0, "retries": 0, "render_ms": ms} for ms in (40.0, None, 60.0)]
    aggregates = cost_report.compute_aggregates(records)
    assert aggregates["render_ms_mean"] == 50.0
    assert aggregates["render_ms_min"] == 40.0
    assert aggregates["render_failures"] == 1


def test_cost_report_prints_when_every_render_failed(capsys):
    record = {"source_id": "a", "direct_bytes": 1, "kg_total_emitted_bytes": 1,
              "overhead_ratio": 1.0, "retries": 0, "render_ms": None}
    cost_report.print_text_report([record], cost_report.compute_aggregates([record]))
    assert "failed: 1 of 1 sources" in capsys.readouterr().out


def test_cost_report_accepts_a_trailing_slash(monkeypatch, capsys):
    monkeypatch.setattr(cost_report, "time_render", lambda *_: 1.0)
    monkeypatch.setattr(sys, "argv", ["cost_report.py", "--json", "--renderings", f"{HERE / 'renderings'}/"])
    cost_report.main()
    assert json.loads(capsys.readouterr().out)["aggregates"]["num_sources"] == 20


def test_decomposed_accents_give_the_same_tokens():
    assert content_units.tokens("cafe\u0301 closes") == content_units.tokens("caf\u00e9 closes")


@pytest.fixture
def texts(tmp_path):
    source, outline = tmp_path / "source.md", tmp_path / "outline.md"
    source.write_text("The cat sat on the mat. The dog ran home.\n", encoding="utf-8")
    outline.write_text("```text\n- Cat sat on mat\n    ▸ Dog ran home\n```\n", encoding="utf-8")
    return source, outline


def test_same_outline_label_twice_is_an_error(texts):
    source, outline = texts
    result = run("score_outline.py", "--source", source, "--outline", f"a={outline}", "--outline", f"a={outline}")
    assert result.returncode == 2
    assert "label used twice: a" in result.stderr


@pytest.mark.parametrize("weights", ["nan,nan,nan", "1.5,-0.3,-0.2", "0.5,0.3,0.3"])
def test_bad_weights_are_refused(texts, weights):
    source, outline = texts
    scored = run("score_outline.py", "--source", source, "--outline", f"a={outline}", f"--weights={weights}")
    compared = run("compare_corpus.py", "--rescore", "--out-json", REPORT, f"--weights={weights}")
    for result in (scored, compared):
        assert result.returncode == 2
        assert "Error: weights sum to" in result.stderr
