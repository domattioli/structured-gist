#!/usr/bin/env python3
"""Tests for the generated score tables: every table must render as a table."""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import findability  # noqa: E402
import spr  # noqa: E402
import wording_fidelity  # noqa: E402


def _cells(row: str) -> int:
    return len(re.split(r"(?<!\\)\|", row.strip()[1:-1]))


def _assert_tables_render(markdown: str) -> None:
    """GitHub shows raw text when the separator row and the header differ in width."""
    lines = markdown.splitlines()
    separators = [i for i, line in enumerate(lines) if re.fullmatch(r"(\|:?-+:?)+\|", line)]
    assert separators
    for i in separators:
        end = i
        while end < len(lines) and lines[end].startswith("|"):
            end += 1
        assert {_cells(row) for row in lines[i - 1:end]} == {_cells(lines[i])}, lines[i - 1]


def test_spr_tables_render_in_a_new_nested_directory(tmp_path, capsys):
    out = tmp_path / "new" / "dir"
    spr.main(str(out))
    _assert_tables_render((out / "SPR_SCORES.md").read_text(encoding="utf-8"))
    # This judged case has no blinded weights; leaving it out must be visible.
    assert "WARNING: registrar-hedge has no blind_weights/registrar-hedge.json" in capsys.readouterr().err


@pytest.mark.parametrize("module, report", [
    (findability, "FINDABILITY_SCORES.md"),
    (wording_fidelity, "WORDING_FIDELITY_SCORES.md"),
])
def test_tables_render(module, report, tmp_path, monkeypatch):
    monkeypatch.setattr(module, "RESULTS", tmp_path)
    module.main()
    _assert_tables_render((tmp_path / report).read_text(encoding="utf-8"))
