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
    ("Press the ` key. Run `x`.", "Run `x`."),
    ("**Keep the\nlogs** for a week.", "Keep the logs"),
    ("Keep *all of\r\nthe logs* for a week.", "all of the logs"),
    # emphasis on a part of a word
    ("Many *LLM*s fail here.", "Many LLMs fail here"),
    # a stray backtick or a fence does not turn later emphasis into code
    ("Press the ` key.\n\n**Never** delete logs. Run `x`.", "Never delete logs"),
    ("```\n**Never** delete logs\n```", "Never delete logs"),
    # a clause cut out of a longer bold or italic passage
    ("**Keep all logs. Delete none.**", "**Keep all logs."),
    ("**Keep all logs. Delete none.**", "Delete none.**"),
    ('**"It helps."** **It does not survive;** see below.', '"It helps."** **It does not survive;'),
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
    ("3 * 4 and 5 * 2", "3 * 4 and 5 * 2"),
    ("2 ** 3 and 4 ** 5", "2 ** 3 and 4 ** 5"),
    ("**kwargs and x **", "**kwargs and x **"),
    ("a ** b and c**", "a ** b and c**"),
    ("a * b and c*", "a * b and c*"),
    ("*a and b *", "*a and b *"),
    ("**two\nlines**", "two lines"),
    ("`*a` and *b* and `c*`", "*a and b and c*"),
    ("<u>a</u> \u201cb\u201d it\u2019s snake\\_case", "a \"b\" it's snake_case"),
    ("**a *b* c** and ***d***", "a b c and d"),
    ("*LLM*s", "LLMs"),
    (r"\*not italic\*", "*not italic*"),
    ("`*.md` and `*.py`", "*.md and *.py"),
    ("Press ` twice.\n*Never* run `*.sh`.", "Press twice. Never run *.sh."),
    ("```\n**bold**\n```", "bold"),
    ("caf\u0065\u0301", "caf\u00e9"),
    ("10 m\u00b2, \ufb01ne", "10 m\u00b2, \ufb01ne"),
])
def test_normalize(text, expected):
    assert normalize(text) == expected


def test_code_span_with_a_backtick_in_it_keeps_its_asterisks():
    assert normalize("Type `` ` *a* `` or `*b*` and *c*.") == "Type *a* or *b* and c."


def test_only_the_letter_case_and_edge_punctuation_of_a_token_are_dropped():
    assert tokenize("The *.md files (all) -- 3 * 4.") == ["the", "md", "files", "all", "--", "3", "4"]


def test_paraphrase_still_fails():
    assert not contains_contiguous(tokenize("Retain *all* logs"), tokenize("Keep *all* logs"))
