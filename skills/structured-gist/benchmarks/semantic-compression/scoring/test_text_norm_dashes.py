#!/usr/bin/env python3
"""Tests for lone dashes in scoring/text_norm.py: they carry no wording to compare."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from text_norm import contains_contiguous, tokenize  # noqa: E402


@pytest.mark.parametrize("dash", ["-", "--", "\u2013", "\u2014"])
def test_lone_dash_is_not_a_token(dash):
    assert tokenize(f"wabi {dash} stark beauty") == ["wabi", "stark", "beauty"]
    assert contains_contiguous(tokenize(f"wabi {dash} stark beauty"), tokenize("wabi (stark beauty)"))


def test_dashes_inside_a_token_stay():
    assert tokenize("top-level -5 --flag") == ["top-level", "-5", "--flag"]
