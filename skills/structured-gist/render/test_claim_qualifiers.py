#!/usr/bin/env python3
"""
Tests for modality and polarity detection in claim_list.py.

Every record used to say "assertion" and "affirmative", so a hedged or negated
claim left the renderer as a plain fact.
"""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / 'tests'))
from render import claim_list

PLAIN = 'assertion'
EPISTEMIC = 'epistemic_hedge'
DEONTIC = 'deontic_hedge'


def _record(claim):
    """Render an outline that holds one explanation leaf, return its record."""
    lines = claim_list.render_claim_list(f"- Topic\n  ↪ {claim}\n").splitlines()
    assert len(lines) == 1, lines
    return json.loads(lines[0])


@pytest.mark.parametrize("claim", [
    "Deploys must not run on Friday",
    "The cache isn't warm",
    "The cache isn’t warm",
    "KG mode never became the default",
    "The tool cannot model bulk exports",
    "No tests ran",
    "Each request opened its own connection; no shared state",
    "The cron no longer runs",
    "Neither job ran",
    "None depends on another finishing first",
    "Deploys **do** _not_ run on Friday",
    "Logs show that the cache was not warm",
    "auth-service — not migrating",
    "drift-detection follow-up, not scheduled",
    "Not started, still on the old host",
    "without approval",
    "The host is without power",
    "Which tag name the release takes is not settled",
])
def test_negated_claim_is_negative(claim):
    assert _record(claim)['polarity'] == 'negative'


@pytest.mark.parametrize("claim", [
    "The tool can scan every file",
    "Peaked at No. 3 on the chart",
    "Not only faster but smaller",
    "Takes no more than 5 seconds",
    "Answers yes or no",
    "The column is not-null",
    "Set `NOT NULL` on the column",
    'The label "do not deploy" was removed',
    "The 'not found' page loads",
    "Uses the API, not the CLI",
    "Competitive on short texts but not on long ones",
    "Passwords go out by phone, never by email",
    "Deploys without approval are blocked",
    "Without the index, the query slowed",
    "Flag records executions with no side effects",
    "If the token is not set, the job fails",
    "The job fails when the token is not set",
    "See https://example.com/not/found for the page",
])
def test_affirmative_claim_with_a_negation_word(claim):
    assert _record(claim)['polarity'] == 'affirmative'


@pytest.mark.parametrize("claim,modality", [
    ("Registrar is likely Squarespace", EPISTEMIC),
    ("Registrar is unconfirmed", EPISTEMIC),
    ("Google Domains legacy (possible)", EPISTEMIC),
    ("The index might be stale", EPISTEMIC),
    ("The job appears to hang", EPISTEMIC),
    ("Cause not yet confirmed", EPISTEMIC),
    ("It could be a DNS issue", EPISTEMIC),
    ("Deploys must not run on Friday", DEONTIC),
    ("The job should retry", DEONTIC),
    ("Authors shall sign off", DEONTIC),
    ("A version bump is required", DEONTIC),
    ("idempotency key required", DEONTIC),
    ("cache (optional)", DEONTIC),
    ("optional weight decay", DEONTIC),
    # Not a qualifier on the claim itself.
    ("The logo appears in the header", PLAIN),
    ("Could not reproduce the crash", PLAIN),
    ("All outcomes are equally likely", PLAIN),
    ("The fix required two commits", PLAIN),
    ("All required fields are present", PLAIN),
    ("Should the job fail, retry it", PLAIN),
    ("Uses a flag that must be set", PLAIN),
    ("Set `must_retry` on the job", PLAIN),
    ('The word "likely" was removed', PLAIN),
])
def test_modality(claim, modality):
    assert _record(claim)['modality'] == modality


@pytest.mark.parametrize("claim,modality", [
    ("Complex examples MAY remain in prose", DEONTIC),
    ("The field may be omitted", DEONTIC),
    ("Users may skip the survey", DEONTIC),
    ("Timeout errors may spike", EPISTEMIC),
    ("Users may experience a delay", EPISTEMIC),
    ("May run twice", EPISTEMIC),
    ("Released in May 2026", PLAIN),
    ("May 2026 release", PLAIN),
    ("Multi-region is live in May", PLAIN),
    ("May asks for a full buyback", PLAIN),
])
def test_may_rule(claim, modality):
    """MAY and a granted permission are deontic, other `may` is epistemic, the month is neither."""
    assert _record(claim)['modality'] == modality


def test_epistemic_wins_over_deontic():
    assert _record("Deploys should probably wait")['modality'] == EPISTEMIC
    # A hedge inside a subordinate clause is not on the claim.
    assert _record("The team must decide whether the cache might be stale")['modality'] == DEONTIC


def test_quoted_claim_is_read_through_its_quotes():
    record = _record('"Deploys must not run on Friday"')
    assert (record['modality'], record['polarity']) == (DEONTIC, 'negative')


def test_claim_text_is_not_rewritten():
    """Masking is for detection only: the record carries the node's own words."""
    claim = 'Deploys **must not** use `--force` (see the runbook first)'
    record = _record(claim)
    assert record['claim'] == claim
    assert record['source_span']['text'] == claim


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
