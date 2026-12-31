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


def _table(rows):
    """'claim | claim' per expected value -> parametrize arguments."""
    return [(claim.strip(), want) for want, text in rows for claim in text.split('|')]


@pytest.mark.parametrize("claim,polarity", _table([
    ('negative', "nobody answered | nothing changed | nowhere is it logged | it ran, nor did it stop"
                 " | the job never ran | no 5xx errors | the port is not open"
                 " | shipped, not yet tested | flag set, not reusable | flag set, not accessible"
                 " | built, not fully automated | it runs with no owner, not documented | with no owner"
                 " | it remains without an owner | the host was still without power | it isn't without risk"
                 " | hosts are with no owner | it had been without power | the box being without power"
                 " | host remain without power | to be without power | they were without power"
                 " | aren't without risk | wasn't without risk | weren't without risk"
                 " | fast but not yet stable"),
    ('negative', " | ".join(f"merged, not {stage}" for stage in (
        "approved checked completed confirmed deployed finished fixed implemented installed merged planned"
        " published released resolved reviewed scheduled shipped started tested verified").split())),
    ('affirmative', "not just fast | not merely fast | not simply fast | not solely fast | not least fast"
                    " | not more than 5 | no less than 5 | no fewer than 5 | no greater than 5 | no longer than 5 s"
                    " | no later than May 3 | no earlier than May 3 | no sooner than May 3 | no doubt it ran"
                    " | no matter the load, it ran | none other than the owner signed | nothing but logs remain"
                    " | see no. #3 | ready or not | it runs, and not the CLI | it runs, but not the CLI"
                    " | per layer (not per weight) | keys rotated, not deleted | rows added (not concatenated)"
                    " | the path a/not/b works | not.md is the file | ships - never as a zip"
                    " | runs well with no owner | the app without a cache works"
                    " | without a cache, the app works"),
    ('affirmative', " | ".join(f"sent by post, never {word} mail" for word in
                               "a an the as at by for from in on through to via with".split())),
    ('affirmative', " | ".join(f"it stops {word} the job is not ready" for word in (
        "if unless when whenever while whereas because since although though until whether where why how"
        " who whom whose which").split())),
    ('affirmative', " | ".join(f"a flag that {verb} not set" for verb in (
        "is are was were has have had do does did can could will would must should shall may might"
        " seems appears seem appear").split())),
    ('affirmative', "a job that never ends | a job that no longer runs | a job that cannot end"
                    " | a job that isn't here | it waits so that no job fails | it stops, as the job is not ready"
                    " | it stops, as it is not ready | it failed, as its host is not up | it failed, as this is not up"
                    " | it failed, as they are not up | it failed, as there was no host | it failed, as we had no host"
                    " | it ran (although it was not ready) | the \u201cnot found\u201d page loads"
                    " | the ``not `x` here`` span"),
    ('negative', "that is not needed | whether it runs is not known | where it runs is not known | why it runs is not known"
                 " | how it runs is not known | who runs it is not known | whose job runs is not known"
                 " | if it fails, no job runs | it runs on v1.2 which ends. No job is left"
                 " | logs show that it is not here, not idle | the \u201cgreen\u201d job is not here"
                 " | \u201cno job ran\u201d | the user's job is not the owner's"),
]))
def test_polarity_cues(claim, polarity):
    assert claim_list.detect_polarity(claim) == polarity


@pytest.mark.parametrize("claim,modality", _table([
    (EPISTEMIC, " | ".join(f"the job {word} hung" for word in (
        "might maybe perhaps possibly probably presumably apparently seemingly supposedly reportedly"
        " allegedly potentially tentatively could may").split())),
    (EPISTEMIC, " | ".join(f"the job is {word}" for word in (
        "unlikely|unconfirmed|unverified|uncertain|unclear|believed dead|assumed dead|thought dead|presumed dead"
        "|suspected dead|unknown|widely believed dead|generally assumed dead|still unknown|not confirmed"
        "|not verified|not certain|not sure|not clear|not known|not yet been fully verified"
        "|not entirely clear|not necessarily dead").split('|'))),
    (EPISTEMIC, "the log suggests a leak | the job appeared to hang | jobs appear to hang | it seems dead"
                " | jobs seem dead | it seemed dead | it is possible that it hung | I think it hung"
                " | we believe it hung | I suspect a leak | we assume a leak | I guess it hung"
                " | cause isn't known | owners are unknown | owners were presumed dead"
                " | the cause remains unknown | the cause has been assumed dead | done. May run twice"
                " | an agent may crash | users may not notice"),
    (EPISTEMIC, " | ".join(f"users may {verb} it" for verb in (
        "also still even be have need want feel find see know experience notice lose fail depend forget"
        " miss hit encounter expect get").split()) + " | users may run into it"),
    (DEONTIC, " | ".join(f"{who} may skip it" for who in (
        "you anyone users operators contributors participants members authors admins reviewers maintainers"
        " employees admin").split())),
    (DEONTIC, " | ".join(f"it may be {verb}" for verb in (
        "used omitted skipped reused merged edited run called set passed left overridden shared copied"
        " dropped removed added").split())),
    (DEONTIC, "it may only run once | it may not be copied | users may not skip it | jobs shall stop"
              " | jobs ought to stop | a review is mandatory | a review is obligatory | jobs optionally stop"
              " | jobs shouldn't run | jobs mustn't run | jobs needn't run | it needs to stop | jobs need to stop"
              " | it has to stop | jobs have to stop | review recommended | access forbidden | access prohibited"
              " | not allowed | never permitted | recommended reading order | forbidden characters list"
              " | prohibited words list | it was only allowed at night | that was permitted at night"
              " | it is recommended here | it is forbidden here | it is prohibited here | it is optional here"
              " | a review is explicitly required here"),
    (DEONTIC, " | ".join(f"a review {verb} required here" for verb in (
        "isn't|aren't|wasn't|weren't|is not|is also|is always|is now|is currently|is no longer"
        "|is strictly|is technically").split('|'))),
    (PLAIN, "jobs are as likely as not to stop | how likely is it | it never could stop | it could never stop"
            " | the need to stop grew | a need to stop | any need to stop | no need to stop"
            " | it has to do with load | should a job fail, retry it | should an alert fire, call"
            " | should any job fail, call | should this fail, call | should that fail, call | should it fail, call"
            " | should you leave, call | should we leave, call | the seem/must path | a must-have"
            " | access allowed two jobs | the logo appeared on top | a possible fix landed"),
]))
def test_modality_cues(claim, modality):
    assert claim_list.detect_modality(claim) == modality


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
