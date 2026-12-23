#!/usr/bin/env python3
"""
Tests for scoring/text_norm.py: a clause copied word for word must match its
source, whatever markdown surrounds it on either side.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from text_norm import contains_contiguous, normalize, tokenize  # noqa: E402


@pytest.mark.parametrize("source, copied", [
    # `*` that is not emphasis: multiplication, list bullets, globs in code
    ("The cost is 3 * 4 for A and 5 * 2 for B.", "3 * 4 for A"),
    ("Exclude `*.md` and `*.py` files.", "Exclude `*.md`"),
    ("Rules:\n* keep logs\n* rotate keys\n", "* rotate keys"),
    (r"Escaped \*stars\* stay.", r"\*stars\* stay"),
    # nested and wrapped emphasis
    ("**Keep *all* the logs** for a week.", "Keep all the logs"),
    ("***Never*** delete them.", "Never delete them"),
    ("**Keep the\nlogs** for a week.", "Keep the logs"),
    ("Keep *all of\r\nthe logs* for a week.", "all of the logs"),
    # the same letters in composed and decomposed form
    ("The cafe\u0301 closes.", "The caf\u00e9 closes"),
])
def test_copied_clause_matches_its_source(source, copied):
    assert contains_contiguous(tokenize(copied), tokenize(source))


@pytest.mark.parametrize("text, expected", [
    ("*a* and *b*", "a and b"),
    ("Use 2*3*4 cores.", "Use 2*3*4 cores."),
    ("**a** and **b**", "a and b"),
    ("(*a*), *b*.", "(a), b."),
    ("snake_case and __init__", "snake_case and __init__"),
    ("~~old~~ `~~kept~~`", "old ~~kept~~"),
    ("f(*args, **kwargs)", "f(*args, **kwargs)"),
])
def test_normalize(text, expected):
    assert normalize(text) == expected


def test_paraphrase_still_fails():
    assert not contains_contiguous(tokenize("Retain *all* logs"), tokenize("Keep *all* logs"))
